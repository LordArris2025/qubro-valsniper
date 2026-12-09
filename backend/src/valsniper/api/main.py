"""App factory used by uvicorn: ``uvicorn --factory valsniper.api.main:build_app``.

Mode: live if the local database exists (and VALSNIPER_MODE is not ``fixtures``), otherwise the
committed fixture file. A Muse key (MUSE_API_KEY) is optional; without it the cache and the
deterministic template are used.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
from fastapi import FastAPI

from valsniper.api.app import create_app
from valsniper.api.sources import FixtureSource, LiveSource
from valsniper.llm.cache import BriefCache
from valsniper.llm.muse_spark import provider_from_env
from valsniper.llm.provider import BriefService

DEFAULT_DB = "data/valsniper.duckdb"
DEFAULT_FIXTURES = "fixtures/llm_cache/demo.sqlite"
DEFAULT_CACHE = "data/cache/briefs.sqlite"


def build_app() -> FastAPI:
    """Create the app from environment settings."""
    db = Path(os.environ.get("VALSNIPER_DB", DEFAULT_DB))
    fixtures = Path(os.environ.get("VALSNIPER_FIXTURES", DEFAULT_FIXTURES))
    force_fixtures = os.environ.get("VALSNIPER_MODE", "") == "fixtures"
    if db.exists() and not force_fixtures:
        source: LiveSource | FixtureSource = LiveSource(duckdb.connect(str(db), read_only=True))
        cache = BriefCache(os.environ.get("VALSNIPER_CACHE", DEFAULT_CACHE))
    elif fixtures.exists():
        source = FixtureSource(fixtures)
        cache = BriefCache(fixtures, readonly=True)
    else:
        raise RuntimeError(
            f"No data: neither the database {db} nor the fixture file {fixtures} exists. "
            "Run `python -m valsniper.ingest` or restore the committed fixtures."
        )
    static = Path(os.environ.get("VALSNIPER_STATIC", "frontend/dist"))
    return create_app(source, BriefService(cache, provider_from_env()), static)
