"""Build the AI input payload from the database. Every number here comes from Python/DuckDB."""

from __future__ import annotations

import statistics
from typing import Any

from valsniper.llm.schema import DossierInput, EvidenceRef, HotspotIn, MetricPayload
from valsniper.metrics.anchor import anchor_concentration
from valsniper.metrics.common import MetricResult, side_clause
from valsniper.metrics.opi import opi
from valsniper.metrics.opr import opr
from valsniper.metrics.repeek import repeek
from valsniper.metrics.udv import udv
from valsniper.spatial.clustering import ANCHOR_GRID

MAX_EVIDENCE = 25  # per metric and per hotspot, the first ones in a stable order

TIMING_SQL = """
SELECT min(d.t_live_s) FROM damage d JOIN games g USING (series_id, game_id, session)
WHERE g.valid AND g.map = ? AND d.attacker_id = ? AND d.weapon = 'operator'
  AND d.t_live_s IS NOT NULL{side}
GROUP BY d.series_id, d.game_id, d.session, d.round_number
"""


def _refs(evidence: list[Any]) -> list[EvidenceRef]:
    return [EvidenceRef(**e._asdict()) for e in evidence[:MAX_EVIDENCE]]


def _scalars(details: dict[str, Any]) -> dict[str, float | int | str | bool | None]:
    return {k: v for k, v in details.items() if isinstance(v, float | int | str | bool | None)}


def _payload(r: MetricResult) -> MetricPayload:
    return MetricPayload(
        name=r.metric,  # type: ignore[arg-type]
        value=r.value,
        n=r.n,
        confidence=r.confidence.lower(),  # type: ignore[arg-type]
        evidence=_refs(r.evidence),
        details=_scalars(r.details),
    )


def build_dossier(con: Any, player_id: str, map_name: str, side: str | None = None) -> DossierInput:
    """Compute the five metrics, hotspot cells and timing window for one player, map and side."""
    results = [
        opr(con, player_id, map_name, side),
        opi(con, player_id, map_name, side),
        anchor_concentration(con, player_id, map_name, side),
        udv(con, player_id, map_name, side),
        repeek(con, player_id, map_name, side),
    ]
    ac = results[2]
    hotspots = []
    for cell, count in ac.details.get("top_cells", []):
        evidence = ac.details.get("cell_evidence", {}).get(cell, [])
        hotspots.append(
            HotspotIn(
                cell=cell,
                x=(cell[0] + 0.5) / ANCHOR_GRID,
                y=(cell[1] + 0.5) / ANCHOR_GRID,
                count=count,
                share=count / ac.n if ac.n else 0.0,
                evidence=_refs(evidence),
            )
        )
    frag, params = side_clause(side, "d.attacker_side")
    times = [
        r[0]
        for r in con.execute(
            TIMING_SQL.format(side=frag), [map_name, player_id, *params]
        ).fetchall()
    ]
    n = results[0].n
    return DossierInput(
        player_id=player_id,
        map_name=map_name,
        side=side or "both",  # type: ignore[arg-type]
        operator_rounds=n,
        confidence=results[0].confidence.lower(),  # type: ignore[arg-type]
        metrics=[_payload(r) for r in results],
        hotspots=hotspots,
        timing_window_sec=round(statistics.median(times), 1) if times else None,
        timing_n=len(times),
    ).with_hash()
