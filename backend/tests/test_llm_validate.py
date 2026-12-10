"""The validator is the grounding guarantee: it must reject anything not in the input."""

import pytest
from payloads import R, make_payload
from valsniper.llm.schema import CoachingBrief, EvidenceRef, HotspotOut
from valsniper.llm.validate import validate_brief

FAKE = EvidenceRef(series_id="S9", game_number=7, round_number=99)


def good(**kw) -> CoachingBrief:  # type: ignore[no-untyped-def]
    base = {
        "tendency_headline": "Holds an Operator in 4 rounds; OPR 80% on estimated eligibility.",
        "map_hotspots": [HotspotOut(x=0.5 / 12, y=0.5 / 12, label="Corner cell", evidence=R[:2])],
        "timing_window_sec": 14.2,
        "counter_utility_plan": ["Flash or smoke the main angle: UDV is 0.38 over 8 deaths."],
        "confidence_level": "low",
        "cited_rounds": R[:3],
        "caveats": ["Small sample: 4 Operator rounds."],
    }
    return CoachingBrief(**{**base, **kw})


def test_clean_brief_passes() -> None:
    r = validate_brief(good(), make_payload())
    assert r.ok, r.errors
    assert r.forced == []


def test_made_up_round_is_rejected() -> None:
    r = validate_brief(good(cited_rounds=[*R[:2], FAKE]), make_payload())
    assert not r.ok and "S9/7/99" in r.errors[0]


def test_made_up_round_inside_a_hotspot_is_rejected() -> None:
    h = HotspotOut(x=0.5 / 12, y=0.5 / 12, label="Corner cell", evidence=[FAKE])
    assert not validate_brief(good(map_hotspots=[h]), make_payload()).ok


def test_invented_hotspot_is_rejected() -> None:
    h = HotspotOut(x=0.9, y=0.1, label="Somewhere", evidence=[])
    r = validate_brief(good(map_hotspots=[h]), make_payload())
    assert not r.ok and "not an input hotspot" in r.errors[0]


def test_contradicting_number_is_rejected_and_matching_forms_pass() -> None:
    bad = validate_brief(good(tendency_headline="OPR is 99% for this player."), make_payload())
    assert not bad.ok and "99" in bad.errors[0]
    for text in ("OPR is 80%.", "OPR is 0.8.", "OPR is 0.80.", "Opening pick index 0.33."):
        assert validate_brief(good(tendency_headline=text), make_payload()).ok, text


def test_unsupported_number_in_plan_and_caveat_is_rejected() -> None:
    assert not validate_brief(good(counter_utility_plan=["Use 7 flashes."]), make_payload()).ok
    assert not validate_brief(good(caveats=["Based on 40 rounds."]), make_payload()).ok


def test_confidence_is_forced_to_follow_n() -> None:
    r = validate_brief(good(confidence_level="high"), make_payload("low"))
    assert r.ok and r.brief.confidence_level == "low" and "high -> low" in r.forced[0]
    r2 = validate_brief(good(confidence_level="low"), make_payload("high", n=20))
    assert r2.brief.confidence_level == "high"


def test_timing_window_must_be_the_input_value_or_null() -> None:
    assert not validate_brief(good(timing_window_sec=30.0), make_payload()).ok
    # prompt v4: a brief may not drop a timing window the input has (a live brief did)
    r = validate_brief(good(timing_window_sec=None), make_payload())
    assert not r.ok and "timing_window_sec is null" in r.errors[0]
    no_timing = make_payload().model_copy(update={"timing_window_sec": None}).with_hash()
    assert validate_brief(good(timing_window_sec=None), no_timing).ok


def test_low_confidence_requires_a_caveat() -> None:
    r = validate_brief(good(caveats=[]), make_payload("low"))
    assert not r.ok and "no caveat" in r.errors[0]
    assert validate_brief(good(caveats=[]), make_payload("high", n=20)).ok


def test_input_dataset_hash_is_stable_and_content_sensitive() -> None:
    a, b = make_payload(), make_payload()
    assert a.dataset_hash == b.dataset_hash and len(a.dataset_hash) == 16
    changed = a.model_copy(update={"timing_window_sec": 15.0}).with_hash()
    assert changed.dataset_hash != a.dataset_hash


@pytest.mark.parametrize("bad", [{"tendency_headline": ""}, {"confidence_level": "certain"}])
def test_schema_rejects_malformed_brief(bad: dict) -> None:  # type: ignore[type-arg]
    with pytest.raises(ValueError):
        good(**bad)


def test_number_must_sit_next_to_the_metric_it_belongs_to() -> None:
    # Real failure from the live model: AC (91% here) described as "accuracy".
    bad = good(tendency_headline="The player converted at 91% accuracy.")
    r = validate_brief(bad, make_payload())
    assert (
        not r.ok and "91" in r.errors[0]
    )  # a percentage must be a metric value in a sentence naming it
    ok = good(tendency_headline="The top 3 cells hold 91% of the Operator positions.")
    assert validate_brief(ok, make_payload()).ok
    assert validate_brief(good(tendency_headline="Seen in 4 rounds."), make_payload()).ok
    assert not validate_brief(
        good(tendency_headline="Cells are used 80% of the time."), make_payload()
    ).ok
    assert validate_brief(
        good(tendency_headline="OPR is 80% of eligible rounds."), make_payload()
    ).ok


# Cases found by the independent audit (docs/AUDIT.md): each used to pass the validator.
def test_percentage_that_only_equals_a_count_is_rejected() -> None:
    # 11 is the Anchor n in this payload but not any metric value: "11%" must not pass as OPR.
    r = validate_brief(good(tendency_headline="OPR is 11% of eligible rounds."), make_payload())
    assert not r.ok and "percentage is not a metric value" in r.errors[0]
    assert validate_brief(
        good(tendency_headline="Seen over 11 positions."), make_payload()
    ).ok  # a plain count is fine


def test_spelled_out_numbers_and_the_word_percent_are_rejected() -> None:
    for text in (
        "Seventy-three percent of rounds.",
        "Eight rounds were won.",
        "Hundreds of rounds.",
    ):
        assert not validate_brief(good(tendency_headline=text), make_payload()).ok, text
    assert validate_brief(good(tendency_headline="Two rounds were seen."), make_payload()).ok


def test_a_value_cannot_hide_in_another_metrics_sentence() -> None:
    # 50% is the Re-peek value; "opening duel" is an OPI phrase and must not vouch for it
    bad = validate_brief(good(tendency_headline="The opening duel rate is 50%."), make_payload())
    assert not bad.ok
    assert validate_brief(
        good(tendency_headline="Re-peek: 50% of duels ended in a second engagement."),
        make_payload(),
    ).ok


def test_a_brief_must_cite_evidence_when_the_input_has_some() -> None:
    r = validate_brief(good(cited_rounds=[], map_hotspots=[]), make_payload())
    assert not r.ok and any("cites no evidence" in e for e in r.errors)


def test_inconsistent_input_confidence_is_rejected() -> None:
    p = make_payload("high", n=2)  # 2 Operator rounds can never be high confidence
    r = validate_brief(good(confidence_level="high"), p)
    assert not r.ok and any("inconsistent" in e for e in r.errors)


# Cases found by reading 15 real model briefs (evidence log row 22): each passed the old validator.
def test_opi_is_an_index_and_never_written_as_a_percentage() -> None:
    # Real failures: "wins 64% of opening duels" for OPI +0.636 and "83% success" for +0.833.
    for text in ("Wins 33% of opening duels.", "Opening impact of 33%.", "Opening pick is 33%."):
        r = validate_brief(good(tendency_headline=text), make_payload())
        assert not r.ok and "percentage is not a metric value" in r.errors[0], text
    for text in ("Opening pick index +0.33.", "Opening duels: 2 first kills against 1 first death."):
        assert validate_brief(good(tendency_headline=text), make_payload()).ok, text
    # the share of rounds with an opening duel is a real percentage (0.75 here)
    assert validate_brief(
        good(tendency_headline="An opening duel occurs in 75% of rounds."), make_payload()
    ).ok


def test_compass_words_and_site_names_are_rejected() -> None:
    # Real failures: "Northern hold", "south position", "the eastern hotspot".
    for label in ("Northern hold", "Central anchor", "Primary south position", "A site hold"):
        h = HotspotOut(x=0.5 / 12, y=0.5 / 12, label=label, evidence=[])
        assert not validate_brief(good(map_hotspots=[h]), make_payload()).ok, label
    bad = good(counter_utility_plan=["Clear the eastern hotspot: UDV is 0.38 over 8 deaths."])
    assert not validate_brief(bad, make_payload()).ok
    h = HotspotOut(x=0.5 / 12, y=0.5 / 12, label="Hotspot 1", evidence=R[:2])
    assert validate_brief(good(map_hotspots=[h]), make_payload()).ok


def test_an_empty_plan_is_rejected_when_there_are_rounds() -> None:
    r = validate_brief(good(counter_utility_plan=[]), make_payload())
    assert not r.ok and "counter_utility_plan is empty" in r.errors[0]


def test_a_count_must_be_a_whole_number() -> None:
    # Real failures: "Across 60.00 Operator rounds", "83.00 Operator rounds".
    bad = validate_brief(good(tendency_headline="Across 4.00 Operator rounds."), make_payload())
    assert not bad.ok and "whole number" in bad.errors[0]
    assert validate_brief(good(tendency_headline="Across 4 Operator rounds."), make_payload()).ok


def test_a_hotspot_share_is_not_called_a_share_of_kills() -> None:
    # Real failure: "23% of Operator kills come from the primary hotspot" (it counts deaths too).
    bad = good(tendency_headline="The top 3 cells hold 91% of Operator kills.")
    r = validate_brief(bad, make_payload())
    assert not r.ok and "kill AND death" in r.errors[0]
    ok = good(tendency_headline="The top 3 cells hold 91% of Operator kill and death positions.")
    assert validate_brief(ok, make_payload()).ok


# Cases found by reading 13 real briefs of the prompt-v4 fixture (evidence log row 25).
def test_words_the_data_cannot_support_are_rejected() -> None:
    # Real failures: "buys the Operator" (GRID has no purchase events), "arrives late" (no round
    # length baseline), "the preferred setup" (no such data), "the listed positions" (nothing listed).
    for text in (
        "The player buys the Operator in 49% of eligible rounds.",
        "First Operator damage arrives late in the round.",
        "Deny the preferred setup before 14.2 seconds.",
        "Smoke the listed positions.",
        "The average time of first damage is 14.2 seconds.",
    ):
        r = validate_brief(good(tendency_headline=text), make_payload())
        assert not r.ok and "not supported by the data" in r.errors[0], text
    ok = "Holds an Operator in 4 rounds; the median time of first damage is 14.2 seconds."
    assert validate_brief(good(tendency_headline=ok), make_payload()).ok


def test_empty_hotspot_list_is_rejected_when_the_input_has_hotspots() -> None:
    # Real failure: 3 briefs returned no hotspots but wrote "Hotspot 1 holds 12%".
    p = make_payload()
    assert p.hotspots
    r = validate_brief(good(map_hotspots=[]), p)
    assert not r.ok and "map_hotspots is empty" in r.errors[0]
    no_hot = p.model_copy(update={"hotspots": []}).with_hash()
    assert validate_brief(good(map_hotspots=[]), no_hot).ok
