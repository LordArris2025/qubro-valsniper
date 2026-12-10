# Devpost images and captions

All five app images are real captures of the running offline demo (`./demo.sh`, no key, no network), 1500 x 1000 (3:2), each under 700 KB. They were produced by `frontend/tests/media/capture.spec.ts`; regenerate with
`cd frontend && npm run build && npx playwright test -c playwright.media.config.ts`.
Check the Devpost form's own size hint before uploading (it normally wants roughly 3:2 and a few MB at most). The images show real team names and player ids from the data (no player nicknames, no game art, no logos).

## Gallery order and captions (copy as is)
| # | File | Caption (and alt text) |
|---|---|---|
| 1 | `media/01-overview.png` | One Operator player on one map: the outline is drawn from where fights happen, the glow is this player's Operator kills and deaths, and the numbered rings are the three busiest cells. Five metrics with sample size and confidence, plus a counter-play brief. Offline demo built from aggregates of the official GRID data. |
| 2 | `media/02-round-evidence.png` | Evidence on demand: selecting a round highlights its positions on the map and shows series, game and round, the side, the first Operator contact time and the result. Every claim in the brief traces back to rounds like this one. |
| 3 | `media/03-metrics-and-brief.png` | Five measured metrics, each with its sample size and a High / Medium / Low confidence label. Two are marked "estimate" because the data has no purchase or blind events, and anchor spots are shown against the map norm. The brief names its source (here: Template, no AI, because this profile, player 15059 on Lotus defending, is one of the 8 template briefs) and may cite only rounds it was given. |
| 4 | `media/04-minimap.png` | The minimap is original: no game art. The outline comes from the density of fights across 857 series; teal dots are Operator kills, diamonds are deaths while holding an Operator. |
| 5 | `media/05-printable-briefing.png` | A one-page briefing a coach can print or save as a PDF, with every number, its sample size and the cited rounds. |

## Extra images that show the JetBrains tools (real PyCharm screenshots, already in the repo)
| File (in `docs/evidence/screenshots/`) | Caption |
|---|---|
| `pycharm-agent-sessions-panel-2026-12-09.png` | The coding agent running inside PyCharm's Agents panel (Claude through JetBrains AI), the session that built the project. |
| `junie-session-t1-result-2026-12-09.png` | Junie writing the UI unit tests in its own git worktree: 22 new tests, a human-committed result, re-checked by the other agent. |
| `ui-before-user-browser-1214x640-2026-12-09.png` and `ui-after-1214x642-2026-12-09.png` | A real browser test found the brief panel squeezed to a line and a half; the fix and the before/after pair are in the evidence log. |

## Honest notes
- Image 01 (player 15059, Lotus, both sides) shows an AI-written brief, badge "AI-written · cached": Muse Spark 1.3, generated once and stored. Images 02, 03 and 05 show the defender side of the same player, whose brief is template text. Of the 18 demo briefs, 10 are AI-written and 8 are template. If the fixture is regenerated, check which badge each image shows and update this note.
- Do not describe all five app images as showing AI-written text: only image 01 does; 02, 03 and 05 say "Template · no AI".
