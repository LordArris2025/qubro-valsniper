<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo-lockup.png"><img src="docs/brand/logo-lockup-light.png" alt="Qubro ValSniper" width="520"></picture></p>

# Qubro ValSniper: one page for judges

| | |
|---|---|
| Competition | Cloud9 x JetBrains: Sky's the Limit Hackathon 2026 |
| Category | Category 1 (VAL/GC): Operator Tendency & Sniper Profiler blueprint |
| Bonus | Best AI-Powered Workflow Story: [AI_SHOWCASE.md](AI_SHOWCASE.md) |
| Demo video | https://youtu.be/yizaOT_wA8A |
| Source | This repository (public, AGPL-3.0) |

**Who it is for:** a Cloud9 VALORANT or Game Changers coach preparing against an opposing Operator player.
**Problem:** hours of VOD review to learn where the sniper anchors, when they buy the Operator and what disrupts them.
**What a coach gets:** a per-player, per-map dossier with five defined metrics, a minimap of anchor positions, evidence rounds to open, and a counter-play brief that can only cite those rounds (written by Muse Spark 1.3 for 10 of the 18 demo profiles, template text for the other 8; the badge says which).

## 30-second way to try it
```
git clone https://github.com/LordArris2025/qubro-valsniper.git
cd qubro-valsniper
./demo.sh
```
It sets itself up the first time (Python 3.12+ and Node 20+ needed), starts the app and opens your browser. Pick a player on the left, a map and a side; the five metric cards, the minimap and the counter-play brief appear. No API key, no GRID data and no network are needed. The badge in the top bar says OFFLINE DEMO. Measured on a fresh clone: setup plus first start about a minute, then the judge path (open, pick a player, read the brief) in a few seconds. If port 8000 is busy the script uses the next free one. Details and other commands: README.

## Where to find things
| Criterion | Look at |
|---|---|
| Technological Implementation (JetBrains use, non-trivial build) | [AI_SHOWCASE.md](AI_SHOWCASE.md), [docs/evidence/](docs/evidence/README.md), `.idea/`, `.junie/guidelines.md`, commit tags |
| Design | the workbench UI, [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Potential Impact | [docs/METHODOLOGY.md](docs/METHODOLOGY.md), [docs/METRICS.md](docs/METRICS.md) |
| Quality of the Idea | Operator-only depth, grounded AI with rejected-citation validator |
| Presentation | demo video, README |

Status words used across the docs: VERIFIED, PLANNED. Nothing is claimed as working until marked VERIFIED.
