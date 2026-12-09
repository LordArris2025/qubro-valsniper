"""FastAPI app: selector data, profiles, written dossiers, round drill-down, printable briefing."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Annotated, Literal, Protocol

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from valsniper.api.models import (
    BriefOut,
    DossierOut,
    Footprint,
    MapOut,
    PlayerOut,
    Profile,
    RoundCard,
    StatusOut,
    TeamOut,
)
from valsniper.llm.provider import BriefService

Side = Literal["attacker", "defender", "both"]


class Source(Protocol):
    """What the app needs from a data source (live database or fixture file)."""

    mode: str

    def players(self, team: str | None = None) -> list[PlayerOut]: ...
    def teams(self) -> list[TeamOut]: ...
    def maps(self, player_id: str) -> list[MapOut]: ...
    def profile(self, player_id: str, map_name: str, side: str) -> Profile | None: ...
    def footprint(self, map_name: str) -> Footprint | None: ...


def create_app(source: Source, service: BriefService, static_dir: Path | None = None) -> FastAPI:
    """Wire the routes to a data source and a brief service."""
    app = FastAPI(title="Qubro ValSniper", version="0.1.0")

    def need_profile(player_id: str, map_name: str, side: str) -> Profile:
        prof = source.profile(player_id, map_name, side)
        if prof is None:
            raise HTTPException(
                404, f"no Operator data for player {player_id} on {map_name} ({side})"
            )
        return prof

    @app.get("/api/status")
    def status() -> StatusOut:
        live = service.live is not None
        offline = source.mode == "fixtures"
        return StatusOut(
            mode=source.mode,
            llm="live model" if live else "offline (cache and template)",
            players=len(source.players()),
            note=(
                "Offline demo: committed aggregate fixtures, no GRID data, no network."
                if offline
                else "Live: reading the local database built from GRID data."
            ),
        )

    @app.get("/api/teams")
    def teams() -> list[TeamOut]:
        return source.teams()

    @app.get("/api/players")
    def players(team: str | None = None) -> list[PlayerOut]:
        return source.players(team)

    @app.get("/api/maps")
    def maps(player: Annotated[str, Query(min_length=1)]) -> list[MapOut]:
        return source.maps(player)

    @app.get("/api/footprint")
    def footprint(map: Annotated[str, Query(min_length=1)]) -> Footprint:
        fp = source.footprint(map)
        if fp is None:
            raise HTTPException(404, f"no outline for map {map}")
        return fp

    @app.get("/api/profile")
    def profile(player_id: str, map: str, side: Side = "both") -> Profile:
        return need_profile(player_id, map, side)

    @app.get("/api/rounds")
    def rounds(player_id: str, map: str, side: Side = "both") -> list[RoundCard]:
        return need_profile(player_id, map, side).rounds

    @app.get("/api/dossier")
    async def dossier(
        player_id: str, map: str, side: Side = "both", refresh: bool = False
    ) -> DossierOut:
        prof = need_profile(player_id, map, side)
        res = await service.get_brief(prof.payload, refresh=refresh)
        return DossierOut(
            profile=prof,
            brief=BriefOut(
                brief=res.brief,
                source=res.source,
                model=res.model,
                origin=res.origin,
                warnings=res.warnings,
            ),
        )

    @app.get("/api/briefing", response_class=HTMLResponse)
    async def briefing(player_id: str, map: str, side: Side = "both") -> str:
        prof = need_profile(player_id, map, side)
        res = await service.get_brief(prof.payload)
        return render_briefing(
            prof, BriefOut(brief=res.brief, source=res.source, model=res.model, origin=res.origin)
        )

    if static_dir is not None and static_dir.is_dir():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="ui")
    return app


def _pct(v: float | None) -> str:
    return "n/a" if v is None else f"{round(v * 100)}%"


def render_briefing(prof: Profile, out: BriefOut) -> str:
    """One printable page: headline, metrics with n and confidence, plan, caveats, evidence."""
    e = html.escape
    p, b = prof.payload, out.brief
    label = f"Player {prof.player.player_id}" + (
        f" ({e(prof.player.name)})" if prof.player.name else ""
    )
    rows = "".join(
        f"<tr><td>{m.name}</td><td>{_pct(m.value) if m.name != 'OPI' else ('n/a' if m.value is None else f'{m.value:+.2f}')}"
        f"</td><td>{m.n}</td><td>{m.confidence}</td></tr>"
        for m in p.metrics
    )
    plan = "".join(f"<li>{e(t)}</li>" for t in b.counter_utility_plan)
    cav = "".join(f"<li>{e(t)}</li>" for t in b.caveats)
    cited = ", ".join(f"{r.series_id}/{r.game_number}/{r.round_number}" for r in b.cited_rounds)
    made = out.origin or out.source
    source = {"template": "Template (deterministic, no AI)", "live": "AI-written"}.get(made, made)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Operator brief: {label} on {e(p.map_name)}</title><style>
body{{font:14px/1.5 system-ui,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;color:#111}}
h1{{font-size:22px;margin:0}} h2{{font-size:15px;margin:22px 0 6px;text-transform:uppercase;letter-spacing:.05em;color:#555}}
table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid #ddd;padding:5px 8px;text-align:left}}
.badge{{display:inline-block;padding:1px 8px;border-radius:9px;background:#eee;font-size:12px}}
button{{margin-top:18px;padding:6px 14px}} @media print{{button{{display:none}}}}
</style></head><body>
<h1>{label} &middot; {e(p.map_name)} &middot; {e(p.side)}</h1>
<p>{e(b.tendency_headline)}</p>
<p><span class="badge">Source: {source}</span> <span class="badge">Confidence: {e(b.confidence_level)}</span>
<span class="badge">{p.operator_rounds} Operator rounds</span></p>
<h2>Metrics</h2><table><tr><th>Metric</th><th>Value</th><th>n</th><th>Confidence</th></tr>{rows}</table>
<h2>Counter-play</h2><ul>{plan}</ul>
<h2>Caveats</h2><ul>{cav}</ul>
<h2>Cited rounds (series/game/round)</h2><p>{e(cited) or "none"}</p>
<p style="color:#777;font-size:12px">Numbers are computed from GRID data by code; the text is a
written explanation checked against them. Eligibility and the utility link are estimates.</p>
<button onclick="window.print()">Print or save as PDF</button></body></html>"""
