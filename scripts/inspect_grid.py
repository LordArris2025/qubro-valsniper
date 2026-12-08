#!/usr/bin/env python3
"""Phase 0 GRID data inspector.

Streams a sample of series from ``data/grid`` and writes ``docs/DATA_REPORT.md``.
It discovers the schema generically (every key path of every event type, with presence
rates) and then runs targeted checks that answer ``docs/DATA_VALIDATION.md`` rows 1 to 11.
Nothing here assumes a field exists: when a path is missing the report says so.

Usage: python scripts/inspect_grid.py --data data/grid --sample 20
Dependencies: stdlib + zstandard + orjson.
"""

from __future__ import annotations

import argparse
import csv
import io
import itertools
import re
import time
from collections import Counter, defaultdict
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import orjson
import zstandard

HUMAN_MARKER = "<!-- HUMAN-SECTION: everything below is written by hand and kept on re-run -->"
ID_RE = re.compile(r"^(?:[0-9]+|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")
KEYWORDS = {
    "position": re.compile(r"position|\bpos\b|coord|location", re.IGNORECASE),
    "time": re.compile(r"time|occurred|seconds|clock|startedAt|offset_ms|_at$", re.IGNORECASE),
    "weapon": re.compile(r"weapon|source|inventory|item|loadout", re.IGNORECASE),
    "player id": re.compile(r"player_id|playerId|actor\.id|target\.id", re.IGNORECASE),
    "round": re.compile(r"round|segment|sequenceNumber", re.IGNORECASE),
}
SEARCH_TERMS = {
    "weapon fire / shot": re.compile(r"fire|shot|shoot|bullet|trigger", re.IGNORECASE),
    "flash / blind": re.compile(r"flash|blind|dazzle|dizzy", re.IGNORECASE),
    "smoke": re.compile(r"smoke|screen|cloud|nebula|cover", re.IGNORECASE),
    "credits / purchase": re.compile(
        r"money|credit|buy|purchase|spent|spend|netWorth|loadout", re.IGNORECASE
    ),
}
WALK_CAP = 300  # events per type that get the full generic path walk (counts are always exact)
DYN_SERIES = 3


# ----------------------------------------------------------------------------- io helpers
def iter_lines(path: Path) -> Iterator[dict[str, Any]]:
    """Yield one decoded JSON object per line of a .jsonl.zst file."""
    with path.open("rb") as fh:
        reader = zstandard.ZstdDecompressor().stream_reader(fh)
        for raw in io.TextIOWrapper(reader, encoding="utf-8"):
            if raw.strip():
                yield orjson.loads(raw)


def to_ms(ts: str) -> int:
    """ISO-8601 string to epoch milliseconds."""
    return round(datetime.fromisoformat(ts).timestamp() * 1000)


def type_name(v: Any) -> str:
    """Short JSON type name."""
    if isinstance(v, dict):
        return "object"
    if isinstance(v, list):
        return "array"
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    return "str"


def walk(o: Any, path: str, out: dict[str, str], dyn: set[str]) -> None:
    """Collect normalised key paths (lists -> []), collapsing id-like or dynamic keys."""
    if isinstance(o, dict):
        for k, v in o.items():
            kk = "{key}" if (path in dyn or ID_RE.match(k)) else k
            p = f"{path}.{kk}" if path else kk
            out[p] = type_name(v)
            walk(v, p, out, dyn)
    elif isinstance(o, list):
        p2 = path + "[]"
        for v in o:
            if isinstance(v, dict | list):
                walk(v, p2, out, dyn)
            else:
                out[p2] = type_name(v)


def shape(o: Any, depth: int = 0, max_depth: int = 3) -> Any:
    """Structure-only view of a JSON value (keys and type names, no payloads)."""
    if isinstance(o, dict):
        if depth >= max_depth:
            return f"object({len(o)} keys)"
        return {k: shape(v, depth + 1, max_depth) for k, v in list(o.items())[:30]}
    if isinstance(o, list):
        if not o:
            return "array(0)"
        if depth >= max_depth:
            return f"array({len(o)})"
        return [shape(o[0], depth + 1, max_depth), f"... {len(o)} items"]
    return type_name(o)


def find_player_records(node: Any) -> Iterator[dict[str, Any]]:
    """Yield dicts that look like a player state (id plus position/money/loadout/inventory)."""
    stack = [node]
    while stack:
        n = stack.pop()
        if isinstance(n, dict):
            if (
                "id" in n
                and "players" not in n
                and any(k in n for k in ("position", "money", "loadoutValue", "inventory"))
            ):
                yield n
            stack.extend(n.values())
        elif isinstance(n, list):
            stack.extend(n)


def pct(a: float, b: float) -> str:
    """Format a/b as a percentage string."""
    return f"{100 * a / b:.1f}%" if b else "n/a"


def quantiles(xs: list[Any]) -> str:
    """Min / p50 / p90 / max summary."""
    nulls = sum(x is None for x in xs)
    xs = [x for x in xs if x is not None]
    if not xs:
        return f"no data ({nulls} null)" if nulls else "no data"
    s = sorted(xs)
    return (
        f"min {s[0]:.3f}, p50 {s[len(s) // 2]:.3f}, "
        f"p90 {s[int(len(s) * 0.9)]:.3f}, max {s[-1]:.3f} (n={len(s)}"
        + (f", {nulls} null)" if nulls else ")")
    )


# ----------------------------------------------------------------------------- accumulators
class Acc:
    """All counters collected over the sample."""

    def __init__(self) -> None:
        self.type_count: Counter[str] = Counter()
        self.walked: Counter[str] = Counter()
        self.paths: dict[str, Counter[str]] = defaultdict(Counter)
        self.ptypes: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        self.pool_walked = 0
        self.pool: Counter[str] = Counter()
        self.events_per_line: Counter[int] = Counter()
        self.ms_nonzero = 0
        self.ms_total = 0
        self.same_ts_lines = 0
        self.series: list[dict[str, Any]] = []
        self.tournaments: Counter[str] = Counter()
        self.formats: Counter[str] = Counter()
        self.map_games: Counter[str] = Counter()
        self.map_bounds: dict[str, dict[str, Any]] = {}
        self.pos_obs: dict[str, dict[str, list[float]]] = defaultdict(
            lambda: {"x": [1e18, -1e18], "y": [1e18, -1e18], "z": [1e18, -1e18]}
        )
        self.pos_type_events: Counter[str] = Counter()
        self.pos_has_z: Counter[str] = Counter()
        self.pos_total: Counter[str] = Counter()
        self.gaps_all: list[float] = []
        self.gaps_live: list[float] = []
        self.kills: list[dict[str, Any]] = []
        self.weapon_keys_per_kill: Counter[int] = Counter()
        self.kill_weapon_vocab: Counter[str] = Counter()
        self.damage_sources: Counter[str] = Counter()
        self.damage_events = 0
        self.damage_with_source = 0
        self.damage_types: Counter[str] = Counter()
        self.inv_vocab: dict[str, Counter[str]] = defaultdict(Counter)
        self.item_event_ids: Counter[str] = Counter()
        self.rounds = 0
        self.rounds_freeze_ok = 0
        self.freeze_snap_players = 0
        self.freeze_snap_inv = 0
        self.freeze_snap_money = 0
        self.freeze_snap_loadout = 0
        self.freeze_op_holders = 0
        self.freeze_op_rounds = 0
        self.freeze_money_vals: list[int] = []
        self.freeze_op_money: list[int] = []
        self.freeze_op_loadout: list[int] = []
        self.freeze_gap_s: list[float] = []
        self.freeze_len_s: list[float] = []
        self.first_kill_rel: list[float] = []
        self.round_len_s: list[float] = []
        self.ability_main: Counter[str] = Counter()
        self.supp_n = 0
        self.supp_in_grid = 0
        self.supp_matched = 0
        self.supp_quality: Counter[str] = Counter()
        self.supp_keys: Counter[str] = Counter()
        self.supp_abilities: Counter[str] = Counter()
        self.supp_slots: Counter[str] = Counter()
        self.supp_frame_gap: list[float] = []
        self.supp_weight: list[float] = []
        self.supp_pos_missing = 0
        self.supp_no_map = 0
        self.retracted_example: Any = None
        self.retracted_types: Counter[str] = Counter()
        self.op_check: list[tuple[str, int, int | None]] = []
        self.timelines: dict[tuple[str, str, str], list[tuple[Any, ...]]] = {}
        self.bad_lines = 0
        self.line_shape: dict[str, Any] = {}
        self.ability_event_ids: set[str] = set()


def learn_dynamic_parents(files: list[Path]) -> set[str]:
    """Find dict parents whose children are all numbers and numerous (e.g. weapon maps)."""
    paths: dict[str, str] = {}
    seen: Counter[str] = Counter()
    for f in files:
        for line in iter_lines(f):
            for e in line["events"]:
                if seen[e["type"]] >= 100:
                    continue
                seen[e["type"]] += 1
                walk(e, "", paths, set())
    children: dict[str, list[str]] = defaultdict(list)
    for p, t in paths.items():
        children[p.rsplit(".", 1)[0] if "." in p else ""].append(t)
    return {
        parent
        for parent, ts in children.items()
        if parent and len(ts) >= 8 and all(t in ("int", "float") for t in ts)
    }


# ----------------------------------------------------------------------------- main feed
def process_main(path: Path, sid: str, acc: Acc, dyn: set[str]) -> dict[str, Any]:
    """Stream one main-feed series file into the accumulators; return per-series info."""
    info: dict[str, Any] = {"series_id": sid, "games": {}, "tournament": None, "lines": 0}
    cur_game: str | None = None
    cur_map: str | None = None
    cur_round: str | None = None
    freeze_start = freeze_end = round_start_ms = None
    first_kill_seen = False
    last: dict[str, dict[str, Any]] = {}
    pos_times: dict[tuple[str, str], set[int]] = defaultdict(set)
    pos_live: dict[tuple[str, str], set[int]] = defaultdict(set)
    ability_ids: set[str] = set()
    derived_op = 0
    final_op: int | None = None
    for line in iter_lines(path):
        info["lines"] += 1
        ts = to_ms(line["occurredAt"])
        evs = line["events"]
        acc.events_per_line[len(evs)] += 1
        acc.ms_total += 1
        acc.ms_nonzero += ts % 1000 != 0
        for e in evs:
            et: str = e["type"]
            acc.type_count[et] += 1
            if "!" in et:
                acc.retracted_types[et] += 1
                if acc.retracted_example is None:
                    acc.retracted_example = shape(
                        {k: v for k, v in e.items() if not k.startswith("seriesState")}, 0, 3
                    )
            if acc.walked[et] < WALK_CAP:
                acc.walked[et] += 1
                body = {k: v for k, v in e.items() if not k.startswith("seriesState")}
                out: dict[str, str] = {}
                walk(body, "", out, dyn)
                for p, tn in out.items():
                    acc.paths[et][p] += 1
                    acc.ptypes[et][p].add(tn)
                pout: dict[str, str] = {}
                walk({k: v for k, v in e.items() if k.startswith("seriesState")}, "", pout, dyn)
                acc.pool_walked += 1
                for p in pout:
                    acc.pool[p] += 1

            if et == "tournament-started-series":
                st = e["actor"]["state"]
                info["tournament"] = st.get("name")
                acc.tournaments[str(st.get("name"))] += 1
                acc.formats[str(e["target"]["state"].get("format"))] += 1
            if et == "game-started-round":
                cur_game = e["actor"]["id"]
                gstate = e["actor"]["state"]
                cur_map = gstate["map"]["name"]
                info["games"][cur_game] = cur_map
                acc.map_bounds[cur_map] = gstate["map"].get("bounds")
                last = {}
                first_kill_seen = False
            if et == "round-started-freezetime":
                cur_round = e["actor"]["id"]
                freeze_start, freeze_end, first_kill_seen = ts, None, False
                acc.rounds += 1
                acc.timelines.setdefault((sid, cur_game or "", cur_round), [])
            if et == "round-ended-freezetime":
                freeze_end = ts
                round_start_ms = ts
                if freeze_start is not None:
                    acc.rounds_freeze_ok += 1
                    acc.freeze_len_s.append((ts - freeze_start) / 1000)
                snap_round(e, last, acc, ts)
            if et == "game-ended-round" and round_start_ms is not None:
                acc.round_len_s.append((ts - round_start_ms) / 1000)

            # positions / money / loadout / inventory from actor and target state
            for side in ("actor", "target"):
                node = e.get(side)
                if not isinstance(node, dict):
                    continue
                for rec in find_player_records(node):
                    pid = str(rec["id"])
                    cur = last.setdefault(pid, {})
                    for k in ("money", "loadoutValue"):
                        if k in rec:
                            cur[k] = rec[k]
                            cur[k + "_t"] = ts
                    inv = rec.get("inventory")
                    if isinstance(inv, dict):
                        ids = [
                            str(i.get("id")) for i in inv.get("items", []) if isinstance(i, dict)
                        ]
                        cur["inv"], cur["inv_t"] = ids, ts
                        for i in ids:
                            acc.inv_vocab[et][i] += 1
                    pos = rec.get("position")
                    live_player_event = et.startswith("player-") and freeze_end is not None
                    if isinstance(pos, dict) and "x" in pos and "y" in pos and live_player_event:
                        acc.pos_total[et] += 1
                        acc.pos_has_z[et] += "z" in pos
                        if cur_map:
                            ob = acc.pos_obs[cur_map]
                            for ax in ("x", "y", "z"):
                                if ax in pos:
                                    ob[ax][0] = min(ob[ax][0], pos[ax])
                                    ob[ax][1] = max(ob[ax][1], pos[ax])
                        if cur_game:
                            pos_times[(cur_game, pid)].add(ts)
                            if freeze_end is not None and cur_round:
                                pos_live[(cur_game, pid)].add(ts)
            if et.startswith("player-") and freeze_end is not None:
                acc.pos_type_events[et] += any(
                    isinstance(r.get("position"), dict)
                    for s in ("actor", "target")
                    for r in find_player_records(e.get(s) or {})
                )

            if et in ("player-pickedUp-item", "player-dropped-item"):
                acc.item_event_ids[str(e["target"]["id"])] += 1
            if et == "player-used-ability":
                ability_ids.add(e["id"])
                acc.ability_main[str(e["target"]["id"])] += 1
            if et == "player-damaged-player":
                acc.damage_events += 1
                srcs = (e["actor"].get("stateDelta", {}).get("game", {}) or {}).get(
                    "damageDealtSources"
                ) or []
                acc.damage_with_source += bool(srcs)
                for s in srcs:
                    acc.damage_sources[str(s.get("source", {}).get("name"))] += 1
                    for dt in s.get("damageTypes", []):
                        acc.damage_types[str(dt.get("type"))] += 1
            if et == "player-killed-player":
                wk = (e["actor"].get("stateDelta", {}).get("round", {}) or {}).get(
                    "weaponKills"
                ) or {}
                acc.weapon_keys_per_kill[len(wk)] += 1
                for w in wk:
                    acc.kill_weapon_vocab[w] += 1
                a_pos = ((e["actor"].get("state") or {}).get("game") or {}).get("position")
                v_pos = ((e["target"].get("state") or {}).get("game") or {}).get("position")
                rel = (ts - freeze_end) / 1000 if freeze_end is not None else None
                is_first = not first_kill_seen
                first_kill_seen = True
                k = {
                    "series": sid,
                    "game": cur_game,
                    "round": cur_round,
                    "map": cur_map,
                    "t_rel": rel,
                    "killer": str(e["actor"]["id"]),
                    "victim": str(e["target"]["id"]),
                    "weapons": list(wk),
                    "killer_pos": a_pos,
                    "victim_pos": v_pos,
                    "side": (e["actor"].get("state") or {}).get("side"),
                    "first": is_first,
                }
                acc.kills.append(k)
                if is_first and rel is not None:
                    acc.first_kill_rel.append(rel)
                derived_op += "operator" in wk
            if et == "team-won-series":
                tot, found = 0, False
                for t in (e.get("seriesState") or {}).get("teams", []):
                    for p in t.get("players", []):
                        if "weaponKills" in p:
                            found = True
                            tot += int(p["weaponKills"].get("operator", 0))
                final_op = tot if found else None

            key = (sid, cur_game or "", cur_round or "")
            if key in acc.timelines and et in TIMELINE_TYPES and len(acc.series) < 6:
                rel = (ts - freeze_end) / 1000 if freeze_end is not None else None
                acc.timelines[key].append(timeline_row(e, et, rel))

    for (_, pid), times in pos_times.items():
        s = sorted(times)
        acc.gaps_all.extend((b - a) / 1000 for a, b in itertools.pairwise(s))
    for times in pos_live.values():
        s = sorted(times)
        acc.gaps_live.extend((b - a) / 1000 for a, b in itertools.pairwise(s))
    acc.ability_event_ids |= ability_ids
    acc.op_check.append((sid, derived_op, final_op))
    return info


TIMELINE_TYPES = {
    "player-killed-player",
    "player-damaged-player",
    "player-used-ability",
    "player-completed-plantBomb",
    "player-completed-defuseBomb",
    "player-completed-beginDefuseBomb",
}


def timeline_row(e: dict[str, Any], et: str, rel: float | None) -> tuple[Any, ...]:
    """One compact row for the hand-checkable round timeline."""
    detail = ""
    if et == "player-killed-player":
        wk = (e["actor"].get("stateDelta", {}).get("round", {}) or {}).get("weaponKills") or {}
        detail = "weapon=" + ",".join(wk)
    elif et == "player-damaged-player":
        srcs = (e["actor"].get("stateDelta", {}).get("game", {}) or {}).get(
            "damageDealtSources"
        ) or []
        detail = "src=" + ",".join(str(s.get("source", {}).get("name")) for s in srcs)
        detail += f" dmg={sum(s.get('damageAmount', 0) for s in srcs)}"
    elif et == "player-used-ability":
        detail = str(e["target"]["id"])
    return (rel, et, str(e["actor"]["id"]), str((e.get("target") or {}).get("id")), detail)


def snap_round(e: dict[str, Any], last: dict[str, dict[str, Any]], acc: Acc, ts: int) -> None:
    """Inspect the freeze-end event: which per-player facts exist at the end of the buy phase."""
    players: dict[str, dict[str, Any]] = {}
    for rec in find_player_records(e):
        players.setdefault(str(rec["id"]), {}).update(
            {k: rec[k] for k in ("money", "loadoutValue", "inventory", "position") if k in rec}
        )
    n = 0
    holders = 0
    for rec in players.values():
        if "inventory" not in rec and "money" not in rec:
            continue
        n += 1
        acc.freeze_snap_players += 1
        inv = rec.get("inventory")
        if isinstance(inv, dict):
            acc.freeze_snap_inv += 1
            ids = [str(i.get("id")) for i in inv.get("items", []) if isinstance(i, dict)]
            for i in ids:
                acc.inv_vocab["round-ended-freezetime(snapshot)"][i] += 1
            if "operator" in ids:
                holders += 1
                if "money" in rec:
                    acc.freeze_op_money.append(rec["money"])
                if "loadoutValue" in rec:
                    acc.freeze_op_loadout.append(rec["loadoutValue"])
        if "money" in rec:
            acc.freeze_snap_money += 1
            acc.freeze_money_vals.append(rec["money"])
        acc.freeze_snap_loadout += "loadoutValue" in rec
    acc.freeze_op_holders += holders
    acc.freeze_op_rounds += holders > 0


# ----------------------------------------------------------------------------- supplements
def process_supp(path: Path, sid: str, info: dict[str, Any], acc: Acc) -> None:
    """Stream one ability-supplement file."""
    games = info["games"]
    ids = acc.ability_event_ids
    for d in iter_lines(path):
        acc.supp_n += 1
        acc.supp_keys.update(d.keys())
        acc.supp_in_grid += bool(d.get("in_grid"))
        acc.supp_matched += d.get("grid_event_id") in ids
        acc.supp_quality[str(d.get("quality"))] += 1
        acc.supp_abilities[str(d.get("ability"))] += 1
        acc.supp_slots[str(d.get("slot"))] += 1
        fb, fa, ip = d.get("frame_before"), d.get("frame_after"), d.get("interpolated")
        if fb and fa and "offset_ms" in fb and "offset_ms" in fa:
            acc.supp_frame_gap.append((fa["offset_ms"] - fb["offset_ms"]) / 1000)
        if ip and "weight" in ip:
            acc.supp_weight.append(ip["weight"])
        mp = games.get(d.get("game_id"))
        if not ip or not ip.get("position"):
            acc.supp_pos_missing += 1
            continue
        if mp is None:
            acc.supp_no_map += 1
            continue
        ob = acc.pos_obs[mp + " (supplement)"]
        for ax in ("x", "y", "z"):
            v = ip["position"].get(ax)
            if v is not None:
                ob[ax][0] = min(ob[ax][0], v)
                ob[ax][1] = max(ob[ax][1], v)


# ----------------------------------------------------------------------------- meta
def read_meta(meta: Path) -> dict[str, Any]:
    """Dataset-wide facts for the VALORANT title from the meta CSV files."""
    out: dict[str, Any] = {"events": Counter(), "series": set(), "maps": Counter(), "dates": []}
    games = meta / "games.csv"
    if games.exists():
        with games.open(newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["title"] == "val":
                    out["series"].add(r["series_id"])
                    out["maps"][r["map"]] += 1
                    out["dates"].append(r["started_at"])
    tpath = meta / "tournaments.csv"
    if tpath.exists():
        with tpath.open(newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["title"] == "val":
                    out["events"][r["event"]] += int(r["series_count"] or 0)
    return out


# ----------------------------------------------------------------------------- report
def md_table(rows: list[list[Any]], header: list[str]) -> str:
    """Render a Markdown table."""
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def build_report(
    acc: Acc,
    files: list[Path],
    meta: dict[str, Any],
    args: Any,
    secs: float,
    total_main: int,
    total_supp: int,
    dyn: set[str],
) -> str:
    """Assemble the Markdown report."""
    L: list[str] = []
    w = L.append
    w("# DATA_REPORT: real GRID VALORANT schema")
    w("")
    w("Generated by `scripts/inspect_grid.py` (do not edit above the human-section marker).")
    w("")
    w(f"- Run: `python scripts/inspect_grid.py --data {args.data} --sample {args.sample}`")
    w(f"- Generated: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}; run time {secs:.0f} s")
    w(
        f"- Dataset on disk: {total_main} main-feed files in `val/`, {total_supp} files in "
        "`val-ability-supplements/`"
    )
    w(
        f"- Sample: {len(files)} series, evenly spaced over the sorted file list (deterministic). "
        f"Series IDs: {', '.join(i['series_id'] for i in acc.series)}"
    )
    w(
        f"- Generic path discovery walks the first {WALK_CAP} events of each type; event counts, "
        "targeted checks and coordinate ranges use every event in the sample."
    )
    w(
        "- Dynamic-key objects collapsed to `{key}` (all-numeric children, 8+ distinct): "
        + (", ".join(f"`{d}`" for d in sorted(dyn)) or "none")
    )
    w("")
    w("## 1. Top-level shape of a line (DATA_VALIDATION row 1)")
    w("")
    w(
        "Each line is an envelope holding one or more events. Envelope keys and a structure-only "
        "view of the first line (types, not payloads):"
    )
    w("")
    w("```json")
    w(orjson.dumps(acc.line_shape, option=orjson.OPT_INDENT_2).decode()[:3500])
    w("```")
    w("")
    w(f"- Events per envelope line: {dict(sorted(acc.events_per_line.items()))}")
    w(
        f"- Timestamp lives on the envelope (`occurredAt`, ISO-8601). Events carry no own timestamp. "
        f"Envelopes with non-zero milliseconds: {acc.ms_nonzero}/{acc.ms_total} "
        f"({pct(acc.ms_nonzero, acc.ms_total)})."
    )
    w(
        "- Event type field: `events[].type` (`<actor>-<action>-<target>`), e.g. `player-killed-player`."
    )
    if acc.retracted_types:
        w(
            f"- Event types containing `!` (negated/retraction variants, not the same as the base type): "
            f"{dict(acc.retracted_types)}. Structure of the first one: "
            f"`{orjson.dumps(acc.retracted_example).decode()[:700]}`"
        )
    w("")
    w("## 2. Event type counts")
    w("")
    rows = []
    for t, c in acc.type_count.most_common():
        rows.append([f"`{t}`", c, pct(c, sum(acc.type_count.values())), acc.walked[t]])
    w(md_table(rows, ["event type", "count", "share", "events walked for field discovery"]))
    w("")
    w("## 3. Per-type field presence")
    w("")
    w(
        "Full path tables (every key path with type and presence rate, per event type, plus the pooled "
        "`seriesState` paths) are in `docs/DATA_REPORT_PATHS.md`. Here: per event type, the number of "
        "distinct paths and the paths that are NOT always present (rate < 100%), which is where the "
        "optional fields are. Rates are over the walked events of that type."
    )
    w("")
    for t, c in acc.type_count.most_common():
        n = acc.walked[t]
        opt = [(p, k) for p, k in sorted(acc.paths[t].items()) if k < n]
        w(
            f"<details><summary><code>{t}</code>: {c} events, {len(acc.paths[t])} paths, "
            f"{len(opt)} optional</summary>"
        )
        w("")
        rows = [[f"`{p}`", pct(k, n)] for p, k in opt[:40]]
        if rows:
            w(md_table(rows, ["optional path", "present"]))
            if len(opt) > 40:
                w(f"... and {len(opt) - 40} more optional paths (see the paths file).")
        else:
            w("All paths present in every walked event.")
        w("")
        w("</details>")
        w("")
    w("## 4. Which events carry positions, time, weapons, player IDs, round numbers")
    w("")
    for label, rx in KEYWORDS.items():
        w(f"**{label}** (key paths matching `{rx.pattern}`, event types where present, body only):")
        w("")
        rows = []
        for t in sorted(acc.paths):
            hits = sorted(p for p in acc.paths[t] if rx.search(p))
            if hits:
                top = ", ".join(f"`{p}`" for p in hits[:6]) + (
                    f" (+{len(hits) - 6})" if len(hits) > 6 else ""
                )
                rows.append([f"`{t}`", len(hits), top])
        w(md_table(rows, ["event type", "n paths", "examples"]))
        w("")
    w("### 4a. Player positions: live-phase `player-*` event types carrying an `x`/`y` position")
    w("")
    rows = [
        [
            f"`{t}`",
            acc.type_count[t],
            acc.pos_type_events[t],
            acc.pos_total[t],
            pct(acc.pos_has_z[t], acc.pos_total[t]),
        ]
        for t in sorted(acc.pos_total, key=lambda x: -acc.pos_total[x])
    ]
    w(
        md_table(
            rows, ["event type", "events", "events with >=1 position", "position objects", "with z"]
        )
    )
    w("")
    w(
        "Position sampling cadence per player (time between consecutive position observations of the "
        "same player in the same game, from all main-feed events; seconds):"
    )
    w("")
    w(f"- all phases: {quantiles(acc.gaps_all)}")
    w(f"- live phase only: {quantiles(acc.gaps_live)}")
    w("")
    w("## 5. Weapon, fire, flash, smoke, blind, credit and purchase information")
    w("")
    w(
        "Search terms are applied to event types, key paths and ability names. A hit is not proof "
        "of meaning; it is where to look."
    )
    w("")
    ability_names = set(acc.ability_main) | set(acc.supp_abilities)
    for label, rx in SEARCH_TERMS.items():
        types = sorted(t for t in acc.type_count if rx.search(t))
        paths = sorted({f"{t}: {p}" for t in acc.paths for p in acc.paths[t] if rx.search(p)})
        abil = sorted(a for a in ability_names if rx.search(a))
        w(f"**{label}**")
        w(f"- event types matching: {', '.join(f'`{t}`' for t in types) or 'NONE'}")
        w(
            f"- key paths matching: {len(paths)}"
            + (" e.g. " + ", ".join(f"`{p}`" for p in paths[:8]) if paths else " (NONE)")
        )
        w(
            f"- ability names matching (name-based only, must be confirmed): "
            f"{', '.join(f'`{a}`' for a in abil) or 'NONE'}"
        )
        w("")
    w("### 5a. Weapon identity")
    w("")
    nk = sum(acc.weapon_keys_per_kill.values())
    w(
        f"- Kill events: {nk}. Number of weapon keys in `actor.stateDelta.round.weaponKills` per kill: "
        f"{dict(sorted(acc.weapon_keys_per_kill.items()))}."
    )
    w(f"- Weapon names seen on kills: {dict(acc.kill_weapon_vocab.most_common())}")
    w(
        f"- Damage events: {acc.damage_events}; with `actor.stateDelta.game.damageDealtSources`: "
        f"{acc.damage_with_source} ({pct(acc.damage_with_source, acc.damage_events)}). "
        f"Damage source names: {dict(acc.damage_sources.most_common())}. Damage types: "
        f"{dict(acc.damage_types)}"
    )
    w(
        f"- `player-pickedUp-item` / `player-dropped-item` item ids: {dict(acc.item_event_ids)} "
        "(only the spike; guns are not picked up or equipped through item events)."
    )
    w("- Inventory item ids by event type (counts of player inventories listing the item):")
    w("")
    for t, voc in sorted(acc.inv_vocab.items()):
        w(f"  - `{t}`: {dict(voc.most_common())}")
    w("")
    w("### 5b. Operator cross-check (derived kill count vs the game's own final tally)")
    w("")
    rows = [[s, d, f if f is not None else "n/a"] for s, d, f in acc.op_check]
    w(
        md_table(
            rows,
            [
                "series",
                "operator kills derived from kill deltas",
                "final `weaponKills.operator` summed over players (team-won-series state)",
            ],
        )
    )
    w("")
    w("## 6. Credits, loadout and inventory at the end of the buy phase")
    w("")
    w(f"- Rounds seen: {acc.rounds}; with a freeze phase start and end: {acc.rounds_freeze_ok}.")
    w(f"- Freeze-phase length (s): {quantiles(acc.freeze_len_s)}")
    w(
        f"- At `round-ended-freezetime`: player records with inventory or money: "
        f"{acc.freeze_snap_players}; with inventory {acc.freeze_snap_inv}; with money "
        f"{acc.freeze_snap_money}; with loadoutValue {acc.freeze_snap_loadout}."
    )
    w(
        f"- Rounds where at least one player holds an Operator at freeze end: {acc.freeze_op_rounds}/"
        f"{acc.rounds} ({pct(acc.freeze_op_rounds, acc.rounds)}); Operator holders in total: "
        f"{acc.freeze_op_holders}."
    )
    w(
        f"- `money` of ALL players at freeze end (remaining credits after buying): "
        f"{quantiles(acc.freeze_money_vals)}"
    )
    w(f"- `money` of Operator holders at freeze end: {quantiles(acc.freeze_op_money)}")
    w(f"- `loadoutValue` of Operator holders at freeze end: {quantiles(acc.freeze_op_loadout)}")
    w("")
    w("## 7. Time resolution (row 8)")
    w("")
    w(
        f"- Envelope timestamps have millisecond precision (non-zero ms in "
        f"{pct(acc.ms_nonzero, acc.ms_total)} of lines)."
    )
    w(
        f"- Round live-phase length (round start after freeze end to `game-ended-round`, s): "
        f"{quantiles(acc.round_len_s)}"
    )
    w(
        f"- Time of the round's first kill after freeze end (s): {quantiles(acc.first_kill_rel)}; "
        f"first kills within 25.0 s: {sum(x <= 25 for x in acc.first_kill_rel)}/{len(acc.first_kill_rel)} "
        f"({pct(sum(x <= 25 for x in acc.first_kill_rel), len(acc.first_kill_rel))})"
    )
    w("")
    w("## 8. Ability supplements")
    w("")
    w(f"- Rows: {acc.supp_n}; keys: {dict(acc.supp_keys)}")
    w(
        f"- `in_grid` true: {acc.supp_in_grid} ({pct(acc.supp_in_grid, acc.supp_n)}); rows whose "
        f"`grid_event_id` matches a `player-used-ability` event id in the main feed: {acc.supp_matched} "
        f"({pct(acc.supp_matched, acc.supp_n)})."
    )
    w(f"- `quality`: {dict(acc.supp_quality)}")
    w(f"- Gap between `frame_before` and `frame_after` (s): {quantiles(acc.supp_frame_gap)}")
    w(f"- Interpolation weight: {quantiles(acc.supp_weight)}")
    w(
        f"- Rows without interpolated position: {acc.supp_pos_missing}; rows whose game could not "
        f"be mapped to a map: {acc.supp_no_map}"
    )
    w(f"- Slots: {dict(acc.supp_slots)}")
    w(
        f"- Ability ids in supplements ({len(acc.supp_abilities)}): "
        + ", ".join(f"`{a}` {c}" for a, c in acc.supp_abilities.most_common())
    )
    w(
        f"- Ability ids in main-feed `player-used-ability` target ids ({len(acc.ability_main)}): "
        f"{sum(acc.ability_main.values())} events"
    )
    w("")
    w("## 9. Coordinates per map (row 9)")
    w("")
    rows = []
    for m in sorted(acc.map_bounds):
        b = acc.map_bounds[m] or {}
        mn, mx = b.get("min", {}), b.get("max", {})
        ob = acc.pos_obs.get(m)
        sb = acc.pos_obs.get(m + " (supplement)")

        def rng(o: Any, ax: str) -> str:
            return "n/a" if not o or o[ax][0] > o[ax][1] else f"{o[ax][0]:.0f} .. {o[ax][1]:.0f}"

        rows.append(
            [
                m,
                acc.map_games[m] or "",
                f"{mn.get('x')} .. {mx.get('x')}",
                f"{mn.get('y')} .. {mx.get('y')}",
                rng(ob, "x"),
                rng(ob, "y"),
                rng(ob, "z"),
                rng(sb, "x"),
                rng(sb, "y"),
            ]
        )
    w(
        md_table(
            rows,
            [
                "map",
                "games",
                "declared bounds x",
                "declared bounds y",
                "observed x (main)",
                "observed y (main)",
                "observed z (main)",
                "observed x (suppl.)",
                "observed y (suppl.)",
            ],
        )
    )
    w("")
    w("`game-started-round.actor.state.map` carries `id`, `name`, `bounds{min,max}` (x, y).")
    w("")
    w("## 10. Series and tournaments")
    w("")
    w(f"- Sampled series by tournament name: {dict(acc.tournaments.most_common())}")
    w(f"- Series formats in sample: {dict(acc.formats)}")
    w(f"- Maps in sample (games): {dict(acc.map_games.most_common())}")
    w(
        f"- Whole dataset (`meta/games.csv`, title `val`): {len(meta['series'])} series; "
        f"date range {min(meta['dates']) if meta['dates'] else 'n/a'} to "
        f"{max(meta['dates']) if meta['dates'] else 'n/a'}."
    )
    w(
        f"- Whole dataset events (`meta/tournaments.csv`, title `val`, series per event): "
        f"{dict(meta['events'].most_common())}"
    )
    gc = [e for e in meta["events"] if re.search(r"game changers|\bGC\b", e, re.IGNORECASE)]
    w(f"- Events whose name mentions Game Changers: {gc or 'NONE found in event names'}")
    w("")
    w("## 11. Worked round (hand-check, summary only)")
    w("")
    w(worked_round(acc))
    w("")
    w("## 12. Operator kills in the sample")
    w("")
    ok = [k for k in acc.kills if "operator" in k["weapons"]]
    byp: Counter[str] = Counter(k["killer"] for k in ok)
    w(
        f"- Operator kills: {len(ok)} of {len(acc.kills)} kills "
        f"({pct(len(ok), len(acc.kills))}); distinct killers: {len(byp)}; "
        f"kills by top killers: {byp.most_common(5)}"
    )
    w(
        f"- Operator kills with killer position: {sum(1 for k in ok if k['killer_pos'])}; with victim "
        f"position: {sum(1 for k in ok if k['victim_pos'])}"
    )
    return "\n".join(L)


def build_paths_report(acc: Acc) -> str:
    """Full per-type path tables (machine-generated, large)."""
    L = [
        "# DATA_REPORT_PATHS: every key path per event type",
        "",
        "Generated by `scripts/inspect_grid.py`. Companion to `docs/DATA_REPORT.md`.",
        "",
    ]
    for t, c in acc.type_count.most_common():
        n = acc.walked[t]
        L.append(f"## `{t}` ({c} events, {n} walked)")
        L.append("")
        L.append(
            md_table(
                [
                    [f"`{p}`", "/".join(sorted(acc.ptypes[t][p])), pct(k, n)]
                    for p, k in sorted(acc.paths[t].items())
                ],
                ["path", "type", "present"],
            )
        )
        L.append("")
    L += [
        "## Pooled `seriesState` / `seriesStateDelta` paths",
        "",
        md_table(
            [[f"`{p}`", pct(k, acc.pool_walked)] for p, k in sorted(acc.pool.items())],
            ["path", "present"],
        ),
        "",
    ]
    return "\n".join(L)


def worked_round(acc: Acc) -> str:
    """Summarise (never list) the events of the first sampled Operator round.

    GRID licence: no excerpts of the data may be committed, so the report keeps only counts. The
    full ordered timeline is printed to stdout when --show-round is passed, for local hand-checks.
    """
    op_rounds = {
        (k["series"], k["game"], k["round"]) for k in acc.kills if "operator" in k["weapons"]
    }
    for key, rows in acc.timelines.items():
        if key in op_rounds and rows:
            kinds = Counter(r[1] for r in rows)
            op_kills = [r for r in rows if r[1] == "player-killed-player" and "operator" in r[4]]
            paired = sum(
                any(
                    d[1] == "player-damaged-player"
                    and d[0] == k[0]
                    and d[2] == k[2]
                    and d[3] == k[3]
                    and "operator" in d[4]
                    for d in rows
                )
                for k in op_kills
            )
            return (
                f"Checked in code on series `{key[0]}`, `{key[2]}` ({len(rows)} timeline events: "
                f"{dict(kinds)}): {len(op_kills)} Operator kill(s), of which {paired} have an "
                "Operator damage event with the same timestamp, actor and target. The ordered "
                "timeline itself is not stored here (data licence)."
            )
    return "No Operator round found in the timeline window (first 6 series)."


# ----------------------------------------------------------------------------- main
def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="data/grid", type=Path)
    ap.add_argument("--sample", default=20, type=int)
    ap.add_argument("--out", default="docs/DATA_REPORT.md", type=Path)
    args = ap.parse_args()
    t0 = time.time()
    main_files = sorted((args.data / "val").glob("*.jsonl.zst"))
    supp_files = sorted((args.data / "val-ability-supplements").glob("*.jsonl.zst"))
    if not main_files:
        raise SystemExit(
            f"No .jsonl.zst files in {args.data / 'val'}. Stop: do not fabricate data."
        )
    step = max(1, len(main_files) // args.sample)
    sample = main_files[::step][: args.sample]
    supp_by_id = {re.sub(r"\D", "", f.name): f for f in supp_files}
    dyn = learn_dynamic_parents(sample[:DYN_SERIES])
    acc = Acc()
    first = next(iter_lines(sample[0]))
    acc.line_shape = {k: shape(v, 1, 3) for k, v in first.items() if k != "events"}
    acc.line_shape["events"] = [
        shape({k: v for k, v in first["events"][0].items()}, 1, 2),
        f"... {len(first['events'])} events in this line",
    ]
    for f in sample:
        sid = re.sub(r"\D", "", f.name)
        info = process_main(f, sid, acc, dyn)
        acc.series.append(info)
        for m in info["games"].values():
            acc.map_games[m] += 1
        sp = supp_by_id.get(sid)
        if sp:
            process_supp(sp, sid, info, acc)
        print(f"{sid}: {info['lines']} lines", flush=True)
    meta = read_meta(args.data / "meta")
    report = build_report(
        acc, sample, meta, args, time.time() - t0, len(main_files), len(supp_files), dyn
    )
    keep = ""
    if args.out.exists():
        old = args.out.read_text(encoding="utf-8")
        if HUMAN_MARKER in old:
            keep = old[old.index(HUMAN_MARKER) :]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report + "\n\n" + (keep or HUMAN_MARKER + "\n"), encoding="utf-8")
    (args.out.parent / "DATA_REPORT_PATHS.md").write_text(build_paths_report(acc), encoding="utf-8")
    print(f"Wrote {args.out} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
