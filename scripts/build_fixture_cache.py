#!/usr/bin/env python3
"""Build the demo fixture file: aggregate profiles, map footprints and briefs (no names, no raw events).

Usage: python scripts/build_fixture_cache.py [--players 3] [--maps 2] [--out fixtures/llm_cache/demo.sqlite]

Contents per (player, map, side): metric aggregates, hotspot cells, round cards with coarse 32 x 32
cells (no raw coordinates), the brief. Player names are removed; team names stay. Uses the live
model for briefs if MUSE_API_KEY is set, otherwise the deterministic template. GRID licence: only
aggregates and derived statistics are allowed in the committed fixture; review the file before
committing it (decision 2026-12-09: ids and aggregates only).
"""

import argparse
import asyncio
import sys
from pathlib import Path

import duckdb
from valsniper.api.sources import SIDES, FixtureStore, LiveSource
from valsniper.llm.cache import BriefCache
from valsniper.llm.muse_spark import provider_from_env
from valsniper.llm.provider import BriefService


async def main_async(args: argparse.Namespace) -> int:
    """Write profiles, footprints and one brief per (player, map, side)."""
    out = Path(args.out)
    if out.exists() and args.fresh:
        out.unlink()
    source = LiveSource(duckdb.connect(args.db, read_only=True))
    store, cache = FixtureStore(out), BriefCache(out)
    live = provider_from_env()
    service = BriefService(cache, live)
    maps_done: set[str] = set()
    count = 0
    for player in source.players()[: args.players]:
        for m in source.maps(player.player_id)[: args.maps]:
            for side in SIDES:
                prof = source.profile(player.player_id, m.map, side)
                if prof is None:
                    continue
                store.put_profile(side, prof)
                res = await service.get_brief(prof.payload)
                if res.source != "cache":
                    cache.put(prof.payload, res.brief, res.source, res.model)
                count += 1
                print(f"{player.player_id} {m.map:<9}{side:<9} n={prof.payload.operator_rounds:<4} "
                      f"cards={len(prof.rounds):<3} -> {res.source}"
                      + (f" ({'; '.join(res.warnings)})" if res.warnings else ""))  # fmt: skip
            if m.map not in maps_done:
                fp = source.footprint(m.map)
                if fp is not None:
                    store.put_footprint(fp)
                maps_done.add(m.map)
    print(f"{count} profiles, {len(maps_done)} map outlines in {out} "
          f"({out.stat().st_size // 1024} KB; briefs from "
          f"{'the live model where possible' if live else 'the template only'})")  # fmt: skip
    return 0


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", default="data/valsniper.duckdb")
    ap.add_argument("--out", default="fixtures/llm_cache/demo.sqlite")
    ap.add_argument("--players", type=int, default=3)
    ap.add_argument("--maps", type=int, default=2)
    ap.add_argument("--fresh", action="store_true", help="delete the output file first")
    sys.exit(asyncio.run(main_async(ap.parse_args())))


if __name__ == "__main__":
    main()
