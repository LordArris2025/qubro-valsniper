"""Re-Peek Aggression Score, damage-or-kill form (docs/METRICS.md section 5)."""

from __future__ import annotations

from typing import Any

from valsniper.metrics.common import MetricResult, confidence, side_clause, unique_evidence

WINDOW_MS = 4000

SQL = """
WITH first_op AS (
  SELECT d.series_id, d.game_id, d.session, d.game_number, d.round_number, min(d.t_ms) AS t1
  FROM damage d JOIN games g USING (series_id, game_id, session)
  WHERE g.valid AND g.map = ? AND d.attacker_id = ? AND d.weapon = 'operator'{side}
  GROUP BY d.series_id, d.game_id, d.session, d.game_number, d.round_number)
SELECT f.series_id, f.game_number, f.round_number,
  EXISTS (SELECT 1 FROM damage x
          WHERE x.series_id = f.series_id AND x.game_id = f.game_id AND x.session = f.session
            AND x.round_number = f.round_number AND (x.attacker_id = ? OR x.victim_id = ?)
            AND x.t_ms > f.t1 AND x.t_ms <= f.t1 + {window}) AS again
FROM first_op f
"""


def repeek(con: Any, player_id: str, map_name: str, side: str | None = None) -> MetricResult:
    """RPA = Operator duels followed by a second damage event within 4.0 s / Operator duels.

    GRID has no shot events, so a duel starts at the player's first Operator damage event of a
    round, and a second engagement is any later damage the player deals to, or takes from, an
    enemy within 4.0 s (METRICS.md section 5 fallback). Same-timestamp events do not count.
    """
    frag, params = side_clause(side, "d.attacker_side")
    rows = con.execute(
        SQL.format(side=frag, window=WINDOW_MS),
        [map_name, player_id, *params, player_id, player_id],
    ).fetchall()
    n = len(rows)
    again = [r for r in rows if r[3]]
    return MetricResult(
        "RPA",
        len(again) / n if n else None,
        n,
        confidence(n),
        unique_evidence([r[:3] for r in again]),
        {
            "operator_duels": n,
            "re_peeks": len(again),
            "window_s": WINDOW_MS / 1000,
            "basis": "damage",
        },
    )
