#!/usr/bin/env python3
"""Build docs/system/Qubro_ValSniper_System_Documentation.pdf from docs/system/content.html.

Usage: python scripts/build_system_doc.py [--no-pdf]
- diagrams are drawn here as SVG and substituted for <!--FIG:name--> markers in the content;
- the table of contents comes from the h2/h3 headings; page numbers are filled in by a second pass
  when pypdfium2 is available (optional, outside the project dependencies);
- the PDF is rendered by Chromium through Playwright (frontend/node_modules).
Only the standard library is needed to produce the HTML.
"""

from __future__ import annotations

import argparse
import html
import re
import base64
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "system" / "content.html"
OUT_HTML = ROOT / "docs" / "system" / "SYSTEM_DOCUMENTATION.html"
OUT_PDF = ROOT / "docs" / "system" / "Qubro_ValSniper_System_Documentation.pdf"

# ------------------------------------------------------------------ tiny SVG toolkit
PALETTE = {
    "ext": ("#eef1f5", "#8a97a8"),
    "data": ("#e6eefb", "#4a76b8"),
    "proc": ("#dff5f1", "#1f9d8c"),
    "ai": ("#efe8fb", "#7b5fc4"),
    "ui": ("#fdf0d8", "#c98a14"),
    "warn": ("#fde7ea", "#c9455a"),
    "plain": ("#ffffff", "#7a8696"),
}


class Svg:
    """Collects shapes; every box can carry a title line and smaller detail lines."""

    def __init__(self, w: int, h: int) -> None:
        self.w, self.h, self.parts = w, h, []

    def box(self, x, y, w, h, title, lines=(), kind="plain", size=12, dashed=False) -> None:
        fill, stroke = PALETTE[kind]
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="1.4"{dash}/>'
        )
        ty = y + 17
        self.parts.append(
            f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" font-size="{size}" font-weight="700" '
            f'fill="#1b2433">{html.escape(title)}</text>'
        )
        for i, ln in enumerate(lines):
            self.parts.append(
                f'<text x="{x + w / 2}" y="{ty + 15 * (i + 1)}" text-anchor="middle" font-size="{size - 1}" '
                f'fill="#44505f">{html.escape(ln)}</text>'
            )

    def text(self, x, y, s, size=11, anchor="start", color="#44505f", weight="400", halo=False) -> None:
        extra = ' stroke="#ffffff" stroke-width="4" paint-order="stroke" stroke-linejoin="round"' if halo else ""
        self.parts.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}"{extra}>{html.escape(s)}</text>'
        )

    def arrow(self, x1, y1, x2, y2, label="", dashed=False, color="#4b5a6e", lx=None, ly=None) -> None:
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"{dash} '
            f'marker-end="url(#ah)"/>'
        )
        if label:
            self.text(lx if lx is not None else (x1 + x2) / 2 + 4, ly if ly is not None else (y1 + y2) / 2 - 4,
                      label, 10.5, "start", "#2c3848", "600", halo=True)

    def line(self, x1, y1, x2, y2, color="#9aa6b6", dashed=True) -> None:
        dash = ' stroke-dasharray="4 4"' if dashed else ""
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1"{dash}/>')

    def diamond(self, cx, cy, w, h, label, kind="warn") -> None:
        fill, stroke = PALETTE[kind]
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        self.parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        words = label.split("\n")
        for i, wd in enumerate(words):
            self.text(cx, cy + 4 + (i - (len(words) - 1) / 2) * 13, wd, 10.5, "middle", "#1b2433", "600")

    def render(self) -> str:
        defs = (
            '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#4b5a6e"/></marker></defs>'
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="100%" '
            f'font-family="Helvetica, Arial, sans-serif" role="img">{defs}{"".join(self.parts)}</svg>'
        )


# ------------------------------------------------------------------ the figures
def fig_architecture() -> str:
    s = Svg(820, 560)
    s.box(10, 10, 800, 50, "GRID data (licensed, local only, never committed)", [
        "val/events_<id>_grid.jsonl.zst   |   val-ability-supplements/<id>.jsonl.zst   |   meta/*.csv"], "ext")
    s.arrow(410, 60, 410, 86)
    s.box(10, 88, 800, 92, "Ingestion  (backend/src/valsniper/ingest)", [], "proc")
    s.box(24, 118, 232, 52, "parser.py + schema.py", ["stream .zst, validate envelopes", "count bad lines"], "plain", 11)
    s.box(294, 118, 232, 52, "extract.py", ["event stream -> rows", "game / round / session state"], "plain", 11)
    s.box(564, 118, 232, 52, "loader.py + cli.py", ["DuckDB tables, validity,", "operator_rounds"], "plain", 11)
    s.arrow(256, 144, 294, 144)
    s.arrow(526, 144, 564, 144)
    s.arrow(410, 180, 410, 206)
    s.box(10, 208, 800, 52, "DuckDB database  data/valsniper.duckdb  (local, git-ignored)", [
        "series  games  players  rounds  round_players  kills  damage  ability_events  casts  operator_rounds  ingest_log"], "data")
    s.arrow(410, 260, 410, 284)
    s.box(10, 286, 252, 74, "spatial/", ["transform.py: world -> unit square", "clustering.py: 12x12 / 32x32 bins"], "proc", 12)
    s.box(284, 286, 252, 74, "metrics/", ["opr  opi  anchor  udv  repeek", "value + n + confidence + evidence"], "proc", 12)
    s.box(558, 286, 252, 74, "llm/dossier.py", ["five metrics + hotspots + timing", "-> DossierInput (+ dataset hash)"], "ai", 12)
    s.arrow(262, 323, 284, 323)
    s.arrow(536, 323, 558, 323)
    s.arrow(684, 360, 684, 386)
    s.box(10, 388, 800, 62, "AI layer  (llm/)", [], "ai")
    s.box(24, 414, 150, 28, "BriefService", [], "plain", 11)
    s.box(190, 414, 128, 28, "cache.py (SQLite)", [], "plain", 11)
    s.box(334, 414, 140, 28, "muse_spark.py (live)", [], "plain", 11)
    s.box(490, 414, 140, 28, "template.py", [], "plain", 11)
    s.box(646, 414, 150, 28, "validate.py", [], "plain", 11)
    s.arrow(684, 450, 684, 474)
    s.box(10, 476, 392, 70, "API  (api/, FastAPI)", ["sources.py: LiveSource | FixtureSource", "/api/status teams players maps profile", "rounds footprint dossier briefing"], "ui", 12)
    s.box(428, 476, 382, 70, "Browser UI  (frontend/, React + Canvas)", ["selector, minimap, five metric cards,", "round timeline, brief card, export"], "ui", 12)
    s.arrow(402, 511, 428, 511)
    s.text(694, 468, "grounded brief", 10.5, "start", "#2c3848", "600")
    return s.render()


def fig_modes() -> str:
    s = Svg(820, 330)
    s.text(205, 22, "LIVE MODE (local database present)", 12, "middle", "#1b2433", "700")
    s.text(615, 22, "OFFLINE DEMO MODE (committed fixtures)", 12, "middle", "#1b2433", "700")
    s.line(410, 8, 410, 322, "#c3ccd8", False)
    s.box(20, 34, 360, 44, "data/valsniper.duckdb", ["built by python -m valsniper.ingest"], "data")
    s.arrow(200, 78, 200, 100)
    s.box(20, 102, 360, 44, "LiveSource", ["metrics computed per request from SQL"], "proc")
    s.arrow(200, 146, 200, 168)
    s.box(20, 170, 360, 44, "BriefService", ["cache -> live model (if key) -> template"], "ai")
    s.arrow(200, 214, 200, 236)
    s.box(20, 238, 360, 44, "API + UI", ["badge: LIVE DATA"], "ui")
    s.box(440, 34, 360, 44, "fixtures/llm_cache/demo.sqlite", ["profiles, outlines, briefs (aggregates only)"], "data")
    s.arrow(620, 78, 620, 100)
    s.box(440, 102, 360, 44, "FixtureSource (read-only)", ["no database, no GRID data needed"], "proc")
    s.arrow(620, 146, 620, 168)
    s.box(440, 170, 360, 44, "BriefService", ["read-only cache; key ignored by demo.sh"], "ai")
    s.arrow(620, 214, 620, 236)
    s.box(440, 238, 360, 44, "API + UI", ["badge: OFFLINE DEMO"], "ui")
    s.text(410, 308, "scripts/build_fixture_cache.py turns a live database into the committed fixture file", 10.5, "middle", "#44505f")
    return s.render()


def fig_sequence() -> str:
    cols = [("Browser UI", 60), ("FastAPI", 190), ("Source", 320), ("Metrics /\nDuckDB", 450), ("BriefService", 590), ("Cache / Muse /\nTemplate", 725)]
    s = Svg(820, 470)
    for name, x in cols:
        parts = name.split("\n")
        s.box(x - 52, 8, 104, 36 if len(parts) > 1 else 28, parts[0], [parts[1]] if len(parts) > 1 else [], "plain", 11)
        s.line(x, 46 if len(parts) > 1 else 36, x, 460)
    steps = [
        (0, 1, "1 GET /api/dossier?player_id&map&side"),
        (1, 2, "2 profile(player, map, side)"),
        (2, 3, "3 five metrics, heat, round cards (SQL)"),
        (3, 2, "4 Profile (metrics + payload)"),
        (2, 1, "5 Profile"),
        (1, 4, "6 get_brief(payload)"),
        (4, 5, "7 cache.get(payload hash) + validate"),
        (5, 4, "8 hit -> brief (source = cache)"),
        (4, 5, "9 miss: live generate, validate, store"),
        (4, 5, "10 still no brief: template, validate"),
        (4, 1, "11 BriefResult (source, origin, warnings)"),
        (1, 0, "12 DossierOut JSON"),
    ]
    y = 74
    xs = dict(enumerate(x for _, x in cols))
    for a, b, label in steps:
        x1, x2 = xs[a], xs[b]
        s.arrow(x1, y, x2, y, "", dashed=(b < a))
        s.text(min(x1, x2) + 6, y - 5, label, 10.5, halo=True)
        y += 31
    return s.render()


def fig_ingest() -> str:
    s = Svg(820, 300)
    s.box(10, 10, 150, 56, "series file", ["events_<id>_grid", ".jsonl.zst"], "ext", 11)
    s.box(185, 10, 150, 56, "ZstdDecompressor", ["stream_reader, line by", "line (no full load)"], "plain", 11)
    s.box(360, 10, 150, 56, "orjson + Pydantic", ["Envelope.model_validate", "bad lines counted"], "plain", 11)
    s.box(535, 10, 275, 56, "extract.py state machine", ["session, game, round, freeze / live start", "kills, damage, ability, snapshots"], "proc", 11)
    for x in (160, 335, 510):
        s.arrow(x, 38, x + 25, 38)
    s.arrow(672, 66, 672, 100)
    s.box(535, 102, 275, 56, "SeriesRows (plain dicts)", ["games players rounds round_players", "kills damage ability_events casts"], "data", 11)
    s.box(10, 102, 330, 56, "supplement file (optional)", ["{id}.jsonl.zst casts -> assigned to a round", "by time (bisect on round spans)"], "ext", 11)
    s.arrow(340, 130, 535, 130, "")
    s.arrow(672, 158, 672, 192)
    s.box(535, 194, 275, 56, "loader.load_series", ["one transaction: DELETE the series,", "INSERT rows, write ingest_log"], "proc", 11)
    s.arrow(535, 222, 390, 222)
    s.box(10, 194, 380, 56, "DuckDB tables", ["safe to re-run: same series is replaced", "--resume skips loaded series"], "data", 11)
    s.arrow(200, 250, 200, 270)
    s.box(10, 272, 800, 24, "After all series: apply_meta_validity(meta/games.csv)  then  build_operator_rounds()", [], "ai", 11)
    return s.render()


def fig_data_model() -> str:
    s = Svg(820, 500)
    s.box(10, 10, 170, 70, "series", ["PK series_id, tournament,", "format, sessions,", "source_file"], "data", 12)
    s.box(215, 10, 190, 70, "games", ["series_id, game_id, session", "game_number, map, bounds", "valid (from meta)"], "data", 12)
    s.box(440, 10, 190, 70, "players", ["series_id, game_id, session", "player_id, name, team_id,", "team_name, character"], "data", 12)
    s.box(655, 10, 155, 70, "ingest_log", ["series_id, lines, events,", "bad_lines, retractions,", "skipped"], "plain", 12)
    s.arrow(180, 45, 215, 45)
    s.arrow(405, 45, 440, 45)
    s.box(215, 130, 190, 86, "rounds", ["series, game, session,", "round_number, freeze_start_ms,", "live_start_ms, end_ms,", "winner_team_id, plant_ms"], "data", 12)
    s.box(440, 130, 370, 86, "round_players  (10 rows per round)", ["series, game, session, round_number, player_id,", "team_id, side, money, loadout_value, net_worth,", "held_at_buy_end, held_at_round_end,", "inventory_known_at_buy_end"], "data", 12)
    s.arrow(310, 80, 310, 130)
    s.arrow(405, 173, 440, 173)
    s.box(10, 270, 230, 86, "kills", ["round key, t_ms, t_live_s,", "killer_id, victim_id, weapon,", "killer/victim side, x, y,", "first_in_round"], "data", 12)
    s.box(260, 270, 230, 86, "damage", ["round key, t_ms, t_live_s,", "attacker_id, victim_id, weapon,", "amount, attacker side,", "attacker and victim x, y"], "data", 12)
    s.box(510, 270, 210, 86, "ability_events", ["round key, grid_event_id,", "t_ms, player_id, ability,", "x, y (2D, may lag)"], "data", 12)
    s.line(310, 216, 310, 250, "#4b5a6e", False)
    s.line(125, 250, 615, 250, "#4b5a6e", False)
    for x in (125, 375, 615):
        s.arrow(x, 250, x, 270)
    s.text(326, 243, "keyed by series, game, session, round", 10.5, "start", "#2c3848", "600", halo=True)
    s.box(10, 390, 400, 80, "casts  (ability supplement)", ["series, game, session, round_number, grid_event_id,", "in_grid, t_ms, player_id, ability, slot, quality,", "x y z and view_x view_y view_z at the cast"], "data", 12)
    s.box(430, 390, 380, 80, "operator_rounds  (derived)", ["one row per player and round with an Operator:", "held_at_buy_end, held_at_round_end,", "op_damage_events, op_kills,", "origin: carried_over, acquired_*"], "ai", 12)
    s.arrow(770, 216, 770, 390, "", color="#7b5fc4", dashed=True)
    s.text(430, 382, "operator_rounds is derived from round_players, kills and damage", 10.5, "start", "#5b3fa4", "600")
    s.text(10, 490, "Round key = (series_id, game_id, session, round_number).  Evidence id = (series_id, game_number, round_number).", 10.5)
    return s.render()


def fig_ai_flow() -> str:
    s = Svg(820, 430)
    # row 1: cache
    s.text(10, 20, "1  Cache", 12, "start", "#5b3fa4", "700")
    s.box(10, 30, 230, 56, "cache.get(payload)", ["key: player, map, side,", "dataset hash, prompt v5"], "ai", 12)
    s.arrow(240, 58, 290, 58)
    s.diamond(360, 58, 130, 70, "hit and\nvalidates?")
    s.arrow(425, 58, 560, 58, "yes")
    s.box(562, 30, 248, 56, "return", ["source = cache, origin = live | template"], "ui", 12)
    s.line(360, 93, 360, 118, "#4b5a6e", False)
    s.line(360, 118, 135, 118, "#4b5a6e", False)
    s.arrow(135, 118, 135, 150)
    s.text(372, 112, "no, or rejected (warning)", 10.5, "start", "#2c3848", "600", halo=True)
    # row 2: live
    s.text(160, 140, "2  Live model (only when MUSE_API_KEY is set)", 12, "start", "#5b3fa4", "700")
    s.box(10, 150, 250, 56, "MuseSparkProvider", ["POST /chat/completions", "json_schema, retries"], "ai", 12)
    s.arrow(260, 178, 300, 178)
    s.box(302, 150, 190, 56, "validate_brief", ["up to 2 attempts"], "plain", 12)
    s.arrow(492, 178, 530, 178)
    s.diamond(590, 178, 110, 62, "valid?")
    s.arrow(645, 178, 668, 178, "")
    s.box(668, 150, 142, 56, "store in cache", ["return, source = live"], "ui", 12)
    s.line(590, 209, 590, 262, "#4b5a6e", False)
    s.line(590, 262, 150, 262, "#4b5a6e", False)
    s.arrow(150, 262, 150, 290)
    s.text(602, 252, "no, error or no key", 10.5, "start", "#2c3848", "600", halo=True)
    # row 3: template
    s.text(160, 282, "3  Template (always available, no network)", 12, "start", "#17695d", "700")
    s.box(10, 290, 280, 56, "template_brief(payload)", ["deterministic rules;", "numbers copied from the payload"], "proc", 12)
    s.arrow(290, 318, 330, 318)
    s.box(332, 290, 190, 56, "validate_brief", ["must pass, else a bug"], "plain", 12)
    s.arrow(522, 318, 560, 318)
    s.box(562, 290, 248, 56, "return", ["source = template (not stored)"], "ui", 12)
    s.text(10, 380, "Warnings from a rejected cache entry or a rejected or failed live attempt travel with the result", 11)
    s.text(10, 396, "and are shown in the interface. The provider chain never raises for provider problems.", 11)
    return s.render()


def fig_frontend() -> str:
    s = Svg(820, 320)
    s.box(280, 10, 260, 54, "App.tsx", ["state: team, player, map, side, selected round", "useAsync(load, key): stale answers dropped"], "ui", 12)
    s.box(10, 110, 120, 54, "TopBar", ["mode badge", "AI link badge"], "plain", 11)
    s.box(150, 110, 130, 54, "Selector", ["team, players,", "maps, side"], "plain", 11)
    s.box(300, 110, 150, 54, "Minimap", ["Canvas 2D via", "lib/draw.ts"], "plain", 11)
    s.box(470, 110, 130, 54, "RoundTimeline", ["rounds, arrows,", "detail row"], "plain", 11)
    s.box(620, 110, 190, 54, "MetricCards + BriefCard", ["5 cards (n, confidence),", "brief, evidence chips, export"], "plain", 11)
    for x in (70, 215, 375, 535, 715):
        s.arrow(410 if x > 410 else 410, 64, x, 110)
    s.box(10, 220, 800, 36, "api.ts: status, teams, players, maps, footprint, dossier, briefingUrl (typed, fetch /api/*)", [], "data", 11.5)
    s.arrow(410, 164, 410, 220)
    s.box(10, 272, 800, 36, "FastAPI  (same origin; Vite proxies /api in development)", [], "proc", 11.5)
    s.arrow(410, 256, 410, 272)
    return s.render()


FIGURES = {
    "arch": ("Figure 1. Component architecture (live path)", fig_architecture),
    "modes": ("Figure 2. Two runtime modes", fig_modes),
    "sequence": ("Figure 3. Request flow for one dossier", fig_sequence),
    "ingest": ("Figure 4. Ingestion pipeline", fig_ingest),
    "model": ("Figure 5. Data model", fig_data_model),
    "ai": ("Figure 6. Provider chain and grounding check", fig_ai_flow),
    "frontend": ("Figure 7. Frontend composition", fig_frontend),
}

# ------------------------------------------------------------------ page template
CSS = """
@page { size: A4; margin: 20mm 17mm 20mm 17mm; }
* { box-sizing: border-box; }
body { font: 10pt/1.5 -apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif; color: #1b2433; margin: 0; }
h1 { font-size: 22pt; margin: 0 0 6pt; }
h2 { font-size: 15pt; margin: 22pt 0 6pt; padding-bottom: 3pt; border-bottom: 2px solid #1f9d8c; page-break-after: avoid; }
h3 { font-size: 11.5pt; margin: 14pt 0 4pt; color: #17695d; page-break-after: avoid; }
h4 { font-size: 10pt; margin: 10pt 0 2pt; page-break-after: avoid; }
p { margin: 4pt 0 6pt; orphans: 3; widows: 3; }
ul, ol { margin: 3pt 0 7pt; padding-left: 16pt; } li { margin: 1.5pt 0; }
code, pre { font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 8.4pt; }
code { background: #eef1f5; padding: 0 2.5pt; border-radius: 2pt; }
pre { background: #f4f6f9; border: 1px solid #dde3ea; border-radius: 4pt; padding: 6pt 8pt; white-space: pre-wrap; page-break-inside: avoid; margin: 5pt 0 8pt; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0 9pt; font-size: 8.8pt; page-break-inside: auto; }
th, td { border: 1px solid #d3dae3; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #eaf3f1; font-weight: 700; } tr { page-break-inside: avoid; }
.fig { margin: 8pt 0 10pt; page-break-inside: avoid; text-align: center; }
.fig .cap { font-size: 8.8pt; color: #44505f; margin-top: 2pt; font-style: italic; }
.note { background: #fff8e6; border-left: 3px solid #e0a526; padding: 5pt 8pt; margin: 6pt 0; font-size: 9.3pt; page-break-inside: avoid; }
.ok { background: #ebf7f0; border-left: 3px solid #2f9e66; padding: 5pt 8pt; margin: 6pt 0; font-size: 9.3pt; page-break-inside: avoid; }
.cover { height: 235mm; display: flex; flex-direction: column; justify-content: center; }
.cover .logo { width: 118mm; margin: 0 0 26pt -2mm; display: block; }
.cover .kicker { color: #1f9d8c; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; font-size: 9.5pt; }
.cover h1 { font-size: 32pt; line-height: 1.1; margin: 8pt 0 10pt; }
.cover .sub { font-size: 13pt; color: #44505f; max-width: 140mm; }
.cover .meta { margin-top: 34pt; font-size: 9.5pt; color: #44505f; } .cover .meta td { border: 0; padding: 2pt 14pt 2pt 0; }
.toc { page-break-after: always; } .toc h2 { margin-top: 0; }
.toc li { list-style: none; margin: 1.5pt 0; } .toc ul { padding-left: 0; } .toc ul ul { padding-left: 14pt; font-size: 9.2pt; }
.toc a { color: inherit; text-decoration: none; } .toc .pg { float: right; color: #44505f; }
.pb { page-break-before: always; }
"""

HEAD_FOOT_TEMPLATES = {
    "header": '<div style="font:8pt Helvetica,Arial,sans-serif;color:#7a8696;width:100%;padding:0 17mm;display:flex;justify-content:space-between"><span style="display:flex;align-items:center;gap:6px"><img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxMjggMTI4IiByb2xlPSJpbWciIGFyaWEtbGFiZWw9IlF1YnJvIFZhbFNuaXBlciBsb2dvIj4KICA8Y2lyY2xlIGN4PSI2MCIgY3k9IjYwIiByPSI0MiIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjMTdhODk4IiBzdHJva2Utd2lkdGg9IjEyIi8+CiAgPHBhdGggZD0iTTYwIDE0djMwTTYwIDc2djMwTTE0IDYwaDMwTTc2IDYwaDMwIiBzdHJva2U9IiMwZjFhMmIiIHN0cm9rZS13aWR0aD0iNyIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIi8+CiAgPHBhdGggZD0iTTc4IDc4TDExNiAxMTYiIHN0cm9rZT0iI2Y1Yjk0MiIgc3Ryb2tlLXdpZHRoPSIxNSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIi8+Cjwvc3ZnPgo=" style="width:11px;height:11px">Qubro ValSniper: System Documentation</span><span>__COMMIT__</span></div>',
    "footer": '<div style="font:8pt Helvetica,Arial,sans-serif;color:#7a8696;width:100%;padding:0 17mm;display:flex;justify-content:space-between"><span>AGPL-3.0, hackathon submission</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>',
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip()


def build_toc(body: str, pages: dict[str, int]) -> str:
    items = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body)
    out, depth = ["<ul>"], 2
    for lvl, ident, title in items:
        lvl = int(lvl)
        if lvl > depth:
            out.append("<ul>")
        elif lvl < depth:
            out.append("</ul>")
        depth = lvl
        pg = f'<span class="pg">{pages[ident]}</span>' if ident in pages else ""
        out.append(f'<li><a href="#{ident}">{re.sub("<[^>]+>", "", title)}</a>{pg}</li>')
    out.append("</ul>" * (depth - 1) + "</ul>")
    return "\n".join(out)


def assemble(pages: dict[str, int]) -> str:
    body = SRC.read_text(encoding="utf-8")
    for key, (caption, fn) in FIGURES.items():
        body = body.replace(f"<!--FIG:{key}-->", f'<div class="fig">{fn()}<div class="cap">{caption}</div></div>')
    commit = git("rev-parse", "--short", "HEAD") or "unversioned"
    today = date.today().isoformat()
    logo = "data:image/png;base64," + base64.b64encode((ROOT / "docs" / "brand" / "logo-lockup-light.png").read_bytes()).decode()
    cover = f"""
<section class="cover">
  <img class="logo" alt="Qubro ValSniper" src="{logo}">
  <div class="kicker">Cloud9 x JetBrains: Sky's the Limit Hackathon 2026 &middot; Category 1</div>
  <h1>System Documentation</h1>
  <div class="sub">Architecture, system flow and detailed technical description of the Operator tendency profiler.</div>
  <table class="meta">
    <tr><td>Document date</td><td>{today}</td></tr>
    <tr><td>Repository state</td><td>commit <code>{commit}</code>, branch main</td></tr>
    <tr><td>Repository</td><td>github.com/LordArris2025/qubro-valsniper (AGPL-3.0)</td></tr>
    <tr><td>Scope</td><td>everything in the repository; statements are checked against the code and the evidence log</td></tr>
  </table>
</section>
<section class="toc pb"><h2 id="toc">Contents</h2>{build_toc(body, pages)}</section>
"""
    doc = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Qubro ValSniper: System Documentation</title><style>{CSS}</style></head><body>{cover}{body}</body></html>'
    return doc.replace("__COMMIT__", commit)


def render_pdf() -> None:
    cfg = ROOT / "scripts" / "html_to_pdf.mjs"
    commit = git("rev-parse", "--short", "HEAD") or "unversioned"
    subprocess.run(
        ["node", str(cfg), str(OUT_HTML), str(OUT_PDF),
         HEAD_FOOT_TEMPLATES["header"].replace("__COMMIT__", commit), HEAD_FOOT_TEMPLATES["footer"]],
        cwd=ROOT, check=True,
    )


def heading_pages() -> dict[str, int]:
    """Find the page of every h2/h3 in the rendered PDF (needs pypdfium2; optional)."""
    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]
    except ImportError:
        return {}
    pdf = pdfium.PdfDocument(str(OUT_PDF))
    texts = [re.sub(r"\s+", " ", pdf[i].get_textpage().get_text_range()) for i in range(len(pdf))]
    body = SRC.read_text(encoding="utf-8")
    out: dict[str, int] = {}
    marker = re.sub(r"\s+", " ", re.sub("<[^>]+>", "", re.search(r"<p>(.*?)</p>", body, re.S).group(1)))[:60]
    first_body = next((i for i, t in enumerate(texts) if marker in t), 2)
    for _lvl, ident, title in re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body):
        needle = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", title))).strip()[:50]
        for i in range(first_body, len(texts)):  # the contents pages list every heading too
            if needle in texts[i]:
                out[ident] = i + 1
                break
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    OUT_HTML.write_text(assemble({}), encoding="utf-8")
    if args.no_pdf:
        print(f"wrote {OUT_HTML}")
        return
    render_pdf()
    pages = heading_pages()
    if pages:  # second pass: the contents list is the same length, so the numbers stay valid
        OUT_HTML.write_text(assemble(pages), encoding="utf-8")
        render_pdf()
        print(f"wrote {OUT_PDF} with page numbers in the contents ({len(pages)} headings found)")
    else:
        print(f"wrote {OUT_PDF} (no page numbers in the contents: install pypdfium2 to add them)")


if __name__ == "__main__":
    sys.exit(main())
