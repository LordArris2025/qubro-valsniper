# Metric definitions (authoritative)

Status: **proposed**. Each definition is confirmed or changed at the end of Phase 0 once the real GRID fields are known. Whatever the final definition is, the code, the UI tooltip and this file must say the same thing.

Common terms
- **Operator round:** a round where the player holds an Operator at any point in the live phase (bought, carried over or picked up).
- **Live phase:** from round start after the buy phase ends until round end.
- **n:** the number of Operator rounds in the sample behind a number. Always shown next to the metric.
- **Confidence:** High n >= 15, Medium 8 to 14, Low < 8. Low-confidence profiles are shown with a warning and the LLM is told to say so.

## 1. Op Presence Rate (OPR)
`OPR = operator_rounds / eligible_rounds`
- **eligible_round:** a round where the player had credits >= 4,700 at the end of the buy phase, or already carried an Operator into the round.
- Split by side (attack/defence) and map.
- Needs: per-round credits or purchase events. Fallback if credits are missing: eligible = rounds where the team bought a full loadout (loadout tier from purchases).

## 2. Opening Pick Index (OPI)
`OPI = (op_first_kills - op_first_deaths) / opening_duel_rounds`
- **opening_duel_round:** an Operator round where the round's first kill event happens within 25.0 s of live-phase start and the player is the killer (with an Operator) or the victim (while holding an Operator).
- `op_first_kills`: such rounds where the player is the killer. `op_first_deaths`: where the player is the victim.
- Also report **opening_duel_rate** = `opening_duel_rounds / operator_rounds` so a high OPI on a tiny denominator is visible.
- Range -1 to +1. Show both n values.

## 3. Anchor Concentration
`AC = (kills_or_shots_in_top3_clusters) / (total_kills_or_shots)` per map and side.
- Positions: the player's position at each Operator shot if shot positions exist; otherwise at each Operator kill and death. State which one was used in the UI.
- Clustering: DBSCAN on normalised minimap coordinates, `eps` and `min_samples` set from the Phase 2 experiments; fallback is a fixed grid of bins (for example 32 x 32).
- High AC means a static anchor; low AC means mobile.

## 4. Utility Disruption Vulnerability (UDV)
`UDV_type = op_deaths_within_3s_after_enemy_<type> / total_op_deaths`, for type in {flash, smoke}; also report overall.
- **Enemy flash:** a flash that blinds the player if a blind event exists; otherwise a flash detonation within a radius R (tuned in Phase 2) of the player and within the 3.0 s window before death.
- **Enemy smoke:** a smoke deployed over or adjacent to the player's position (same radius logic) within the window before death.
- Needs: utility events with time and position (the `val-ability-supplements` files are the expected source).

## 5. Re-Peek Aggression Score
`RPA = shots_followed_by_second_duel_within_4s / operator_shots_that_started_a_duel`
- **Duel:** an engagement with an enemy: damage dealt to, or taken from, an enemy.
- A "second duel" is a new engagement after the first shot, within 4.0 s, starting from the same player.
- Needs: shot (weapon fire) events with timestamps. If the data has only damage/kill events, redefine as: probability of a second damage-or-kill event within 4.0 s of the first one in the round. Document the change here.

## Rules for every metric
- Computed in SQL/NumPy from the normalised tables, never by the LLM.
- Unit test with a hand-computed example (tiny synthetic series) in `backend/tests/`.
- Returned by the API with `n`, `confidence` and the list of evidence `(series_id, game_number, round_number)`.
