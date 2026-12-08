"""Turn one series' event stream into plain row dicts (no database here).

Rules come from docs/DATA_REPORT.md:
- the game and round come from ``game-started-round`` / ``round-*-freezetime`` events;
- live phase starts at ``round-ended-freezetime`` (end of the buy phase);
- the end-of-buy-phase inventory, money and loadout are in ``seriesState.games[]`` of that event,
  and ``games[]`` may hold earlier games, so the CURRENT game is picked by id;
- kill weapon = the single key of ``actor.stateDelta.round.weaponKills``;
- damage weapon = ``actor.stateDelta.game.damageDealtSources[].source.name``;
- ``grid-started-feed`` starts a new feed session (3 files hold two).
"""

from __future__ import annotations

import bisect
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from valsniper.ingest.parser import ParseStats, iter_ability_casts, iter_envelopes
from valsniper.ingest.schema import Envelope, Event, extract_players

log = logging.getLogger(__name__)
OPERATOR = "operator"


@dataclass
class SeriesRows:
    """All rows extracted from one series (main feed plus optional supplement)."""

    series_id: str
    source_file: str
    tournament: str | None = None
    format: str | None = None
    sessions: int = 1
    games: dict[tuple[str, int], dict[str, Any]] = field(default_factory=dict)
    players: dict[tuple[str, int, str], dict[str, Any]] = field(default_factory=dict)
    rounds: dict[tuple[str, int, int], dict[str, Any]] = field(default_factory=dict)
    round_players: dict[tuple[str, int, int, str], dict[str, Any]] = field(default_factory=dict)
    kills: list[dict[str, Any]] = field(default_factory=list)
    damage: list[dict[str, Any]] = field(default_factory=list)
    ability_events: list[dict[str, Any]] = field(default_factory=list)
    casts: list[dict[str, Any]] = field(default_factory=list)
    parse: ParseStats = field(default_factory=ParseStats)
    skipped: dict[str, int] = field(default_factory=dict)

    def skip(self, why: str) -> None:
        """Count something that could not be extracted (reported in the summary)."""
        self.skipped[why] = self.skipped.get(why, 0) + 1


def _xy(state: dict[str, Any] | None) -> tuple[float | None, float | None]:
    pos = ((state or {}).get("game") or {}).get("position")
    if isinstance(pos, dict) and "x" in pos and "y" in pos:
        return float(pos["x"]), float(pos["y"])
    return None, None


def _current_game(series_state: dict[str, Any] | None, game_id: str | None) -> dict | None:
    for g in (series_state or {}).get("games", []) or []:
        if g.get("id") == game_id:
            return g
    return None


def _round_no(round_id: str) -> int | None:
    """``round-12`` -> 12."""
    head, _, tail = round_id.rpartition("-")
    return int(tail) if head == "round" and tail.isdigit() else None


def _damage_sources(ev: Event) -> list[dict[str, Any]]:
    delta = (ev.actor.state_delta if ev.actor else None) or {}
    return (delta.get("game") or {}).get("damageDealtSources") or []


def _kill_weapons(ev: Event) -> list[str]:
    delta = (ev.actor.state_delta if ev.actor else None) or {}
    return list(((delta.get("round") or {}).get("weaponKills")) or {})


class _State:
    """Mutable cursor while walking the stream."""

    def __init__(self) -> None:
        self.session = 1
        self.feed_seen = False
        self.reset_game()

    def reset_game(self) -> None:
        self.game_id: str | None = None
        self.game_no: int | None = None
        self.rnd: int | None = None
        self.first_kill_done = False


def extract_series(
    main_path: Path, supplement_path: Path | None = None, series_id: str | None = None
) -> SeriesRows:
    """Stream a series file (and its supplement, if given) into row dicts."""
    sid = series_id or main_path.name.split("_")[1]
    out = SeriesRows(series_id=sid, source_file=main_path.name)
    st = _State()
    for env in iter_envelopes(main_path, out.parse):
        for ev in env.events:
            _handle(env, ev, st, out)
    out.sessions = st.session
    if supplement_path is not None and supplement_path.exists():
        _load_casts(supplement_path, out)
    return out


def _handle(env: Envelope, ev: Event, st: _State, out: SeriesRows) -> None:
    if ev.is_retraction:
        out.skip("retraction_events")
        return
    ts, t = env.occurred_ms, ev.type
    if t == "grid-started-feed":
        if st.feed_seen:
            st.session += 1
            st.reset_game()
        st.feed_seen = True
    elif t == "tournament-started-series" and ev.actor and ev.target:
        out.tournament = (ev.actor.state or {}).get("name")
        out.format = (ev.target.state or {}).get("format")
    elif t == "game-started-round":
        _game_started_round(ts, ev, st, out)
    elif t == "round-started-freezetime" and ev.actor:
        n = _round_no(ev.actor.id)
        if n is not None and st.game_id:
            st.rnd, st.first_kill_done = n, False
            _round(out, st)["freeze_start_ms"] = ts
    elif t == "round-ended-freezetime":
        _freeze_end(ts, ev, st, out)
    elif t == "game-ended-round":
        _round_end(ts, ev, st, out)
    elif t == "team-won-round" and ev.actor and st.rnd is not None and st.game_id:
        _round(out, st)["winner_team_id"] = ev.actor.id
    elif t == "player-completed-plantBomb" and st.rnd is not None and st.game_id:
        r = _round(out, st)
        r["plant_ms"] = r["plant_ms"] if r["plant_ms"] is not None else ts
    elif t == "player-killed-player":
        _kill(ts, ev, st, out)
    elif t == "player-damaged-player":
        _damage(ts, ev, st, out)
    elif t == "player-used-ability" and ev.actor and ev.target:
        x, y = _xy(ev.actor.state)
        out.ability_events.append(
            {
                "series_id": out.series_id, "session": st.session, "game_id": st.game_id,
                "round_number": st.rnd, "grid_event_id": ev.id, "t_ms": ts,
                "player_id": ev.actor.id, "ability": ev.target.id, "x": x, "y": y,
                "t_live_s": _live_s(ts, out, st),
            }
        )  # fmt: skip


def _round(out: SeriesRows, st: _State) -> dict[str, Any]:
    key = (st.game_id or "", st.session, st.rnd or 0)
    skey = (key[0], key[1], key[2])
    if skey not in out.rounds:
        out.rounds[skey] = {
            "series_id": out.series_id, "game_id": key[0], "session": key[1],
            "game_number": st.game_no, "round_number": key[2],
            "freeze_start_ms": None, "live_start_ms": None, "end_ms": None,
            "winner_team_id": None, "plant_ms": None,
        }  # fmt: skip
    return out.rounds[skey]


def _live_s(ts: int, out: SeriesRows, st: _State) -> float | None:
    if st.rnd is None or st.game_id is None:
        return None
    live = out.rounds.get((st.game_id, st.session, st.rnd), {}).get("live_start_ms")
    return None if live is None else (ts - live) / 1000


def _game_started_round(ts: int, ev: Event, st: _State, out: SeriesRows) -> None:
    if not (ev.actor and ev.target and ev.actor.state):
        out.skip("game_started_round_without_state")
        return
    state = ev.actor.state
    st.game_id, st.game_no = ev.actor.id, state.get("sequenceNumber")
    n = _round_no(ev.target.id)
    if n is None:
        out.skip("game_started_round_bad_round_id")
        return
    st.rnd, st.first_kill_done = n, False
    gmap = state.get("map") or {}
    b = gmap.get("bounds") or {}
    out.games[(st.game_id, st.session)] = {
        "series_id": out.series_id, "game_id": st.game_id, "session": st.session,
        "game_number": st.game_no, "map": gmap.get("name"),
        "min_x": (b.get("min") or {}).get("x"), "min_y": (b.get("min") or {}).get("y"),
        "max_x": (b.get("max") or {}).get("x"), "max_y": (b.get("max") or {}).get("y"),
    }  # fmt: skip
    for team in state.get("teams", []):
        for p in team.get("players", []):
            ch = p.get("character")
            out.players[(st.game_id, st.session, str(p["id"]))] = {
                "series_id": out.series_id, "game_id": st.game_id, "session": st.session,
                "player_id": str(p["id"]), "name": p.get("name"), "team_id": team.get("id"),
                "team_name": team.get("name"),
                "character": ch.get("name") if isinstance(ch, dict) else None,
            }  # fmt: skip
    _round(out, st)


def _snapshot(ev: Event, st: _State, out: SeriesRows, what: str) -> list[tuple[Any, str, Any]]:
    """Players of the CURRENT game in this event's seriesState: (team dict, side, snapshot)."""
    game = _current_game(ev.series_state, st.game_id)
    if game is None:
        out.skip(f"{what}_current_game_not_in_state")
        return []
    rows = []
    for team in game.get("teams", []):
        for snap in extract_players(team):
            rows.append((team.get("id"), team.get("side"), snap))
    return rows


def _freeze_end(ts: int, ev: Event, st: _State, out: SeriesRows) -> None:
    if st.rnd is None or st.game_id is None:
        out.skip("freeze_end_without_round")
        return
    r = _round(out, st)
    r["live_start_ms"] = ts
    for team_id, side, snap in _snapshot(ev, st, out, "freeze_end"):
        pos = snap.position
        out.round_players[(st.game_id, st.session, st.rnd, snap.player_id)] = {
            "series_id": out.series_id, "game_id": st.game_id, "session": st.session,
            "game_number": st.game_no, "round_number": st.rnd, "player_id": snap.player_id,
            "team_id": team_id, "side": side, "money": snap.money,
            "loadout_value": snap.loadout_value, "net_worth": snap.net_worth,
            "held_at_buy_end": OPERATOR in (snap.inventory or []),
            "inventory_known_at_buy_end": snap.inventory is not None,
            "held_at_round_end": None,
            "x_buy_end": pos.x if pos else None, "y_buy_end": pos.y if pos else None,
        }  # fmt: skip


def _round_end(ts: int, ev: Event, st: _State, out: SeriesRows) -> None:
    if st.rnd is None or st.game_id is None:
        out.skip("round_end_without_round")
        return
    _round(out, st)["end_ms"] = ts
    for _team, _side, snap in _snapshot(ev, st, out, "round_end"):
        row = out.round_players.get((st.game_id, st.session, st.rnd, snap.player_id))
        if row is not None and snap.inventory is not None:
            row["held_at_round_end"] = OPERATOR in snap.inventory


def _kill(ts: int, ev: Event, st: _State, out: SeriesRows) -> None:
    if not (ev.actor and ev.target) or st.rnd is None or st.game_id is None:
        out.skip("kill_outside_round")
        return
    weapons = _kill_weapons(ev)
    kx, ky = _xy(ev.actor.state)
    vx, vy = _xy(ev.target.state)
    first = not st.first_kill_done
    st.first_kill_done = True
    out.kills.append(
        {
            "series_id": out.series_id, "game_id": st.game_id, "session": st.session,
            "game_number": st.game_no, "round_number": st.rnd, "t_ms": ts,
            "t_live_s": _live_s(ts, out, st), "killer_id": ev.actor.id, "victim_id": ev.target.id,
            "weapon": weapons[0] if len(weapons) == 1 else None,
            "killer_side": (ev.actor.state or {}).get("side"),
            "victim_side": (ev.target.state or {}).get("side"),
            "killer_x": kx, "killer_y": ky, "victim_x": vx, "victim_y": vy,
            "first_in_round": first,
        }
    )  # fmt: skip


def _damage(ts: int, ev: Event, st: _State, out: SeriesRows) -> None:
    if not (ev.actor and ev.target) or st.rnd is None or st.game_id is None:
        out.skip("damage_outside_round")
        return
    srcs = _damage_sources(ev)
    names = {str(s.get("source", {}).get("name")) for s in srcs}
    ax, ay = _xy(ev.actor.state)
    vx, vy = _xy(ev.target.state)
    out.damage.append(
        {
            "series_id": out.series_id, "game_id": st.game_id, "session": st.session,
            "game_number": st.game_no, "round_number": st.rnd, "t_ms": ts,
            "t_live_s": _live_s(ts, out, st), "attacker_id": ev.actor.id,
            "victim_id": ev.target.id,
            "weapon": next(iter(names)) if len(names) == 1 else None,
            "amount": sum(int(s.get("damageAmount", 0)) for s in srcs),
            "attacker_side": (ev.actor.state or {}).get("side"),
            "attacker_x": ax, "attacker_y": ay, "victim_x": vx, "victim_y": vy,
        }
    )  # fmt: skip


def _load_casts(path: Path, out: SeriesRows) -> None:
    """Supplement rows, each assigned to the round whose time span contains the cast."""
    spans: dict[str, list[tuple[int, int, int, int]]] = {}
    for (gid, sess, rn), r in out.rounds.items():
        if r["freeze_start_ms"] is not None:
            end = r["end_ms"] if r["end_ms"] is not None else 2**62
            spans.setdefault(gid, []).append((r["freeze_start_ms"], end, rn, sess))
    for lst in spans.values():
        lst.sort()
    starts = {gid: [s[0] for s in lst] for gid, lst in spans.items()}
    for c in iter_ability_casts(path, ParseStats()):
        t_ms = round(c.occurred_at.timestamp() * 1000)
        rn = sess = None
        lst = spans.get(c.game_id)
        if lst:
            i = bisect.bisect_right(starts[c.game_id], t_ms) - 1
            if i >= 0 and lst[i][0] <= t_ms <= lst[i][1]:
                rn, sess = lst[i][2], lst[i][3]
        ip = c.interpolated
        out.casts.append(
            {
                "series_id": c.series_id, "game_id": c.game_id, "session": sess,
                "round_number": rn, "grid_event_id": c.grid_event_id, "in_grid": c.in_grid,
                "t_ms": t_ms, "player_id": c.player_id, "ability": c.ability, "slot": c.slot,
                "quality": c.quality,
                "x": ip.position.x if ip else None, "y": ip.position.y if ip else None,
                "z": ip.position.z if ip else None,
                "view_x": ip.view.x if ip else None, "view_y": ip.view.y if ip else None,
                "view_z": ip.view.z if ip else None,
            }
        )  # fmt: skip
