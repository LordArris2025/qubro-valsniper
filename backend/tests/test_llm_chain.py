"""Template and provider chain: valid with no key and no cache; cache avoids the live call."""

import asyncio
from pathlib import Path

from payloads import R, make_payload
from valsniper.llm.cache import BriefCache
from valsniper.llm.provider import BriefService, ProviderError
from valsniper.llm.schema import CoachingBrief, DossierInput, EvidenceRef, MetricPayload
from valsniper.llm.template import template_brief
from valsniper.llm.validate import validate_brief


class FakeLive:
    """Counts calls; returns a canned brief or raises."""

    model = "fake-model"

    def __init__(self, brief: CoachingBrief | None = None, error: str | None = None) -> None:
        self.brief, self.error, self.calls = brief, error, 0

    async def generate(self, payload: DossierInput) -> CoachingBrief:
        self.calls += 1
        if self.error:
            raise ProviderError(self.error)
        assert self.brief is not None
        return self.brief


def run(coro):  # type: ignore[no-untyped-def]
    return asyncio.run(coro)


def empty_payload() -> DossierInput:
    ms = [
        MetricPayload(name=n, value=None, n=0, confidence="low")
        for n in ("OPR", "OPI", "AC", "UDV", "RPA")
    ]  # type: ignore[arg-type]
    return DossierInput(player_id="p0", map_name="m1", side="both", operator_rounds=0,
                        confidence="low", metrics=ms).with_hash()  # fmt: skip


def test_template_passes_the_validator_for_every_confidence_and_empty_data() -> None:
    for payload in (
        make_payload("low"),
        make_payload("medium", n=10),
        make_payload("high", n=20),
        empty_payload(),
    ):
        r = validate_brief(template_brief(payload), payload)
        assert r.ok, (payload.confidence, r.errors)


def test_template_hand_values() -> None:
    b = template_brief(make_payload("low"))
    # OPR 0.8 -> 80%; OPI 0.33 with details missing in this payload would raise: the payload has them
    assert "4 rounds" in b.tendency_headline and "80%" in b.tendency_headline
    assert b.timing_window_sec == 14.2 and b.confidence_level == "low"
    assert b.caveats and "Small sample" in b.caveats[0]
    assert len(b.map_hotspots) == 2 and set(b.cited_rounds) <= set(R)
    assert "estimate" in b.counter_utility_plan[1]  # UDV line is labelled an estimate
    # Anchor line compares like with like: top 3 cells (91%) against the top-3 map norm (50%)
    assert "top 3 cells hold 91%" in b.counter_utility_plan[0]
    # excess 0.41 but only 11 positions: not called a personal habit
    assert "41 points above the map norm of 50%" in b.counter_utility_plan[0]
    assert "too little to call a personal habit" in b.counter_utility_plan[0]


def test_no_key_no_cache_returns_valid_template() -> None:
    res = run(BriefService().get_brief(make_payload()))
    assert res.source == "template" and res.warnings == []
    assert validate_brief(res.brief, make_payload()).ok


def test_cache_hit_avoids_the_live_call(tmp_path: Path) -> None:
    p, cache = make_payload(), BriefCache(tmp_path / "c.sqlite")
    cache.put(p, template_brief(p), "live", "m")
    live = FakeLive(error="should not be called")
    res = run(BriefService(cache, live).get_brief(p))
    assert res.source == "cache" and live.calls == 0 and res.model == "m" and res.origin == "live"


def test_live_result_is_cached_then_served_from_cache(tmp_path: Path) -> None:
    p, cache = make_payload(), BriefCache(tmp_path / "c.sqlite")
    live = FakeLive(template_brief(p))
    svc = BriefService(cache, live)
    assert run(svc.get_brief(p)).source == "live"
    assert run(svc.get_brief(p)).source == "cache" and live.calls == 1
    assert run(svc.get_brief(p, refresh=True)).source == "live" and live.calls == 2


def test_live_brief_with_made_up_round_is_rejected_and_falls_back(tmp_path: Path) -> None:
    p = make_payload()
    cheat = template_brief(p).model_copy(
        update={"cited_rounds": [EvidenceRef(series_id="S9", game_number=7, round_number=99)]}
    )
    live = FakeLive(cheat)
    res = run(BriefService(BriefCache(tmp_path / "c.sqlite"), live, attempts=2).get_brief(p))
    assert res.source == "template" and live.calls == 2
    assert any("S9/7/99" in w for w in res.warnings)


def test_provider_error_falls_back_to_template() -> None:
    res = run(BriefService(None, FakeLive(error="timeout"), attempts=2).get_brief(make_payload()))
    assert res.source == "template" and len(res.warnings) == 2 and "timeout" in res.warnings[0]


def test_tampered_cache_entry_is_ignored(tmp_path: Path) -> None:
    p, cache = make_payload(), BriefCache(tmp_path / "c.sqlite")
    bad = template_brief(p).model_copy(
        update={"cited_rounds": [EvidenceRef(series_id="S9", game_number=7, round_number=99)]}
    )
    cache.put(p, bad, "live", "m")
    res = run(BriefService(cache, None).get_brief(p))
    assert res.source == "template" and "cached brief failed validation" in res.warnings[0]


def test_cache_key_changes_with_data(tmp_path: Path) -> None:
    cache = BriefCache(tmp_path / "c.sqlite")
    p = make_payload()
    cache.put(p, template_brief(p), "template")
    changed = p.model_copy(update={"timing_window_sec": 20.0}).with_hash()
    assert cache.get(p) is not None and cache.get(changed) is None
    assert [s.payload.player_id for s in cache.list_all()] == ["p1"]


def test_anchor_line_wording_for_each_excess_band() -> None:
    def line(excess: float, n: int = 20) -> str:
        p = make_payload()
        ms = [
            m.model_copy(update={"n": n, "details": {**m.details, "excess_over_baseline": excess}})
            if m.name == "AC"
            else m
            for m in p.metrics
        ]
        return template_brief(p.model_copy(update={"metrics": ms})).counter_utility_plan[0]

    assert "no more concentrated than usual" in line(-0.03)
    assert "4 points above" in line(0.04) and "within the range typical" in line(0.04)
    assert "13 points above" in line(0.13) and "within the range typical" in line(0.13)  # boundary
    assert "more than for most Operator players" in line(0.14) and "distinct habit" in line(0.14)
    assert "too little to call a personal habit" in line(0.14, n=14)
