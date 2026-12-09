#!/usr/bin/env python3
"""One real Muse Spark call on a cached dossier, validated like production (needs your key).

Usage: MUSE_API_KEY=... python scripts/check_muse_live.py [--cache data/cache/briefs.sqlite]
Prints the HTTP outcome, whether the brief passed the grounding validator, and the brief. The key
is read from the environment and never printed. Paste the output (it has no secrets) to confirm
the live path, then log it in docs/evidence/EVIDENCE_LOG.md.
"""

import argparse
import asyncio
import sys
import time

from valsniper.llm.cache import BriefCache
from valsniper.llm.muse_spark import provider_from_env
from valsniper.llm.provider import ProviderError
from valsniper.llm.validate import validate_brief


async def run(cache_path: str) -> int:
    """Take the first cached payload, call the live model once, validate."""
    live = provider_from_env()
    if live is None:
        print("MUSE_API_KEY is not set: nothing to check (the app runs offline without it).")
        return 2
    stored = BriefCache(cache_path).list_all()
    if not stored:
        print(f"No cached dossier in {cache_path}: run scripts/build_fixture_cache.py first.")
        return 2
    payload = stored[0].payload
    print(
        f"model={live.model} base={live.base_url} player={payload.player_id} map={payload.map_name}"
    )
    t = time.time()
    try:
        brief = await live.generate(payload)
    except ProviderError as exc:
        print(f"LIVE CALL FAILED after {time.time() - t:.1f}s: {exc}")
        return 1
    result = validate_brief(brief, payload)
    print(f"LIVE CALL OK in {time.time() - t:.1f}s; validator ok={result.ok}")
    print("errors:", result.errors or "none", "| forced:", result.forced or "none")
    print(brief.model_dump_json(indent=2))
    return 0 if result.ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", default="data/cache/briefs.sqlite")
    sys.exit(asyncio.run(run(ap.parse_args().cache)))
