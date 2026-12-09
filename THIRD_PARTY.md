# Third-party components

Versions and licences were read from the installed packages on 2026-12-09 (`importlib.metadata` for Python, each `package.json` for Node). Direct dependencies only; their own dependencies carry their own licences.

## Backend (Python, runtime)
| Component | Version | Licence | Use |
|---|---|---|---|
| zstandard | 0.26.0 | BSD-3-Clause | read `.jsonl.zst` files |
| orjson | 3.13.0 | MPL-2.0 AND (Apache-2.0 OR MIT) | fast JSON |
| Pydantic | 2.14.4 | MIT | models and validation |
| DuckDB | 2.0.1 | MIT | local analytical database |
| FastAPI | 0.166.0 | MIT | API |
| Uvicorn | 0.56.0 | BSD-3-Clause | server |
| httpx | 0.29.0 | BSD-3-Clause | live model client and tests |

## Backend (development and analysis only)
| Component | Version | Licence | Use |
|---|---|---|---|
| pytest | 9.2.0 | MIT | tests |
| Ruff | 0.17.6 | MIT | lint and format |
| NumPy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | only `scripts/spatial_experiments.py` (optional `analysis` extra) |

## Frontend (Node)
| Component | Version | Licence | Use |
|---|---|---|---|
| React, React DOM | 19.3.1 | MIT | interface |
| Vite | 8.4.2 | MIT | build and dev server |
| @vitejs/plugin-react | 6.3.1 | MIT | build |
| TypeScript | 7.0.2 | Apache-2.0 | types |
| Vitest | 5.1.2 | MIT | unit tests |
| @playwright/test | 1.65.2 | Apache-2.0 | browser tests |
| @types/node, @types/react, @types/react-dom | 26.6.11, 19.3.3, 19.3.0 | MIT | types |

No UI component library, icon set or font file is bundled; the interface uses system fonts and an original SVG mark. The map outlines are drawn from data (density of fights), not from any game artwork.

## Data and services
- Official GRID VALORANT esports data from the hackathon repository `cloud9esports/stl-hackathon-2026-grid-starter`: proprietary, licensed only for building the hackathon project during the hackathon, no redistribution. It is not in this repository. The committed demo file `fixtures/llm_cache/demo.sqlite` holds only aggregates, round references and coarse cells for three players (player names removed); see [data/README.md](data/README.md).
- Muse Spark 1.3 (Meta) through its developer API, used under its provider terms; no key is stored in the repository.
- Claude (Anthropic) and JetBrains AI were used as coding agents inside JetBrains tools; see [AI_SHOWCASE.md](AI_SHOWCASE.md).

Not used: Riot Games artwork, logos, map images or audio.
