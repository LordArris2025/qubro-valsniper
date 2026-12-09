"""Input payload and output contract of the AI layer (docs/BLUEPRINT.md section 4.3).

The model only ever sees ``DossierInput``: aggregated metrics, hotspot cells and the evidence
rounds that exist. Its answer must parse as ``CoachingBrief`` and pass ``validate.validate_brief``.
"""

from __future__ import annotations

import hashlib
from typing import Literal

import orjson
from pydantic import BaseModel, ConfigDict, Field

PROMPT_VERSION = "1"
Side = Literal["attacker", "defender", "both"]
Level = Literal["high", "medium", "low"]


class EvidenceRef(BaseModel):
    """One round that exists in the data: (series_id, game_number, round_number)."""

    model_config = ConfigDict(frozen=True)
    series_id: str
    game_number: int
    round_number: int


class MetricPayload(BaseModel):
    """One metric as computed by Python/DuckDB, with its sample size and evidence."""

    name: Literal["OPR", "OPI", "AC", "UDV", "RPA"]
    value: float | None
    n: int
    confidence: Level
    evidence: list[EvidenceRef] = Field(default_factory=list)
    details: dict[str, float | int | str | bool | None] = Field(default_factory=dict)


class HotspotIn(BaseModel):
    """A fullest anchor cell: centre in the unit square, count, share and the rounds behind it."""

    cell: tuple[int, int]
    x: float
    y: float
    count: int
    share: float
    evidence: list[EvidenceRef] = Field(default_factory=list)


class DossierInput(BaseModel):
    """Everything the AI layer may use for one player, map and side."""

    player_id: str
    map_name: str
    side: Side
    operator_rounds: int
    confidence: Level
    metrics: list[MetricPayload]
    hotspots: list[HotspotIn] = Field(default_factory=list)
    timing_window_sec: float | None = None
    timing_n: int = 0
    dataset_hash: str = ""

    def metric(self, name: str) -> MetricPayload:
        """Return the named metric."""
        return next(m for m in self.metrics if m.name == name)

    def all_evidence(self) -> set[EvidenceRef]:
        """Every round that may be cited."""
        out: set[EvidenceRef] = set()
        for m in self.metrics:
            out.update(m.evidence)
        for h in self.hotspots:
            out.update(h.evidence)
        return out

    def with_hash(self) -> DossierInput:
        """Copy with ``dataset_hash`` set to the SHA-256 of the rest of the content."""
        body = self.model_copy(update={"dataset_hash": ""}).model_dump(mode="json")
        digest = hashlib.sha256(orjson.dumps(body, option=orjson.OPT_SORT_KEYS)).hexdigest()
        return self.model_copy(update={"dataset_hash": digest[:16]})


class HotspotOut(BaseModel):
    """A hotspot named in a brief; it must match an input hotspot."""

    x: float
    y: float
    label: str = Field(min_length=1)
    evidence: list[EvidenceRef] = Field(default_factory=list)


class CoachingBrief(BaseModel):
    """The counter-play brief (the output contract)."""

    tendency_headline: str = Field(min_length=1)
    map_hotspots: list[HotspotOut] = Field(default_factory=list)
    timing_window_sec: float | None = None
    counter_utility_plan: list[str] = Field(default_factory=list)
    confidence_level: Level
    cited_rounds: list[EvidenceRef] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
