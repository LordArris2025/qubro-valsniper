"""Shared result type, confidence rule and filters (METRICS.md, common terms)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, NamedTuple


class Evidence(NamedTuple):
    """One round behind a number: the only IDs an AI brief may cite."""

    series_id: str
    game_number: int
    round_number: int


@dataclass
class MetricResult:
    """A metric value with its sample size, confidence and evidence rounds."""

    metric: str
    value: float | None
    n: int
    confidence: str
    evidence: list[Evidence] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


def confidence(n: int) -> str:
    """High n >= 15, Medium 8 to 14, Low < 8 (METRICS.md)."""
    if n >= 15:
        return "High"
    return "Medium" if n >= 8 else "Low"


def unique_evidence(rows: list[tuple[Any, Any, Any]]) -> list[Evidence]:
    """Distinct evidence rounds in a stable order."""
    seen: dict[Evidence, None] = {}
    for s, g, r in rows:
        seen[Evidence(str(s), int(g), int(r))] = None
    return sorted(seen)


def side_clause(side: str | None, column: str) -> tuple[str, list[str]]:
    """SQL fragment and parameters restricting a side column ('attacker' or 'defender')."""
    return (f" AND {column} = ?", [side]) if side else ("", [])
