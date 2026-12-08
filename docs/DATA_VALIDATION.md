# Phase 0: GRID data validation checklist

Do this in PyCharm (Database tools, debugger, Python console) before writing metric code. The outcome goes into `docs/DATA_REPORT.md` and, if needed, into changes in `docs/METRICS.md`.

## Questions to answer from real files
| # | Question | Needed for | Answer | If no |
|---|---|---|---|---|
| 1 | What is the top-level shape of a `.jsonl.zst` line (event wrapper, type field, timestamps)? | everything | | |
| 2 | Are player positions recorded? How often (every event, every N ms)? | Anchor Concentration, spatial heatmap | | use kill/death positions only |
| 3 | Are weapon fire (shot) events present, with position and time? | Re-Peek | | redefine using damage events |
| 4 | Is the weapon name/ID present on kill, damage and equip events? | Operator detection | | cannot proceed, escalate |
| 5 | Are credits or purchase events present per player per round? | OPR eligibility | | use loadout tier fallback |
| 6 | Are flash/smoke events present with time and position (supplements files)? | UDV | | drop UDV or use ability-use only |
| 7 | Is there a blind/flashed-status event? | UDV precision | | radius-based proxy |
| 8 | Time resolution of round start, buy phase end, kills | OPI 25 s window | | |
| 9 | Coordinate system and range per map; map names/IDs | Spatial transform | | calibrate from kill-position extents |
| 10 | Which Game Changers series are included? | scope | | |
| 11 | Dataset terms: may excerpts be committed? | repo | | synthetic fixtures only |

## Procedure
1. Write `scripts/inspect_grid.py` (Phase 0 prompt) to print schema summaries, event-type counts and field presence rates over a sample of series.
2. Fill the table above with real counts, not impressions.
3. Pick a few series and check one round by hand against the event stream.
4. Update `docs/METRICS.md` and the Phase 1 to 3 prompts if any answer is "no".
5. Log the session in `docs/evidence/EVIDENCE_LOG.md` with a screenshot of the PyCharm Database tool or Python console showing the real structure.

Gate: do not start Phase 2 until rows 2, 3, 4 and 6 are answered with evidence.
