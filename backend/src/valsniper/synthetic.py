"""Synthetic GRID-shaped series with hand-known answers (no real GRID content).

Shape follows docs/DATA_REPORT.md. All ids, names, coordinates and times are invented. The map is
``synthmap`` with bounds -5000..5000 on both axes.

Hand-computed facts (the tests assert these):
- 3 rounds. Team A "1001" (attacker, players 101-105), team B "1002" (defender, 201-205).
- Round 1: 101 holds an Operator at the end of the buy phase and kills 201 at +10.000 s
  (first kill of the round, Operator weapon).
- Round 2: 101 holds an Operator and is killed first by 201 (vandal) at +12.000 s.
- Round 3: nobody holds an Operator; 102 kills 202 (vandal) at +40.000 s.
- Round 1 ends with 101 still holding the Operator; rounds 2 and 3 end without one.
- Operator rounds for 101: 2 (round 1 acquired in the buy phase, round 2 carried over). Opening duels (first kill within 25 s, Operator involved): 2.
- 23 envelope lines, 26 events (see ``SYNTH_ENVELOPES`` / ``SYNTH_EVENTS``).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import orjson
import zstandard

SERIES_ID = "9000001"
GAME_ID = "synthetic-game-1"
SYNTH_ENVELOPES = 23
SYNTH_EVENTS = 26
SYNTH_ABILITY_ROWS = 2
T0 = datetime(2025, 1, 1, 12, 0, 0, tzinfo=UTC)
BOUNDS = {"min": {"x": -5000.0, "y": -5000.0}, "max": {"x": 5000.0, "y": 5000.0}}

TEAMS = {
    "1001": {"name": "Aurora", "side": "attacker", "players": ["101", "102", "103", "104", "105"]},
    "1002": {
        "name": "Borealis",
        "side": "defender",
        "players": ["201", "202", "203", "204", "205"],
    },
}
TEAM_OF = {p: t for t, v in TEAMS.items() for p in v["players"]}
SPAWN = {"1001": (-4000.0, -4000.0), "1002": (4000.0, 4000.0)}


class _Builder:
    """Builds envelope dicts with increasing sequence numbers and deterministic ids."""

    def __init__(self) -> None:
        self.seq = 0
        self.lines: list[dict[str, Any]] = []

    def uid(self, tag: str) -> str:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"valsniper-synthetic/{tag}"))

    def add(self, at_s: float, events: list[dict[str, Any]]) -> None:
        self.seq += 1
        when = (T0 + timedelta(seconds=at_s)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        self.lines.append(
            {
                "id": self.uid(f"env{self.seq}"),
                "correlationId": self.uid("corr"),
                "occurredAt": when,
                "seriesId": SERIES_ID,
                "sequenceNumber": self.seq,
                "events": events,
            }
        )


def _player_node(pid: str, pos: tuple[float, float], delta: dict[str, Any] | None = None) -> dict:
    tid = TEAM_OF[pid]
    return {
        "type": "player",
        "id": pid,
        "stateDelta": delta or {"id": pid},
        "state": {
            "id": pid,
            "name": f"synth{pid}",
            "teamId": tid,
            "side": TEAMS[tid]["side"],
            "game": {"id": pid, "position": {"x": pos[0], "y": pos[1]}},
        },
    }


def _event(b: _Builder, tag: str, etype: str, actor: Any, target: Any, **extra: Any) -> dict:
    return {
        "id": b.uid(tag),
        "includesFullState": bool(extra.pop("full", False)),
        "type": etype,
        "action": etype.split("-")[1],
        "actor": actor,
        "target": target,
        **extra,
    }


def _series_state(inventories: dict[str, list[str]]) -> dict[str, Any]:
    """seriesState with per-player money/loadout/inventory at the end of the buy phase."""
    teams = []
    for tid, t in TEAMS.items():
        players = []
        for pid in t["players"]:
            items = [{"id": i, "name": i.title(), "quantity": 1} for i in inventories.get(pid, [])]
            has_op = "operator" in inventories.get(pid, [])
            players.append(
                {
                    "id": pid,
                    "name": f"synth{pid}",
                    "money": 300 if has_op else 2000,
                    "loadoutValue": 5000 if has_op else 1000,
                    "netWorth": 5300 if has_op else 3000,
                    "position": {"x": SPAWN[tid][0], "y": SPAWN[tid][1]},
                    "inventory": {"items": items},
                }
            )
        teams.append({"id": tid, "side": t["side"], "players": players})
    return {"id": SERIES_ID, "games": [{"id": GAME_ID, "teams": teams}]}


def build_series() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (main-feed envelopes, ability-supplement rows)."""
    b = _Builder()
    b.add(
        0.0,
        [
            _event(
                b,
                "tour",
                "tournament-started-series",
                {"type": "tournament", "id": "1", "state": {"id": "1", "name": "Synthetic Cup"}},
                {
                    "type": "series",
                    "id": SERIES_ID,
                    "state": {"id": SERIES_ID, "format": "best-of-1"},
                },
            )
        ],
    )
    b.add(
        1.0,
        [
            _event(
                b,
                "game",
                "series-started-game",
                {"type": "series", "id": SERIES_ID},
                {"type": "game", "id": GAME_ID},
            )
        ],
    )

    # (freeze start s, inventories at buy end, killer, victim, weapon, kill offset s, kill positions)
    rounds = [
        (
            10.0,
            {"101": ["melee", "operator"]},
            "101",
            "201",
            "operator",
            10.0,
            (1000.0, 2000.0),
            (-1000.0, -500.0),
        ),
        (
            200.0,
            {"101": ["melee", "operator"]},
            "201",
            "101",
            "vandal",
            12.0,
            (-800.0, -400.0),
            (1100.0, 2100.0),
        ),
        (400.0, {}, "102", "202", "vandal", 40.0, (500.0, 500.0), (-2500.0, 1500.0)),
    ]
    abilities: list[dict[str, Any]] = []
    for n, (fs, inv, killer, victim, weapon, off, kpos, vpos) in enumerate(rounds, start=1):
        rid = f"round-{n}"
        freeze_end = fs + 30.0
        game = {
            "type": "game",
            "id": GAME_ID,
            "state": {
                "id": GAME_ID,
                "sequenceNumber": 1,
                "map": {"id": "synth-map-id", "name": "synthmap", "bounds": BOUNDS},
                "teams": [
                    {
                        "id": tid,
                        "name": t["name"],
                        "side": t["side"],
                        "players": [
                            {
                                "id": pid,
                                "name": f"synth{pid}",
                                "character": {"id": "synthagent", "name": "synthagent"},
                            }
                            for pid in t["players"]
                        ],
                    }
                    for tid, t in TEAMS.items()
                ],
            },
        }
        b.add(fs, [_event(b, f"gsr{n}", "game-started-round", game, {"type": "round", "id": rid})])
        rnd = {"type": "round", "id": rid}
        b.add(
            fs,
            [
                _event(
                    b,
                    f"rsf{n}",
                    "round-started-freezetime",
                    rnd,
                    {"type": "freezetime", "id": f"freezetime-{n}"},
                )
            ],
        )
        b.add(
            freeze_end,
            [
                _event(
                    b,
                    f"ref{n}",
                    "round-ended-freezetime",
                    rnd,
                    {"type": "freezetime", "id": f"freezetime-{n}"},
                    full=True,
                    seriesState=_series_state(inv),
                )
            ],
        )
        if n == 1:  # one ability cast by 201 at +9.000 s, plus one buy-phase cast not in GRID
            eid = b.uid("ab1")
            b.add(
                freeze_end + 9.0,
                [
                    {
                        "id": eid,
                        "includesFullState": False,
                        "type": "player-used-ability",
                        "action": "used",
                        "actor": _player_node("201", (-1000.0, -500.0)),
                        "target": {"type": "ability", "id": "dark-cover"},
                    }
                ],
            )
            when = (T0 + timedelta(seconds=freeze_end + 9.0)).strftime("%Y-%m-%dT%H:%M:%S.%f")[
                :-3
            ] + "Z"
            vec = {"x": 1.0, "y": 0.0, "z": 0.0}
            frame = {
                "offset_ms": 0,
                "position": {"x": -1000.0, "y": -500.0, "z": 0.0},
                "view": vec,
                "velocity": vec,
            }
            abilities.append(
                {
                    "series_id": SERIES_ID,
                    "game_id": GAME_ID,
                    "grid_event_id": eid,
                    "in_grid": True,
                    "occurred_at": when,
                    "player_id": "201",
                    "ability": "dark-cover",
                    "slot": "ABILITY_2",
                    "charges_consumed": 1,
                    "frame_before": frame,
                    "frame_after": frame,
                    "interpolated": {
                        "weight": 0.5,
                        "position": frame["position"],
                        "view": vec,
                        "velocity": vec,
                    },
                    "quality": "ok",
                }
            )
            abilities.append(
                {
                    "series_id": SERIES_ID,
                    "game_id": GAME_ID,
                    "grid_event_id": None,
                    "in_grid": False,
                    "occurred_at": when,
                    "player_id": "202",
                    "ability": None,
                    "slot": "PASSIVE",
                    "charges_consumed": 0,
                    "frame_before": None,
                    "frame_after": None,
                    "interpolated": None,
                    "quality": "missing_both",
                }
            )
        t_kill = freeze_end + off
        dmg_amount = 150 if weapon == "operator" else 160
        damage = _event(
            b,
            f"dmg{n}",
            "player-damaged-player",
            _player_node(
                killer,
                kpos,
                {
                    "id": killer,
                    "game": {
                        "id": killer,
                        "damageDealtSources": [
                            {"source": {"name": weapon}, "damageAmount": dmg_amount}
                        ],
                    },
                },
            ),
            _player_node(victim, vpos),
        )
        kill = _event(
            b,
            f"kill{n}",
            "player-killed-player",
            _player_node(
                killer, kpos, {"id": killer, "round": {"id": killer, "weaponKills": {weapon: 1}}}
            ),
            _player_node(victim, vpos),
        )
        b.add(t_kill, [damage, kill])  # same envelope, as in the real feed
        winner = TEAM_OF[killer]
        b.add(
            t_kill + 20.0,
            [_event(b, f"twr{n}", "team-won-round", {"type": "team", "id": winner}, rnd)],
        )
        end_inv = {"101": ["melee", "operator"]} if n == 1 else {}  # 101 survives round 1 only
        b.add(
            t_kill + 20.0,
            [
                _event(
                    b,
                    f"ger{n}",
                    "game-ended-round",
                    game,
                    rnd,
                    full=True,
                    seriesState=_series_state(end_inv),
                )
            ],
        )
    b.add(
        500.0,
        [
            _event(
                b,
                "sg",
                "series-ended-game",
                {"type": "series", "id": SERIES_ID},
                {"type": "game", "id": GAME_ID},
            )
        ],
    )
    b.add(
        501.0,
        [
            _event(
                b,
                "tws",
                "team-won-series",
                {"type": "team", "id": "1001"},
                {"type": "series", "id": SERIES_ID},
            )
        ],
    )
    return b.lines, abilities


def _write_zst(
    path: Path, rows: list[dict[str, Any]], extra_raw: list[bytes] | None = None
) -> None:
    data = b"".join(orjson.dumps(r) + b"\n" for r in rows) + b"".join(extra_raw or [])
    path.write_bytes(zstandard.ZstdCompressor().compress(data))


def write_series(directory: Path, extra_raw_lines: list[bytes] | None = None) -> tuple[Path, Path]:
    """Write ``events_9000001_grid.jsonl.zst`` and ``9000001.jsonl.zst`` into ``directory``.

    ``extra_raw_lines`` are appended to the main feed verbatim (tests use them to inject corrupt
    lines).
    """
    directory.mkdir(parents=True, exist_ok=True)
    main, abilities = build_series()
    main_path = directory / "val" / f"events_{SERIES_ID}_grid.jsonl.zst"
    supp_path = directory / "val-ability-supplements" / f"{SERIES_ID}.jsonl.zst"
    main_path.parent.mkdir(parents=True, exist_ok=True)
    supp_path.parent.mkdir(parents=True, exist_ok=True)
    _write_zst(main_path, main, extra_raw_lines)
    _write_zst(supp_path, abilities)
    return main_path, supp_path
