#!/usr/bin/env python3
"""Print the five metrics for the players with the most Operator rounds (local check).

Usage: python scripts/show_metrics.py [--db data/valsniper.duckdb] [--players 3] [--maps 2]
Prints player ids only (no names) and aggregates, nothing from raw events.
"""

import argparse

import duckdb
from valsniper.metrics.anchor import anchor_concentration
from valsniper.metrics.opi import opi
from valsniper.metrics.opr import opr
from valsniper.metrics.repeek import repeek
from valsniper.metrics.udv import udv


def fmt(x: float | None) -> str:
    """Format a metric value."""
    return "  n/a" if x is None else f"{x:+.3f}" if x < 0 else f"{x:.3f}"


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default="data/valsniper.duckdb")
    ap.add_argument("--players", type=int, default=3)
    ap.add_argument("--maps", type=int, default=2)
    args = ap.parse_args()
    con = duckdb.connect(args.db, read_only=True)
    top = con.execute(
        "SELECT o.player_id, count(*) n FROM operator_rounds o JOIN games g USING "
        "(series_id, game_id, session) WHERE g.valid GROUP BY 1 ORDER BY n DESC LIMIT ?",
        [args.players],
    ).fetchall()
    for pid, total in top:
        maps = con.execute(
            "SELECT g.map, count(*) n FROM operator_rounds o JOIN games g USING "
            "(series_id, game_id, session) WHERE g.valid AND o.player_id = ? GROUP BY 1 "
            "ORDER BY n DESC LIMIT ?",
            [pid, args.maps],
        ).fetchall()
        print(f"\nplayer {pid}: {total} Operator rounds in valid games")
        for m, _ in maps:
            for side in ("attacker", "defender"):
                r = [f(con, pid, m, side) for f in (opr, opi, anchor_concentration, udv, repeek)]
                a = r[2].details
                print(
                    f" {m:<9}{side:<9} OPR {fmt(r[0].value)} (n={r[0].n}, elig {r[0].details['eligible_rounds']})"
                    f" | OPI {fmt(r[1].value)} (duels {r[1].details['opening_duel_rounds']})"
                    f" | AC {fmt(r[2].value)} base {fmt(a.get('map_baseline'))} (n={r[2].n})"
                    f" | UDV {fmt(r[3].value)} (deaths {r[3].n})"
                    f" | RPA {fmt(r[4].value)} (duels {r[4].n}) [{r[0].confidence}]"
                )


if __name__ == "__main__":
    main()
