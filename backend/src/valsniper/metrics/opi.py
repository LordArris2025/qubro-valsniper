"""Opening Pick Index (docs/METRICS.md section 2)."""

from __future__ import annotations

from typing import Any

from valsniper.metrics.common import MetricResult, confidence, side_clause, unique_evidence

WINDOW_S = 25.0

SQL = """
SELECT o.series_id, o.game_number, o.round_number,
  CASE WHEN f.killer_id = o.player_id AND f.weapon = 'operator' THEN 'kill'
       WHEN f.victim_id = o.player_id AND o.held_at_buy_end THEN 'death' END AS duel
FROM operator_rounds o JOIN games g USING (series_id, game_id, session)
LEFT JOIN kills f ON f.series_id = o.series_id AND f.game_id = o.game_id
  AND f.session = o.session AND f.round_number = o.round_number
  AND f.first_in_round AND f.t_live_s <= {window}
WHERE g.valid AND g.map = ? AND o.player_id = ?{side}
"""


def opi(con: Any, player_id: str, map_name: str, side: str | None = None) -> MetricResult:
    """OPI = (op_first_kills - op_first_deaths) / opening_duel_rounds (METRICS.md section 2).

    An opening duel round is an Operator round whose first kill is within 25.0 s of the start of
    the live phase and in which the player is the killer with an Operator or the victim while
    holding one (held at the end of the buy phase; later pick-ups are not visible).
    """
    frag, params = side_clause(side, "o.side")
    rows = con.execute(
        SQL.format(window=WINDOW_S, side=frag), [map_name, player_id, *params]
    ).fetchall()
    n = len(rows)
    duels = [r for r in rows if r[3] is not None]
    kills = sum(r[3] == "kill" for r in duels)
    deaths = sum(r[3] == "death" for r in duels)
    return MetricResult(
        "OPI",
        (kills - deaths) / len(duels) if duels else None,
        n,
        confidence(n),
        unique_evidence([r[:3] for r in duels]),
        {
            "operator_rounds": n,
            "opening_duel_rounds": len(duels),
            "op_first_kills": kills,
            "op_first_deaths": deaths,
            "opening_duel_rate": len(duels) / n if n else None,
        },
    )
