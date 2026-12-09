"""Deterministic brief from the metrics: no network, no key, always passes the validator."""

from __future__ import annotations

from valsniper.llm.schema import CoachingBrief, DossierInput, EvidenceRef, HotspotOut

MAX_CITED = 12
MAX_HOTSPOT_EVIDENCE = 5
# 90th percentile of the Anchor excess over the map baseline for players with n >= 15
# (docs/SPATIAL.md, measured: p50 +0.04, p75 +0.09, p90 +0.13). Below it is the usual range.
USUAL_RANGE = 0.13
MIN_POSITIONS = 15


def _pct(x: float) -> str:
    return f"{round(x * 100)}%"


def _cited(p: DossierInput) -> list[EvidenceRef]:
    seen: dict[EvidenceRef, None] = {}
    for m in p.metrics:
        if m.value is None:
            continue
        for e in m.evidence[:3]:
            seen[e] = None
    return list(seen)[:MAX_CITED]


def _headline(p: DossierInput) -> str:
    if p.operator_rounds == 0:
        return (
            f"No Operator rounds recorded for this player on {p.map_name} ({p.side}); "
            "no tendency can be stated."
        )
    opr, opi = p.metric("OPR"), p.metric("OPI")
    text = f"Operator in {p.operator_rounds} rounds on {p.map_name} ({p.side})"
    if opr.value is not None:
        text += f", {_pct(opr.value)} of eligible rounds"
    if opi.value is not None:
        d = opi.details
        verdict = "wins" if opi.value > 0.2 else "loses" if opi.value < -0.2 else "splits"
        won, lost, duels = (
            d.get("op_first_kills"),
            d.get("op_first_deaths"),
            d.get("opening_duel_rounds"),
        )
        if won is not None and lost is not None and duels is not None:
            text += f"; {verdict} the opening duel ({won} won, {lost} lost over {duels} duels)"
        else:
            text += f"; {verdict} the opening duel"
    return text + "."


def _plan(p: DossierInput) -> list[str]:
    plan: list[str] = []
    ac, udv, rpa = p.metric("AC"), p.metric("UDV"), p.metric("RPA")
    if p.hotspots and ac.value is not None:
        top = p.hotspots[0]
        line = (
            f"Busiest Operator cell ({top.cell[0]},{top.cell[1]}) holds {_pct(top.share)} of {ac.n} "
            f"kill and death positions; the top 3 cells hold {_pct(ac.value)}."
        )
        base, exc = ac.details.get("map_baseline"), ac.details.get("excess_over_baseline")
        if isinstance(base, float) and isinstance(exc, float):
            gap = f"{round(exc * 100)} points above the map norm of {_pct(base)}"
            if exc <= 0:
                line += f" The map norm for the top 3 cells is {_pct(base)}, so no more concentrated than usual."
            elif exc <= USUAL_RANGE:
                line += (
                    f" That is {gap}, within the range typical for Operator players in this data, "
                    "so expect the usual angles of this map rather than a personal spot."
                )
            elif ac.n >= MIN_POSITIONS:
                line += (
                    f" That is {gap}, more than for about nine in ten Operator players in this "
                    "data: a distinct habit."
                )
            else:
                line += f" That is {gap}; with only {ac.n} positions that is too little to call a personal habit."
        plan.append(line)
    if udv.value is not None and udv.n > 0:
        flash, smoke = udv.details.get("flash"), udv.details.get("smoke")
        plan.append(
            f"Utility estimate: {_pct(udv.value)} of {udv.n} Operator deaths followed an aimed enemy "
            f"flash or smoke cast (flash {_pct(flash) if isinstance(flash, float) else 'n/a'}, "
            f"smoke {_pct(smoke) if isinstance(smoke, float) else 'n/a'}); based on casts, not on "
            "blind events."
        )
    if rpa.value is not None:
        plan.append(
            f"Re-peek: {_pct(rpa.value)} of {rpa.n} Operator duels were followed by another "
            "engagement within the window; "
            + (
                "do not assume a reset after the first contact."
                if rpa.value >= 0.5
                else "a reset after the first contact is more likely than a re-peek."
            )
        )
    if p.timing_window_sec is not None and p.timing_n > 0:
        plan.append(
            f"Time utility for the first Operator contact, about {p.timing_window_sec} s after the "
            "round goes live (median)."
        )
    return plan


def _caveats(p: DossierInput) -> list[str]:
    out: list[str] = []
    if p.confidence == "low":
        out.append(
            f"Small sample: only {p.operator_rounds} Operator rounds; treat every number as indicative."
        )
    elif p.confidence == "medium":
        out.append(f"Moderate sample of {p.operator_rounds} Operator rounds.")
    out.append(
        "Eligibility (OPR) and the utility link (UDV) are estimates: GRID has no purchase or blind events."
    )
    return out


def template_brief(p: DossierInput) -> CoachingBrief:
    """Build the brief from the payload with fixed rules; numbers are copied from the payload."""
    hotspots = [
        HotspotOut(
            x=h.x,
            y=h.y,
            label=f"Cell {h.cell[0]},{h.cell[1]}: {h.count} of {p.metric('AC').n} positions",
            evidence=h.evidence[:MAX_HOTSPOT_EVIDENCE],
        )
        for h in p.hotspots
    ]
    return CoachingBrief(
        tendency_headline=_headline(p),
        map_hotspots=hotspots,
        timing_window_sec=p.timing_window_sec,
        counter_utility_plan=_plan(p),
        confidence_level=p.confidence,
        cited_rounds=_cited(p),
        caveats=_caveats(p),
    )
