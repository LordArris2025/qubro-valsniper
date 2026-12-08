"""Streaming reader for GRID ``.jsonl.zst`` files (main feed and ability supplements).

Bad lines are counted and logged, never fatal. A corrupt zstd frame ends the stream early and is
counted as a read error.
"""

from __future__ import annotations

import io
import logging
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import orjson
import zstandard
from pydantic import BaseModel, ValidationError

from valsniper.ingest.schema import AbilityCast, Envelope

log = logging.getLogger(__name__)


@dataclass
class ParseStats:
    """Counters for one parse run (add several with ``+=`` semantics via ``merge``)."""

    lines: int = 0
    blank: int = 0
    bad_json: int = 0
    bad_schema: int = 0
    read_errors: int = 0
    envelopes: int = 0
    events: int = 0
    retractions: int = 0

    @property
    def bad(self) -> int:
        """Lines that could not be used (bad JSON or bad schema)."""
        return self.bad_json + self.bad_schema

    def merge(self, other: ParseStats) -> None:
        """Add another run's counters into this one."""
        for f in self.__dataclass_fields__:
            setattr(self, f, getattr(self, f) + getattr(other, f))


def _iter_models[T: BaseModel](path: Path, model: type[T], stats: ParseStats) -> Iterator[T]:
    with path.open("rb") as fh:
        reader = zstandard.ZstdDecompressor().stream_reader(fh)
        text = io.TextIOWrapper(reader, encoding="utf-8")
        try:
            for no, raw in enumerate(text, start=1):
                stats.lines += 1
                if not raw.strip():
                    stats.blank += 1
                    continue
                try:
                    obj = orjson.loads(raw)
                except orjson.JSONDecodeError:
                    stats.bad_json += 1
                    log.warning("%s line %d: invalid JSON, skipped", path.name, no)
                    continue
                try:
                    yield model.model_validate(obj)
                except ValidationError as exc:
                    stats.bad_schema += 1
                    log.warning(
                        "%s line %d: schema error (%d problems), skipped",
                        path.name,
                        no,
                        exc.error_count(),
                    )
        except (zstandard.ZstdError, UnicodeDecodeError) as exc:
            stats.read_errors += 1
            log.error("%s: read stopped early (%s)", path.name, exc)


def iter_envelopes(path: Path, stats: ParseStats | None = None) -> Iterator[Envelope]:
    """Yield validated envelopes of a main-feed series file in file order."""
    stats = stats if stats is not None else ParseStats()
    for env in _iter_models(path, Envelope, stats):
        stats.envelopes += 1
        stats.events += len(env.events)
        stats.retractions += sum(e.is_retraction for e in env.events)
        yield env


def iter_ability_casts(path: Path, stats: ParseStats | None = None) -> Iterator[AbilityCast]:
    """Yield validated ability-supplement rows of a series file."""
    stats = stats if stats is not None else ParseStats()
    for cast in _iter_models(path, AbilityCast, stats):
        stats.envelopes += 1
        yield cast
