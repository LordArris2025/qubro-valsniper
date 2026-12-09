"""Provider interface and the chain: cache, then live (only with a key), then template."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Literal, Protocol

from valsniper.llm.cache import BriefCache
from valsniper.llm.schema import CoachingBrief, DossierInput
from valsniper.llm.template import template_brief
from valsniper.llm.validate import validate_brief

log = logging.getLogger(__name__)
Source = Literal["cache", "live", "template"]


class ProviderError(Exception):
    """The live provider failed (network, status, timeout or unparsable output)."""


class BriefProvider(Protocol):
    """Anything that can write a brief from a payload (the live model client)."""

    model: str

    async def generate(self, payload: DossierInput) -> CoachingBrief:
        """Return a brief or raise ProviderError."""
        ...


@dataclass
class BriefResult:
    """What the API returns: the brief, where it came from, and anything that went wrong."""

    brief: CoachingBrief
    source: Source
    warnings: list[str] = field(default_factory=list)
    model: str | None = None
    origin: str | None = (
        None  # for a cache hit: how the stored brief was first made (live/template)
    )


class BriefService:
    """Cache first, live second (if configured), deterministic template last."""

    def __init__(
        self, cache: BriefCache | None = None, live: BriefProvider | None = None, attempts: int = 2
    ) -> None:
        self.cache, self.live, self.attempts = cache, live, attempts

    async def get_brief(self, payload: DossierInput, refresh: bool = False) -> BriefResult:
        """Return a validated brief for ``payload``. Never raises for provider problems."""
        warnings: list[str] = []
        if self.cache is not None and not refresh:
            hit = self.cache.get(payload)
            if hit is not None:
                check = validate_brief(hit.brief, payload)
                if check.ok:
                    return BriefResult(check.brief, "cache", warnings, hit.model, hit.source)
                warnings.append("cached brief failed validation and was ignored")
        if self.live is not None:
            for attempt in range(1, self.attempts + 1):
                try:
                    brief = await self.live.generate(payload)
                except ProviderError as exc:
                    warnings.append(f"live provider failed (attempt {attempt}): {exc}")
                    continue
                check = validate_brief(brief, payload)
                if check.ok:
                    if self.cache is not None:
                        self.cache.put(payload, check.brief, "live", self.live.model)
                    return BriefResult(check.brief, "live", warnings, self.live.model, "live")
                warnings.append(
                    f"live brief rejected by the validator (attempt {attempt}): "
                    + "; ".join(check.errors[:3])
                )
        fallback = validate_brief(template_brief(payload), payload)
        if not fallback.ok:  # a bug in the template, never silently ship it
            raise RuntimeError("template brief failed validation: " + "; ".join(fallback.errors))
        return BriefResult(fallback.brief, "template", warnings, None, "template")
