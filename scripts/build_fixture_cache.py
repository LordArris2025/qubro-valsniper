#!/usr/bin/env python3
"""Fill a brief cache for the demo players (aggregates and evidence IDs only, no names).

Usage: python scripts/build_fixture_cache.py [--players 3] [--maps 2] [--out data/cache/briefs.sqlite]

Uses the live model if MUSE_API_KEY and MUSE_BASE_URL are set, otherwise the deterministic
template. The default output is git-ignored. GRID licence: copy the result into
`fixtures/llm_cache/` (which IS committed) only after deciding that these aggregates may be shown;
the payload holds player ids, metric aggregates and round ids, never raw events or names.
"""

import argparse
import asyncio
import sys

import duckdb
from valsniper.llm.cache import BriefCache
from valsniper.llm.dossier import build_dossier
from valsniper.llm.muse_spark import provider_from_env
from valsniper.llm.provider import BriefService


async def main_async(args: argparse.Namespace) -> int:
    """Build and store one brief per (player, map, side)."""
    con = duckdb.connect(args.db, read_only=True)
    cache = BriefCache(args.out)
    live = provider_from_env()
    service = BriefService(cache, live)
    top = con.execute(
        "SELECT o.player_id FROM operator_rounds o JOIN games g USING (series_id, game_id, session) "
        "WHERE g.valid GROUP BY 1 ORDER BY count(*) DESC LIMIT ?",
        [args.players],
    ).fetchall()
    done = 0
    for (pid,) in top:
        maps = con.execute(
            "SELECT g.map FROM operator_rounds o JOIN games g USING (series_id, game_id, session) "
            "WHERE g.valid AND o.player_id = ? GROUP BY 1 ORDER BY count(*) DESC LIMIT ?",
            [pid, args.maps],
        ).fetchall()
        for (m,) in maps:
            for side in ("attacker", "defender"):
                payload = build_dossier(con, pid, m, side)
                if payload.operator_rounds == 0:
                    continue
                res = await service.get_brief(payload)
                if res.source != "cache":
                    cache.put(payload, res.brief, res.source, res.model)
                done += 1
                print(
                    f"{pid} {m:<9}{side:<9} n={payload.operator_rounds:<4} -> {res.source}"
                    + (f" ({'; '.join(res.warnings)})" if res.warnings else "")
                )
    print(f"{done} briefs in {args.out} (live model: {'yes' if live else 'no, template only'})")
    return 0


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default="data/valsniper.duckdb")
    ap.add_argument("--out", default="data/cache/briefs.sqlite")
    ap.add_argument("--players", type=int, default=3)
    ap.add_argument("--maps", type=int, default=2)
    sys.exit(asyncio.run(main_async(ap.parse_args())))


if __name__ == "__main__":
    main()
