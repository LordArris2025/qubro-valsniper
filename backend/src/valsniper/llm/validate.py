"""Validate a brief against the input it was written from (grounding rules, BLUEPRINT 4.3).

Rejects: a cited round or hotspot that is not in the input, a timing window that is not the
input's, a number in the text that is not in the input, a Low-confidence brief with no caveat.
Forces: ``confidence_level`` to follow n (>= 15 high, 8 to 14 medium, below 8 low).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from valsniper.llm.schema import CoachingBrief, DossierInput

NUMBER_RE = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?")
HOTSPOT_TOL = 0.02
SMALL_INTS = {
    1.0,
    2.0,
    3.0,
}  # plain counting words ("top 3") may be written without being in the data


@dataclass
class ValidationResult:
    """Outcome: ``brief`` has the forced confidence applied; ``errors`` lists every rejection."""

    brief: CoachingBrief
    errors: list[str] = field(default_factory=list)
    forced: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when nothing was rejected."""
        return not self.errors


def allowed_numbers(p: DossierInput) -> list[float]:
    """Numbers the text may state: metric values (as is and as percent), n, counts, timing."""
    nums: list[float] = [float(p.operator_rounds), float(p.timing_n)]
    if p.timing_window_sec is not None:
        nums.append(p.timing_window_sec)
    for m in p.metrics:
        nums.append(float(m.n))
        if m.value is not None:
            nums += [m.value, m.value * 100, abs(m.value), abs(m.value) * 100]
        for v in m.details.values():
            if isinstance(v, int | float) and not isinstance(v, bool):
                nums += [float(v), float(v) * 100]
    for h in p.hotspots:
        nums += [float(h.count), h.share, h.share * 100, float(h.cell[0]), float(h.cell[1])]
    return nums


def _number_ok(text_number: str, allowed: list[float]) -> bool:
    x = float(text_number)
    if x in SMALL_INTS:
        return True
    decimals = len(text_number.split(".")[1]) if "." in text_number else 0
    tol = 0.5 * 10**-decimals + 1e-9
    return any(abs(x - a) <= tol for a in allowed)


def _texts(b: CoachingBrief) -> list[tuple[str, str]]:
    out = [("tendency_headline", b.tendency_headline)]
    out += [(f"counter_utility_plan[{i}]", t) for i, t in enumerate(b.counter_utility_plan)]
    out += [(f"map_hotspots[{i}].label", h.label) for i, h in enumerate(b.map_hotspots)]
    out += [(f"caveats[{i}]", t) for i, t in enumerate(b.caveats)]
    return out


def validate_brief(brief: CoachingBrief, payload: DossierInput) -> ValidationResult:
    """Check ``brief`` against ``payload``; see the module docstring for the rules."""
    res = ValidationResult(brief=brief.model_copy(deep=True))
    known = payload.all_evidence()

    cited = list(brief.cited_rounds) + [e for h in brief.map_hotspots for e in h.evidence]
    for e in cited:
        if e not in known:
            res.errors.append(
                f"cited round not in input: {e.series_id}/{e.game_number}/{e.round_number}"
            )

    for i, h in enumerate(brief.map_hotspots):
        if not any(
            abs(h.x - s.x) <= HOTSPOT_TOL and abs(h.y - s.y) <= HOTSPOT_TOL
            for s in payload.hotspots
        ):
            res.errors.append(f"map_hotspots[{i}] ({h.x:.2f}, {h.y:.2f}) is not an input hotspot")

    tw = brief.timing_window_sec
    if tw is not None and (
        payload.timing_window_sec is None or abs(tw - payload.timing_window_sec) > 0.05
    ):
        res.errors.append(
            f"timing_window_sec {tw} is not the input value {payload.timing_window_sec}"
        )

    allowed = allowed_numbers(payload)
    for where, text in _texts(brief):
        for m in NUMBER_RE.findall(text):
            if not _number_ok(m, allowed):
                res.errors.append(f"{where}: number {m} is not in the input")

    if brief.confidence_level != payload.confidence:
        res.forced.append(f"confidence_level {brief.confidence_level} -> {payload.confidence}")
        res.brief.confidence_level = payload.confidence
    if payload.confidence == "low" and not brief.caveats:
        res.errors.append("low-confidence input but the brief has no caveat about the small sample")
    return res
