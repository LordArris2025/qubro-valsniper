# Metric definitions (authoritative)

Status: **proposed**. Each definition is confirmed or changed at the end of Phase 0 once the real GRID fields are known. Whatever the final definition is, the code, the UI tooltip and this file must say the same thing.

Common terms
- **Operator round:** a round where the player holds an Operator at any point in the live phase (bought, carried over or picked up).
- **Live phase:** from round start after the buy phase ends until round end.
- **n:** the number of Operator rounds in the sample behind a number. Always shown next to the metric.
- **Confidence:** High n >= 15, Medium 8 to 14, Low < 8. Low-confidence profiles are shown with a warning and the LLM is told to say so.

## 1. Op Presence Rate (OPR)
`OPR = operator_rounds / eligible_rounds`
- **Phase 0 decision (2026-12-09, human approved "ikut cadangan"):** `money` in GRID is the balance AFTER buying, so the original "credits >= 4,700" test is not usable. Operator ownership at the end of the buy phase is read directly from inventory.
- **operator_round:** the player holds an Operator in `inventory.items[].id == "operator"` at `round-ended-freezetime`, OR deals Operator damage / gets an Operator kill in the round (`damageDealtSources[].source.name` / `weaponKills`), OR has an Operator in the inventory at `game-ended-round`.
- **eligible_round:** the player holds an Operator at the end of the buy phase, OR `money + loadoutValue` at the end of the buy phase >= 4,700 (could afford one; an ESTIMATE, because `loadoutValue` also counts armor and pistol). The UI must say that eligibility is an estimate.
- Every operator_round is also an eligible_round by construction (an Operator found only through damage or end-of-round inventory is added to the denominator).
- Split by side (attack/defence) and map.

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
- **Implemented (Phase 2, docs/SPATIAL.md):** fixed 12 x 12 grid bins (the DBSCAN fallback), positions = the killer at each Operator kill and the victim at each death while holding an Operator at the end of the buy phase, points more than 10% outside the declared map bounds dropped, map `summit` unsupported.
- **Always reported with the map baseline** (the same top-3 share for random Operator positions of the same map, same side, same n). On real data a player is only about 4 percentage points above that baseline on average and the ranking between players is weak (SPATIAL.md section 4), so "high AC" must not be read as "this player is unusually static". Show `AC`, `map_baseline`, `excess` and `n` together.
- High AC relative to the baseline means a static anchor; low means mobile.

## 4. Utility Disruption Vulnerability (UDV)
`UDV_type = op_deaths_after_enemy_<type>_cast / total_op_deaths`, for type in {flash, smoke}; also report overall.
- **Phase 0 decision (2026-12-09, human approved "ikut cadangan"):** GRID has no blind event and no detonation or landing position, only the caster's position, aim and velocity at each cast (`val-ability-supplements`). The radius logic is not possible. UDV is therefore an **ESTIMATE based on casts**, and the UI must label it so.
- **op_death:** the player dies while holding an Operator (Operator held at the end of the buy phase and not dropped, or Operator damage dealt earlier in the round).
- **Counted as disrupted:** an enemy cast of an ability of the given type occurs within **3.0 s before the death**, and the angle between the caster's `view` (interpolated at the cast) and the direction from the caster to the victim is **<= 30 degrees** (angle to be tuned in Phase 2 and recorded here).
- Positions come from the supplement `interpolated` frame. Implemented rule (Phase 2): only casts with `quality = ok` are used (`missing_after` and `gap_exceeded` are skipped); angle is measured in the horizontal plane because main-feed victim positions have no z; the victim position is the kill event's victim position. Series at 1 Hz (VCT Americas 2025) have coarser positions and are not yet down-weighted.
- **Ability classification (PROPOSED, from VALORANT knowledge, NOT verified against the data; human must review before Phase 2 uses it):**
  - flash: `flashpoint`, `flash-drive`, `blindside`, `dizzy`, `curveball`; borderline: `guiding-light`, `paranoia`.
  - smoke: `sky-smoke`, `dark-cover`, `nebula-dissipate`, `poison-cloud`, `toxic-screen`, `cloudburst`; borderline (block vision): `cyber-cage`, `high-tide`, `cascade`.
  - Borderline abilities are excluded until the human decides.
- Fallback if Phase 2 shows the estimate is too noisy: drop UDV (sacrifice order in docs/BUILD_PLAN.md).

## 5. Re-Peek Aggression Score
`RPA = operator_duels_followed_by_second_damage_or_kill_within_4s / operator_duels` (damage-or-kill form, since no shot events exist; the shot-based form `shots_followed_by_second_duel_within_4s / operator_shots_that_started_a_duel` is retired)
- **Duel:** an engagement with an enemy: damage dealt to, or taken from, an enemy.
- A "second duel" is a new engagement after the first shot, within 4.0 s, starting from the same player.
- **Phase 0 result (2026-12-09): no shot events exist in the GRID feed, so the damage-or-kill redefinition below APPLIES. Shot-based wording is retired.** Real fields: `player-damaged-player` (envelope `occurredAt`, `actor.stateDelta.game.damageDealtSources[].source.name`) and `player-killed-player`.
- **Implemented (Phase 2):** a duel starts at the player's first Operator damage event of the round; it is a re-peek if the player deals damage to, or takes damage from, an enemy at a strictly later millisecond and within 4.0 s (inclusive). One duel per player per round; n = number of such duels.
- Needs: shot (weapon fire) events with timestamps. If the data has only damage/kill events, redefine as: probability of a second damage-or-kill event within 4.0 s of the first one in the round. Document the change here.

## Rules for every metric
- Computed in SQL/NumPy from the normalised tables, never by the LLM.
- Unit test with a hand-computed example (tiny synthetic series) in `backend/tests/`.
- Returned by the API with `n`, `confidence` and the list of evidence `(series_id, game_number, round_number)`.

## Phase 0 findings (resolved)
- OPR and UDV were redefined above after the human approved the proposals on 2026-12-09. Anchor Concentration: no shot events, so kill and death positions are used, and the shooter position at Operator damage events may be added; the UI states which source was used.
