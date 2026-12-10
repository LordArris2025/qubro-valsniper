#!/usr/bin/env python3
"""Independent recomputation of Anchor Concentration (AC) and UDV, written from docs/METRICS.md
and docs/SPATIAL.md. It does NOT import any valsniper code; it needs only `duckdb`.

What it reads (read-only):
  - data/valsniper.duckdb   the ingested tables (games, kills, damage, round_players, casts)
  - fixtures/llm_cache/demo.sqlite   the numbers the app shows (payload_json of each brief), to compare

Run from the repository root:   .venv/bin/python scripts/recompute_ac_udv.py
Options: --db PATH  --fixture PATH  --draws N  --verbose

It prints, for each of the 18 demo profiles, my value next to the app's value and MATCH or DIFF.
Where a definition has more than one reading, it also prints the alternative readings, so a DIFF can
be traced to a definition and not guessed at. Nothing is written.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sqlite3
import sys
from collections import Counter

import duckdb

GRID = 12  # METRICS.md / SPATIAL.md: 12 x 12 bins
TOP = 3
OFF_MAP_FRACTION = 0.10  # more than 10% of the map size outside the bounds: dropped; inside that: clamped
WINDOW_MS = 3000  # UDV: enemy cast within 3.0 s before the death
ANGLE_DEG = 30.0  # UDV: angle between the caster's view and the direction to the victim
FLASH = {"flashpoint", "flash-drive", "blindside", "dizzy", "curveball"}
SMOKE = {"sky-smoke", "dark-cover", "nebula-dissipate", "poison-cloud", "toxic-screen", "cloudburst"}
BORDERLINE = {"guiding-light", "paranoia", "cyber-cage", "high-tide", "cascade"}
SIDES = ("attacker", "defender", "both")
DEMO = {  # the 18 demo profiles: player -> maps
    "15059": ("lotus", "ascent"),
    "12780": ("lotus", "haven"),
    "41138": ("split", "haven"),
}


# ---------------------------------------------------------------- geometry
def cell(x, y, b):
    """Cell (col,row) of a world point on a GRID x GRID grid of the map bounds, or None if off-map."""
    min_x, min_y, max_x, max_y = b
    w, h = max_x - min_x, max_y - min_y
    u, v = (x - min_x) / w, (y - min_y) / h
    lo, hi = -OFF_MAP_FRACTION, 1 + OFF_MAP_FRACTION
    if not (lo <= u <= hi and lo <= v <= hi):
        return None
    u, v = min(1.0, max(0.0, u)), min(1.0, max(0.0, v))
    return (min(GRID - 1, int(u * GRID)), min(GRID - 1, int(v * GRID)))


def top3_share(cells):
    c = Counter(cells)
    n = sum(c.values())
    if n == 0:
        return None
    return sum(v for _, v in c.most_common(TOP)) / n


# ---------------------------------------------------------------- data access
def side_ok(side, s):
    return side == "both" or s == side


def operator_points(con, map_name, side, player=None, broad=False):
    """Operator kill positions (killer) and Operator death positions (victim) on a map, valid games.

    SPATIAL.md: kills = the killer at each Operator kill; deaths = the victim who held an Operator at
    the end of the buy phase. `broad` also counts a victim who dealt Operator damage earlier in the
    round (METRICS.md section 4 wording for an Operator death).
    Returns a list of (cell or None) per point.
    """
    pk = "AND k.killer_id = ?" if player else ""
    pv = "AND k.victim_id = ?" if player else ""
    args_k = [map_name] + ([player] if player else [])
    kills = con.execute(
        f"""SELECT k.killer_x, k.killer_y, k.killer_side, g.min_x, g.min_y, g.max_x, g.max_y
            FROM kills k JOIN games g ON g.series_id = k.series_id AND g.game_id = k.game_id
                 AND g.session = k.session
            WHERE g.valid AND g.map = ? AND k.weapon = 'operator' {pk}""", args_k).fetchall()
    held = "rp.held_at_buy_end"
    if broad:
        held = """(rp.held_at_buy_end OR EXISTS (SELECT 1 FROM damage d WHERE d.series_id = k.series_id
                   AND d.game_id = k.game_id AND d.session = k.session AND d.round_number = k.round_number
                   AND d.attacker_id = k.victim_id AND d.weapon = 'operator' AND d.t_ms <= k.t_ms))"""
    deaths = con.execute(
        f"""SELECT k.victim_x, k.victim_y, k.victim_side, g.min_x, g.min_y, g.max_x, g.max_y
            FROM kills k JOIN games g ON g.series_id = k.series_id AND g.game_id = k.game_id
                 AND g.session = k.session
            JOIN round_players rp ON rp.series_id = k.series_id AND rp.game_id = k.game_id
                 AND rp.session = k.session AND rp.round_number = k.round_number
                 AND rp.player_id = k.victim_id
            WHERE g.valid AND g.map = ? AND {held} {pv}""", args_k).fetchall()
    out = []
    for x, y, s, *b in kills + deaths:
        if x is None or y is None or not side_ok(side, s):
            continue
        out.append(cell(x, y, b))
    return out


def baseline(pool, n, draws, seed=11):
    """Expected top-3 share of n random pool points: Monte Carlo, without and with replacement."""
    pool = [c for c in pool if c is not None]
    rng = random.Random(seed)
    if len(pool) < n or n == 0:
        return None, None
    a = sum(top3_share(rng.sample(pool, n)) for _ in range(draws)) / draws
    b = sum(top3_share(rng.choices(pool, k=n)) for _ in range(draws)) / draws
    return a, b


def op_deaths(con, map_name, side, player, broad=False):
    held = "rp.held_at_buy_end"
    if broad:
        held = """(rp.held_at_buy_end OR EXISTS (SELECT 1 FROM damage d WHERE d.series_id = k.series_id
                   AND d.game_id = k.game_id AND d.session = k.session AND d.round_number = k.round_number
                   AND d.attacker_id = k.victim_id AND d.weapon = 'operator' AND d.t_ms <= k.t_ms))"""
    rows = con.execute(
        f"""SELECT k.series_id, k.game_id, k.session, k.round_number, k.t_ms, k.victim_x, k.victim_y,
                   k.victim_side, rp.team_id
            FROM kills k JOIN games g ON g.series_id = k.series_id AND g.game_id = k.game_id
                 AND g.session = k.session
            JOIN round_players rp ON rp.series_id = k.series_id AND rp.game_id = k.game_id
                 AND rp.session = k.session AND rp.round_number = k.round_number
                 AND rp.player_id = k.victim_id
            WHERE g.valid AND g.map = ? AND k.victim_id = ? AND {held}""", [map_name, player]).fetchall()
    return [r for r in rows if side_ok(side, r[7])]


def disruptions(con, deaths, window_inclusive_zero=True, with_borderline=False):
    """For each death: (flash, smoke) booleans from enemy casts within the window and the angle cone."""
    flash_set = FLASH | ({"guiding-light", "paranoia"} if with_borderline else set())
    smoke_set = SMOKE | ({"cyber-cage", "high-tide", "cascade"} if with_borderline else set())
    res = []
    for sid, gid, ses, rnd, t, vx, vy, _side, team in deaths:
        lo = 0 if window_inclusive_zero else 1
        casts = con.execute(
            """SELECT c.ability, c.x, c.y, c.view_x, c.view_y
               FROM casts c JOIN round_players cp ON cp.series_id = c.series_id AND cp.game_id = c.game_id
                    AND cp.session = c.session AND cp.round_number = c.round_number
                    AND cp.player_id = c.player_id
               WHERE c.series_id = ? AND c.game_id = ? AND c.session = ? AND c.round_number = ?
                 AND cp.team_id <> ? AND c.quality = 'ok'
                 AND (? - c.t_ms) BETWEEN ? AND ?""",
            [sid, gid, ses, rnd, team, t, lo, WINDOW_MS]).fetchall()
        f = s = False
        for ability, cx, cy, wx, wy in casts:
            if None in (cx, cy, wx, wy, vx, vy):
                continue
            dx, dy = vx - cx, vy - cy
            nd, nv = math.hypot(dx, dy), math.hypot(wx, wy)
            if nd == 0 or nv == 0:
                continue
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (dx * wx + dy * wy) / (nd * nv)))))
            if ang <= ANGLE_DEG:
                f |= ability in flash_set
                s |= ability in smoke_set
        res.append((f, s))
    return res


def udv(con, map_name, side, player, **kw):
    broad = kw.pop("broad", False)
    deaths = op_deaths(con, map_name, side, player, broad=broad)
    d = disruptions(con, deaths, **kw)
    n = len(deaths)
    fl, sm = sum(f for f, _ in d), sum(s for _, s in d)
    ov = sum(f or s for f, s in d)
    return {"n": n, "flash": fl, "smoke": sm, "overall": ov,
            "value": (ov / n) if n else None}


# ---------------------------------------------------------------- comparison with the app's numbers
def app_numbers(fx, pid, mp, side):
    row = fx.execute("SELECT payload_json FROM briefs WHERE player_id=? AND map_name=? AND side=?",
                     (pid, mp, side)).fetchone()
    if not row:
        return None
    p = json.loads(row[0])
    return {m["name"]: m for m in p["metrics"]}


def close(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/valsniper.duckdb")
    ap.add_argument("--fixture", default="fixtures/llm_cache/demo.sqlite")
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    con = duckdb.connect(a.db, read_only=True)
    fx = sqlite3.connect(a.fixture)

    sides_seen = con.execute("SELECT DISTINCT killer_side FROM kills").fetchall()
    print("distinct killer_side values in the database:", sorted(str(s[0]) for s in sides_seen))
    print(f"grid {GRID}x{GRID}, window {WINDOW_MS} ms, angle {ANGLE_DEG} deg\n")

    stats = Counter()
    for pid, maps in DEMO.items():
        for mp in maps:
            for side in SIDES:
                app = app_numbers(fx, pid, mp, side)
                if app is None:
                    continue
                print(f"=== {pid} {mp} {side}")
                # ---- AC
                cells = operator_points(con, mp, side, player=pid)
                used = [c for c in cells if c is not None]
                my_ac, my_n = top3_share(used), len(used)
                cnt = Counter(used).most_common(TOP)
                ac = app["AC"]
                ok_n = my_n == ac["n"]
                ok_v = close(my_ac, ac["value"], 5e-4)
                print(f"AC  n: mine {my_n} app {ac['n']} {'MATCH' if ok_n else 'DIFF'} | "
                      f"value: mine {my_ac if my_ac is None else round(my_ac, 4)} app {round(ac['value'], 4)} "
                      f"{'MATCH' if ok_v else 'DIFF'} | top3 counts mine {[c for _, c in cnt]}")
                if not (ok_n and ok_v):
                    broad = [c for c in operator_points(con, mp, side, player=pid, broad=True) if c is not None]
                    print(f"    alternative reading (Operator death also if Operator damage dealt earlier in the "
                          f"round): n {len(broad)} value {top3_share(broad) if broad else None}")
                stats["AC match"] += ok_n and ok_v
                stats["AC total"] += 1
                # ---- baseline (approximate, a different sampling method from the app's)
                pool_all = operator_points(con, mp, side)
                pool_other = pool_all  # pool of all players; own points are inside it
                pool_clean = [c for c in pool_all if c is not None]
                bl_wo, bl_w = baseline(pool_clean, my_n, a.draws)
                app_bl = ac["details"].get("map_baseline")
                app_pool = ac["details"].get("pool_size")
                # The baseline is a random quantity and the app samples it differently, so it cannot match to
                # the last digit. Accept the app's value if it lies inside the band spanned by my two
                # estimates (without and with replacement), widened by 0.015.
                ok_bl = (bl_wo is not None and app_bl is not None
                         and min(bl_wo, bl_w) - 0.015 <= app_bl <= max(bl_wo, bl_w) + 0.015)
                print(f"    map baseline: mine {None if bl_wo is None else round(bl_wo, 4)} "
                      f"(with replacement {None if bl_w is None else round(bl_w, 4)}) app {app_bl} "
                      f"{'MATCH(in band)' if ok_bl else 'DIFF'} | pool size mine {len(pool_clean)} app {app_pool} "
                      f"{'MATCH' if len(pool_clean) == app_pool else 'DIFF'}")
                stats["baseline match"] += ok_bl
                stats["pool match"] += len(pool_clean) == app_pool
                # ---- UDV
                u = udv(con, mp, side, pid)
                ap_u = app["UDV"]
                d = ap_u["details"]
                ok_un = u["n"] == ap_u["n"] == d.get("operator_deaths")
                ok_uv = close(u["value"], ap_u["value"], 5e-4)
                ok_f = u["flash"] == d.get("flash_deaths") and u["smoke"] == d.get("smoke_deaths")
                print(f"UDV n: mine {u['n']} app {ap_u['n']} {'MATCH' if ok_un else 'DIFF'} | "
                      f"flash deaths mine {u['flash']} app {d.get('flash_deaths')} | smoke deaths mine {u['smoke']} "
                      f"app {d.get('smoke_deaths')} {'MATCH' if ok_f else 'DIFF'} | overall value mine "
                      f"{None if u['value'] is None else round(u['value'], 4)} app {round(ap_u['value'], 4)} "
                      f"{'MATCH' if ok_uv else 'DIFF'}")
                if not (ok_un and ok_f and ok_uv) or a.verbose:
                    for label, kw in [
                        ("window strictly before the death", dict(window_inclusive_zero=False)),
                        ("borderline abilities counted too", dict(with_borderline=True)),
                        ("Operator death incl. earlier Operator damage", dict(broad=True)),
                    ]:
                        x = udv(con, mp, side, pid, **kw)
                        print(f"    alt [{label}]: n {x['n']} flash {x['flash']} smoke {x['smoke']} "
                              f"value {None if x['value'] is None else round(x['value'], 4)}")
                stats["UDV match"] += ok_un and ok_f and ok_uv
                stats["UDV total"] += 1
    print("\nSUMMARY")
    print(f"  AC (n and value exact):        {stats['AC match']} of {stats['AC total']}")
    print(f"  UDV (n, flash, smoke, value):  {stats['UDV match']} of {stats['UDV total']}")
    print(f"  map baseline inside my band:   {stats['baseline match']} of {stats['AC total']} (random quantity, different sampling method)")
    print(f"  baseline pool size equal:      {stats['pool match']} of {stats['AC total']}")
    bad = (stats["AC total"] - stats["AC match"]) + (stats["UDV total"] - stats["UDV match"])
    print("RESULT:", "ALL AC AND UDV VALUES RECOMPUTED INDEPENDENTLY" if bad == 0 and stats["AC total"] else f"{bad} DIFFERENCES, read them above")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
