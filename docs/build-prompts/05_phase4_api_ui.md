# Phase 4: API and coaching workbench

```
Context: docs/BLUEPRINT.md, docs/ARCHITECTURE.md, docs/METRICS.md.

Backend: backend/src/valsniper/api/ with FastAPI:
- GET /api/teams, /api/players?team=, /api/maps?player=
- GET /api/profile?player_id=&map=&side=  -> metrics + n + confidence + evidence rounds
- GET /api/dossier?player_id=&map=         -> profile + LLM synthesis (provider chain)
- GET /api/rounds?player_id=&map=&side=    -> list of Operator rounds for the drill-down
- GET /api/briefing?player_id=&map=        -> printable one-page JSON/HTML
Add tests with FastAPI TestClient and .http files in backend/http/ for PyCharm's HTTP Client.

Frontend: frontend/ (React + Vite + TypeScript, Canvas 2D). Screens: selector bar (team, player, map, side), minimap with heatmap and anchor clusters and sightline vectors on an original minimal vector outline, five metric cards each with n and a confidence badge, a round timeline scrubber that highlights evidence on the map, a briefing card with Export (print to PDF). Design for clarity: strong hierarchy, no clutter, 1366x768 minimum, readable contrast, empty and loading states, a visible "offline demo mode" badge when running from fixtures.

Acceptance: `make demo` (or documented equivalent) starts API + frontend on committed fixtures with no network and no key; a judge can pick a player and reach the briefing card in under a minute; pytest and a Playwright smoke test pass. Commit with a tool tag.
```

PyCharm part for evidence: run the FastAPI app from a PyCharm run configuration (commit the `.idea/runConfigurations/` file), use the HTTP Client against it, screenshot.
