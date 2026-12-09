"""Hand-defined AI payloads for the LLM-layer tests (no database needed)."""

from valsniper.llm.schema import DossierInput, EvidenceRef, HotspotIn, Level, MetricPayload

R = [EvidenceRef(series_id="S1", game_number=1, round_number=n) for n in range(1, 7)]


def _m(
    name: str, value: float | None, n: int, conf: Level, ev: list[EvidenceRef], **details: float
):  # type: ignore[no-untyped-def]
    return MetricPayload(name=name, value=value, n=n, confidence=conf, evidence=ev, details=details)  # type: ignore[arg-type]


def make_payload(confidence: Level = "low", n: int = 4) -> DossierInput:
    """OPR 0.8, OPI 0.33 (3 duels), AC 0.91 over 11 points, UDV 0.38 over 8 deaths, RPA 0.5."""
    return DossierInput(
        player_id="p1",
        map_name="m1",
        side="attacker",
        operator_rounds=n,
        confidence=confidence,
        metrics=[
            _m("OPR", 0.8, n, confidence, R[:4], eligible_rounds=5),
            _m(
                "OPI",
                1 / 3,
                n,
                confidence,
                R[:3],
                opening_duel_rounds=3,
                opening_duel_rate=0.75,
                op_first_kills=2,
                op_first_deaths=1,
            ),
            _m("AC", 10 / 11, 11, "medium", R, map_baseline=0.5, excess_over_baseline=0.41),
            _m("UDV", 0.375, 8, "medium", R[:2], flash=0.25, smoke=0.125),
            _m("RPA", 0.5, 6, "low", R[:3]),
        ],
        hotspots=[
            HotspotIn(cell=(0, 0), x=0.5 / 12, y=0.5 / 12, count=4, share=4 / 11, evidence=R[:4]),
            HotspotIn(cell=(6, 6), x=6.5 / 12, y=6.5 / 12, count=3, share=3 / 11, evidence=R[4:6]),
        ],
        timing_window_sec=14.2,
        timing_n=4,
    ).with_hash()
