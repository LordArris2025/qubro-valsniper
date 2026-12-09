"""Phase 2 Part A experiments: grid size for Anchor Concentration (results in docs/SPATIAL.md).

Run after ingestion: python scripts/spatial_experiments.py (reads data/valsniper.duckdb).
"""

import collections

import duckdb
import numpy as np

c = duckdb.connect("data/valsniper.duckdb", read_only=True)
rows = c.execute("""
with b as (select series_id,game_id,session,map,min_x,min_y,max_x,max_y from games where valid and map<>'summit'),
kp as (select k.series_id,k.game_id,k.session,k.round_number,k.killer_id pid,k.killer_side side,k.killer_x x,k.killer_y y,'kill' kind,b.map,b.min_x,b.min_y,b.max_x,b.max_y
       from kills k join b using(series_id,game_id,session) where k.weapon='operator'),
dp as (select k.series_id,k.game_id,k.session,k.round_number,k.victim_id pid,k.victim_side side,k.victim_x x,k.victim_y y,'death' kind,b.map,b.min_x,b.min_y,b.max_x,b.max_y
       from kills k join b using(series_id,game_id,session)
       join operator_rounds o on o.series_id=k.series_id and o.game_id=k.game_id and o.session=k.session and o.round_number=k.round_number and o.player_id=k.victim_id and o.held_at_buy_end)
select * from kp union all select * from dp""").fetchall()
print("points", len(rows))
groups = collections.defaultdict(list)
for sid, gid, sess, rn, pid, side, x, y, kind, m, mnx, mny, mxx, mxy in rows:
    u = (x - mnx) / (mxx - mnx)
    v = (y - mny) / (mxy - mny)
    if not (-0.1 <= u <= 1.1 and -0.1 <= v <= 1.1):
        continue
    groups[(pid, m, side)].append((min(max(u, 0), 0.999999), min(max(v, 0), 0.999999), sid, rn))
big = {k: v for k, v in groups.items() if len(v) >= 15}
print(
    "groups (player,map,side):",
    len(groups),
    "with n>=15:",
    len(big),
    " n>=8:",
    sum(len(v) >= 8 for v in groups.values()),
)


def top3(pts, N):
    cnt = collections.Counter((int(u * N), int(v * N)) for u, v, *_ in pts)
    return sum(sorted(cnt.values(), reverse=True)[:3]) / len(pts)


def ranks(a):
    return np.argsort(np.argsort(a))


print("N     median_top3  IQR(p25-p75)  split-half spearman")
for N in (8, 12, 16, 24, 32, 48, 64):
    vals = [top3(v, N) for v in big.values()]
    a = [top3(v[0::2], N) for v in big.values()]
    b = [top3(v[1::2], N) for v in big.values()]
    rho = np.corrcoef(ranks(a), ranks(b))[0, 1]
    print(
        f"{N:<5} {np.median(vals):.3f}        {np.percentile(vals, 25):.3f}-{np.percentile(vals, 75):.3f}   {rho:.3f}"
    )

print("\n--- controlled for n: excess over a random baseline (same map, same n, 20 draws) ---")
rng = np.random.default_rng(7)
bymap = collections.defaultdict(list)
for (pid, m, side), v in groups.items():
    bymap[m] += [(u, w) for u, w, *_ in v]
pool = {m: np.array(p) for m, p in bymap.items()}


def top3_arr(arr, N):
    idx = (arr[:, 0] * N).astype(int) * N + (arr[:, 1] * N).astype(int)
    cnt = np.bincount(idx)
    return np.sort(cnt)[::-1][:3].sum() / len(arr)


def excess(pts, m, N, draws=20):
    arr = np.array([(u, v) for u, v, *_ in pts])
    act = top3_arr(arr, N)
    base = np.mean(
        [top3_arr(pool[m][rng.integers(0, len(pool[m]), len(arr))], N) for _ in range(draws)]
    )
    return act - base


items = list(big.items())
print("N     median_excess  share_players_above_baseline  split-half spearman(excess)")
for N in (8, 12, 16, 24, 32, 48, 64):
    ex = [excess(v, k[1], N) for k, v in items]
    ea = [excess(v[0::2], k[1], N) for k, v in items]
    eb = [excess(v[1::2], k[1], N) for k, v in items]
    rho = np.corrcoef(ranks(ea), ranks(eb))[0, 1]
    print(
        f"{N:<5} {np.median(ex):+.3f}          {np.mean(np.array(ex) > 0):.2f}                          {rho:.3f}"
    )

print("\n--- by sample size (excess split-half spearman) ---")
for lo, hi in ((15, 24), (25, 39), (40, 999)):
    sel = [(k, v) for k, v in items if lo <= len(v) <= hi]
    if len(sel) < 8:
        print(lo, hi, "groups", len(sel), "too few")
        continue
    for N in (12, 16, 24):
        ea = [excess(v[0::2], k[1], N) for k, v in sel]
        eb = [excess(v[1::2], k[1], N) for k, v in sel]
        print(
            f"n {lo}-{hi}: groups {len(sel):3d}  N={N:<3} rho={np.corrcoef(ranks(ea), ranks(eb))[0, 1]:+.3f}  median excess={np.median([excess(v, k[1], N) for k, v in sel]):+.3f}"
        )
print(
    "groups by n:",
    collections.Counter(min(len(v) // 10 * 10, 60) for v in groups.values() if len(v) >= 10),
)
