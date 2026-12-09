"""Utility Disruption Vulnerability, cast-based estimate (docs/METRICS.md section 4)."""

from __future__ import annotations

import math
from typing import Any

from valsniper.metrics.common import MetricResult, confidence, side_clause, unique_evidence

# PROPOSED from game knowledge, not verified against the data (METRICS.md section 4).
FLASH_ABILITIES = ("flashpoint", "flash-drive", "blindside", "dizzy", "curveball")
SMOKE_ABILITIES = (
    "sky-smoke", "dark-cover", "nebula-dissipate", "poison-cloud", "toxic-screen", "cloudburst",
)  # fmt: skip
WINDOW_MS = 3000
MAX_ANGLE_DEG = 30.0
COS_LIMIT = math.cos(math.radians(MAX_ANGLE_DEG))

DEATHS_SQL = """
SELECT k.series_id, k.game_id, k.session, k.game_number, k.round_number, k.t_ms,
       k.victim_x, k.victim_y, rp.team_id
FROM kills k JOIN games g USING (series_id, game_id, session)
JOIN operator_rounds o ON o.series_id = k.series_id AND o.game_id = k.game_id
  AND o.session = k.session AND o.round_number = k.round_number
  AND o.player_id = k.victim_id AND o.held_at_buy_end
JOIN round_players rp ON rp.series_id = k.series_id AND rp.game_id = k.game_id
  AND rp.session = k.session AND rp.round_number = k.round_number AND rp.player_id = k.victim_id
WHERE g.valid AND g.map = ? AND k.victim_id = ? AND k.victim_x IS NOT NULL{side}
"""

CASTS_SQL = """
SELECT c.ability, c.x, c.y, c.view_x, c.view_y
FROM casts c JOIN players p ON p.series_id = c.series_id AND p.game_id = c.game_id
  AND p.session = ? AND p.player_id = c.player_id
WHERE c.series_id = ? AND c.game_id = ? AND c.quality = 'ok' AND c.x IS NOT NULL
  AND c.view_x IS NOT NULL AND p.team_id <> ? AND c.t_ms BETWEEN ? AND ?
  AND c.ability IN ({abilities})
"""


def _faces(cast: tuple[Any, ...], vx: float, vy: float) -> bool:
    """True if the caster's horizontal view is within MAX_ANGLE_DEG of the direction to the victim."""
    _, cx, cy, ax, ay = cast
    dx, dy = vx - cx, vy - cy
    nd, na = math.hypot(dx, dy), math.hypot(ax, ay)
    if nd == 0 or na == 0:
        return False
    return (dx * ax + dy * ay) / (nd * na) >= COS_LIMIT - 1e-12


def udv(con: Any, player_id: str, map_name: str, side: str | None = None) -> MetricResult:
    """UDV = Operator deaths after an enemy flash/smoke cast aimed at the victim / Operator deaths.

    Estimate only: GRID has no blind event and no landing position. A death counts as disrupted
    when an enemy cast of the type, with quality ok, occurred within 3.0 s before it and the
    caster's horizontal aim was within 30 degrees of the direction to the victim. Overall = either.
    """
    frag, params = side_clause(side, "rp.side")
    deaths = con.execute(DEATHS_SQL.format(side=frag), [map_name, player_id, *params]).fetchall()
    abilities = FLASH_ABILITIES + SMOKE_ABILITIES
    sql = CASTS_SQL.format(abilities=", ".join("?" * len(abilities)))
    flash_ev, smoke_ev = [], []
    for sid, gid, sess, gno, rno, t_ms, vx, vy, team in deaths:
        casts = con.execute(
            sql, [sess, sid, gid, team, t_ms - WINDOW_MS, t_ms, *abilities]
        ).fetchall()
        hit = [c for c in casts if _faces(c, vx, vy)]
        if any(c[0] in FLASH_ABILITIES for c in hit):
            flash_ev.append((sid, gno, rno))
        if any(c[0] in SMOKE_ABILITIES for c in hit):
            smoke_ev.append((sid, gno, rno))
    n = len(deaths)
    either = set(flash_ev) | set(smoke_ev)
    return MetricResult(
        "UDV",
        len(either) / n if n else None,
        n,
        confidence(n),
        unique_evidence(sorted(either)),
        {
            "estimate": True,
            "flash": len(flash_ev) / n if n else None,
            "smoke": len(smoke_ev) / n if n else None,
            "flash_deaths": len(flash_ev),
            "smoke_deaths": len(smoke_ev),
            "operator_deaths": n,
            "window_s": WINDOW_MS / 1000,
            "max_angle_deg": MAX_ANGLE_DEG,
        },
    )
