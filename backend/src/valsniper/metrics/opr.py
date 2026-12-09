"""Op Presence Rate (docs/METRICS.md section 1)."""

from __future__ import annotations

from typing import Any

from valsniper.metrics.common import MetricResult, confidence, side_clause, unique_evidence

AFFORD = 4700

SQL = """
WITH p AS (
  SELECT rp.series_id, rp.game_id, rp.session, rp.game_number, rp.round_number, rp.player_id,
         rp.held_at_buy_end, coalesce(rp.money, 0) + coalesce(rp.loadout_value, 0) AS wealth
  FROM round_players rp JOIN games g USING (series_id, game_id, session)
  WHERE g.valid AND g.map = ? AND rp.player_id = ?{side}
)
SELECT p.series_id, p.game_number, p.round_number,
       (o.player_id IS NOT NULL) AS is_op,
       (o.player_id IS NOT NULL OR p.held_at_buy_end OR p.wealth >= {afford}) AS eligible
FROM p LEFT JOIN operator_rounds o USING (series_id, game_id, session, round_number, player_id)
"""


def opr(con: Any, player_id: str, map_name: str, side: str | None = None) -> MetricResult:
    """OPR = operator_rounds / eligible_rounds (METRICS.md section 1).

    eligible: holds an Operator at the end of the buy phase, or money + loadoutValue >= 4,700
    (an estimate), or is an operator round by any evidence. n is the number of Operator rounds.
    """
    frag, params = side_clause(side, "rp.side")
    rows = con.execute(
        SQL.format(side=frag, afford=AFFORD), [map_name, player_id, *params]
    ).fetchall()
    op = [r for r in rows if r[3]]
    eligible = [r for r in rows if r[4]]
    n = len(op)
    return MetricResult(
        "OPR",
        n / len(eligible) if eligible else None,
        n,
        confidence(n),
        unique_evidence([r[:3] for r in op]),
        {"operator_rounds": n, "eligible_rounds": len(eligible), "eligibility_is_estimate": True},
    )
