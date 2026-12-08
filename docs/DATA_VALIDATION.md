# Phase 0: GRID data validation checklist

Do this in PyCharm (Database tools, debugger, Python console) before writing metric code. The outcome goes into `docs/DATA_REPORT.md` and, if needed, into changes in `docs/METRICS.md`.

## Questions to answer from real files
| # | Question | Needed for | Answer | If no |
|---|---|---|---|---|
| 1 | What is the top-level shape of a `.jsonl.zst` line (event wrapper, type field, timestamps)? | everything | Envelope per line (`occurredAt`, `seriesId`, `events[]`, 1 event in 96.1% of lines); `events[].type`; actor/target with `state`+`stateDelta`. 89,299 lines, 92,804 events in 20 series. | |
| 2 | Are player positions recorded? How often (every event, every N ms)? | Anchor Concentration, spatial heatmap | YES but snapshots only, x/y, no z. Kill/damage events: both players' positions 100%; ability events 76.8%. Per-player gap median 1.8 s, p90 49 s. 5 Hz tracks only at ability casts (supplement). | use kill/death positions only |
| 3 | Are weapon fire (shot) events present, with position and time? | Re-Peek | NO shot events (no type or path matches fire/shot). Damage events exist: 30,272, with time, weapon source, both positions. | redefine using damage events |
| 4 | Is the weapon name/ID present on kill, damage and equip events? | Operator detection | YES. Kills: 1 weapon key in 7,519/7,822 (96.1%), 0 in 303. Damage source 100%. No equip events. `operator`: 240 kills, 264 damage events. Operator held at buy end readable from inventory (233/1,125 rounds). | cannot proceed, escalate |
| 5 | Are credits or purchase events present per player per round? | OPR eligibility | Credits YES (`money`, `loadoutValue`, `inventory` for 11,240/11,240 players at freeze end), purchase events NO. `money` is post-purchase, so the OPR eligibility wording must change. | use loadout tier fallback |
| 6 | Are flash/smoke events present with time and position (supplements files)? | UDV | Partly. Ability casts with caster position/view/velocity (supplement, 5 Hz; 1 Hz VCT Americas 2025). No landing/detonation position. Name-based flash and smoke candidate lists in DATA_REPORT. | drop UDV or use ability-use only |
| 7 | Is there a blind/flashed-status event? | UDV precision | NO blind/flashed event. | radius-based proxy |
| 8 | Time resolution of round start, buy phase end, kills | OPI 25 s window | ms precision. Live start = `round-ended-freezetime`. First kill median 22.4 s after live start; 625/1,120 (55.8%) within 25 s. | |
| 9 | Coordinate system and range per map; map names/IDs | Spatial transform | World cm, x/y only (main feed); `map.bounds` declared per game; 12 maps. Observed supplement positions inside bounds; a few off-map outliers in main feed (x about -50,000) to clip. | calibrate from kill-position extents |
| 10 | Which Game Changers series are included? | scope | 856 series: VCT Americas 2025 (Kickoff, Stage 1, Stage 2), Masters Toronto, and mostly Game Changers events (NA, LATAM, BR, EMEA, SEA, JPN, KR, Oceania, Pacific, Championship), 2025-01 to 2026-09. | |
| 11 | Dataset terms: may excerpts be committed? | repo | NO. Proprietary licence (starter repo LICENSE.md): hackathon use only, no redistribution, derived datasets that allow reconstruction are covered, only small demo excerpts for judges. Decision: synthetic fixtures only; real-data results as aggregates. | synthetic fixtures only |

## Procedure
1. Write `scripts/inspect_grid.py` (Phase 0 prompt) to print schema summaries, event-type counts and field presence rates over a sample of series.
2. Fill the table above with real counts, not impressions.
3. Pick a few series and check one round by hand against the event stream.
4. Update `docs/METRICS.md` and the Phase 1 to 3 prompts if any answer is "no".
5. Log the session in `docs/evidence/EVIDENCE_LOG.md` with a screenshot of the PyCharm Database tool or Python console showing the real structure.

Gate: do not start Phase 2 until rows 2, 3, 4 and 6 are answered with evidence.
