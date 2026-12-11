// Build docs/submission/Qubro_ValSniper_Deck.pptx (16:9, English, with speaker notes).
// Needs pptxgenjs, which is not a project dependency:
//   mkdir /tmp/pptx_build && cd /tmp/pptx_build && npm init -y && npm install pptxgenjs
//   node scripts/build_deck.mjs            (PPTXGENJS_DIR overrides /tmp/pptx_build)
// Backgrounds come from scripts/build_deck_assets.py (outputs are committed).
// Every figure in the deck comes from the repository (database counts, test counts, git history).
import { createRequire } from "node:module";
import { execSync } from "node:child_process";
import { resolve } from "node:path";

const require = createRequire((process.env.PPTXGENJS_DIR ?? "/tmp/pptx_build") + "/");
const pptxgen = require("pptxgenjs");
const ROOT = resolve(import.meta.dirname, "..");
const IMG = (p) => resolve(ROOT, p);
const sh = (c) => execSync(c, { cwd: ROOT }).toString().trim();

// ---- facts read from the repository
const tags = Object.fromEntries(
  sh("git log --format=%s")
    .split("\n")
    .map((s) => (s.match(/^\[([^\]]+)\]/) ?? [])[1])
    .filter(Boolean)
    .reduce((m, t) => m.set(t, (m.get(t) ?? 0) + 1), new Map()),
);
const commit = sh("git rev-parse --short HEAD");
const today = new Date().toISOString().slice(0, 10);

// ---- look
const C = { bg: "0A0E14", panel: "111823", panel2: "162132", line: "2C405C", text: "E8EEF6", muted: "93A6BD", dim: "61758D", teal: "2DD4BF", amber: "F5B942", rose: "FB7185", violet: "A78BFA" };
const F = "Arial";
const W = 13.333, H = 7.5;
const BG = { content: IMG("docs/submission/deck/figures/bg-content.png"), title: IMG("docs/submission/deck/figures/bg-title.png") };
const LOGO = IMG("docs/brand/logo-lockup.png");

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.title = "Qubro ValSniper: Operator tendency dossier";
pptx.author = "Qubro ValSniper";
const footer = { text: { text: "Qubro ValSniper  ·  github.com/LordArris2025/qubro-valsniper  ·  AGPL-3.0", options: { x: 0.6, y: 7.1, w: 9, h: 0.28, fontFace: F, fontSize: 10, color: C.dim, margin: 0 } } };
pptx.defineSlideMaster({
  title: "MAIN",
  background: { path: BG.content },
  objects: [footer],
  slideNumber: { x: 12.2, y: 7.1, w: 0.55, h: 0.28, fontFace: F, fontSize: 10, color: C.dim, align: "right" },
});
pptx.defineSlideMaster({ title: "TITLE", background: { path: BG.title }, objects: [] });

const R = (s, x, y, w, h, o = {}) => s.addShape(pptx.ShapeType.roundRect, { x, y, w, h, rectRadius: o.r ?? 0.12, fill: { color: o.fill ?? C.panel }, line: { color: o.line ?? C.line, width: o.lw ?? 1 } });
const T = (s, text, x, y, w, h, o = {}) => s.addText(text, { x, y, w, h, fontFace: o.font ?? F, fontSize: o.size ?? 16, color: o.color ?? C.text, bold: o.bold, italic: o.italic, align: o.align, valign: o.valign ?? "top", margin: 0, charSpacing: o.cs, paraSpaceAfter: o.psa, lineSpacingMultiple: o.lsm });

function slide(title, kicker) {
  const s = pptx.addSlide({ masterName: "MAIN" });
  if (kicker) T(s, kicker.toUpperCase(), 0.7, 0.42, 9, 0.3, { size: 12, bold: true, color: C.teal, cs: 4 });
  T(s, title, 0.7, 0.74, 11, 0.75, { size: 34, bold: true });
  return s;
}
// numbered row: badge, title, subtitle
function row(s, x, y, w, n, head, sub, color = C.teal, h = 0.82) {
  s.addShape(pptx.ShapeType.ellipse, { x, y: y + 0.04, w: 0.5, h: 0.5, fill: { color: C.panel }, line: { color, width: 1.5 } });
  T(s, String(n), x, y + 0.04, 0.5, 0.5, { size: 15, bold: true, color, align: "center", valign: "middle" });
  T(s, head, x + 0.75, y, w - 0.75, 0.36, { size: 19, bold: true });
  if (sub) T(s, sub, x + 0.75, y + 0.38, w - 0.75, h - 0.38, { size: 14, color: C.muted });
}
function tile(s, x, y, w, h, big, label, color = C.teal, bigSize = 40) {
  R(s, x, y, w, h);
  s.addShape(pptx.ShapeType.rect, { x: x + 0.3, y, w: 0.5, h: 0.05, fill: { color }, line: { color, width: 0 } });
  T(s, big, x, y + h * 0.17, w, h * 0.45, { size: bigSize, bold: true, color, align: "center", valign: "middle" });
  T(s, label, x + 0.15, y + h * 0.62, w - 0.3, h * 0.34, { size: 13, color: C.muted, align: "center" });
}
function card(s, x, y, w, h, head, body, color = C.teal, size = 15) {
  R(s, x, y, w, h);
  s.addShape(pptx.ShapeType.rect, { x: x + 0.3, y, w: 0.7, h: 0.06, fill: { color }, line: { color, width: 0 } });
  T(s, head, x + 0.3, y + 0.28, w - 0.6, 0.45, { size: 19, bold: true, color });
  T(s, body, x + 0.3, y + 0.85, w - 0.6, h - 1.0, { size, color: C.text, psa: 8 });
}
function pill(s, text, x, y, w, color) {
  s.addShape(pptx.ShapeType.roundRect, { x, y, w, h: 0.34, rectRadius: 0.17, fill: { color: C.bg }, line: { color, width: 1.25 } });
  T(s, text, x, y, w, 0.34, { size: 12, bold: true, color, align: "center", valign: "middle" });
}
function shot(s, path, x, y, w, ratio, cap) {
  const h = w / ratio;
  R(s, x - 0.08, y - 0.08, w + 0.16, h + 0.16, { fill: C.panel2, r: 0.14 });
  s.addImage({ path: IMG(path), x, y, w, h });
  if (cap) T(s, cap, x, y + h + 0.16, w, 0.5, { size: 12, italic: true, color: C.muted });
  return h;
}
const check = (s, x, y, color = C.teal) => {
  s.addShape(pptx.ShapeType.ellipse, { x, y, w: 0.3, h: 0.3, fill: { color: C.bg }, line: { color, width: 1.25 } });
  T(s, "✓", x, y, 0.3, 0.3, { size: 12, bold: true, color, align: "center", valign: "middle" });
};

// 1 ---------------------------------------------------------------- title
{
  const s = pptx.addSlide({ masterName: "TITLE" });
  s.addImage({ path: LOGO, x: 0.75, y: 0.95, w: 5.9, h: 5.9 * 280 / 1280 });
  T(s, "CLOUD9 x JETBRAINS: SKY'S THE LIMIT HACKATHON 2026  ·  CATEGORY 1 (VAL/GC)", 0.8, 2.6, 5.9, 0.6, { size: 11, bold: true, color: C.teal, cs: 2 });
  T(s, "Know the Operator before the first duel.", 0.8, 3.4, 5.9, 1.9, { size: 38, bold: true, lsm: 0.95 });
  T(s, "Pre-match tendency dossiers from official GRID data: five measured metrics, evidence rounds, and a counter-play brief that can only cite what it was given.", 0.8, 5.25, 5.7, 1.2, { size: 15.5, color: C.muted });
  T(s, `github.com/LordArris2025/qubro-valsniper   ·   AGPL-3.0   ·   ${today}`, 0.8, 6.75, 7, 0.3, { size: 12, color: C.dim });
  shot(s, "docs/submission/media/01-overview.png", 7.45, 1.75, 5.3, 1.5);
  [["5 metrics", C.teal, 7.45], ["857 series parsed", C.violet, 9.3], ["99 backend tests", C.amber, 11.15]].forEach(([t, c, x]) => pill(s, t, x, 5.55, 1.6, c));
  s.addNotes("Qubro ValSniper turns official GRID match data into a pre-match dossier on an opposing Operator player. It is built for Category 1 of the Cloud9 x JetBrains hackathon. Everything shown in this deck comes from the repository: the numbers, the test counts and the screenshots.");
}

// 2 ---------------------------------------------------------------- problem
{
  const s = slide("Hours of video review for one question", "The problem");
  const q = [["Where do they hold?", "Which spots does this Operator player use, and how fixed are they?"], ["When do they take the rifle?", "How often, out of the rounds where they could?"], ["Do they win the first duel?", "The opening pick decides the round more than anything else."], ["What disrupts them?", "Does an enemy flash or smoke come before their deaths?"]];
  q.forEach(([h, sub], i) => row(s, 0.7, 1.9 + i * 1.02, 6.4, i + 1, h, sub));
  R(s, 0.7, 6.0, 6.4, 0.78, { fill: "0E2A2C", line: C.teal });
  T(s, "The goal: the same answer in under a minute, with the evidence a coach can open.", 0.95, 6.0, 6.0, 0.78, { size: 16, bold: true, color: C.teal, valign: "middle" });
  [["857", "official GRID series parsed"], ["298,700", "kills in the database"], ["14,977", "Operator rounds"], ["631", "players with an Operator round"]].forEach(([n, l], i) =>
    tile(s, 7.75 + (i % 2) * 2.65, 1.9 + Math.floor(i / 2) * 2.45, 2.45, 2.2, n, l, i % 2 ? C.violet : C.teal, 36));
  s.addNotes("Before a match, a coaching staff spends hours in video review to learn how an opposing Operator player behaves. The data to answer this exists in the GRID feed. We parsed all 857 VALORANT series in the dataset: about 300 thousand kills and almost 15 thousand rounds where someone held an Operator.");
}

// 3 ---------------------------------------------------------------- what you get
{
  const s = slide("What a coach gets in under a minute", "The result");
  const items = [["Five defined metrics", "Each with its sample size and a High / Medium / Low confidence label"], ["An original minimap", "The outline is drawn from where fights happen, not game art"], ["Evidence one click away", "Rounds behind every claim"], ["A grounded counter-play brief", "It may cite only rounds it was given"], ["A one-page printable briefing", "For the team meeting"]];
  items.forEach(([h, sub], i) => row(s, 0.7, 1.85 + i * 1.0, 5.0, i + 1, h, sub));
  shot(s, "docs/submission/media/01-overview.png", 6.15, 1.75, 6.6, 1.5, "The offline demo: one player on one map, with the five metrics and the brief.");
  s.addNotes("This is the workbench. Pick a player, a map and a side. The glow is where this player's Operator kills and deaths happen, the numbered rings are the three busiest cells, and the cards on the right are the five metrics with their sample size and confidence. The brief at the bottom names its source in a badge. Of the 18 demo briefs, 10 are written by Muse Spark 1.3 and 8 are template text; the badge says which.");
}

// 4 ---------------------------------------------------------------- how it works
{
  const s = slide("From raw feed to a grounded brief", "How it works");
  const steps = [
    ["GRID feed", ".jsonl.zst, one file per series", "857 series", C.muted],
    ["Streaming ingest", "parse, validate, track game / round / session", "0 bad lines", C.teal],
    ["DuckDB", "rounds, kills, damage, casts, Operator rounds", "1.1 M damage events", C.teal],
    ["Metrics + spatial", "SQL and Python, hand-computed tests", "5 metrics", C.teal],
    ["Grounded brief", "cache, live model, or template; validated", "no key needed", C.violet],
    ["Workbench UI", "React + Canvas, FastAPI behind it", "offline demo", C.amber],
  ];
  const bw = 1.84, gap = 0.2, x0 = 0.6, y = 1.85;
  steps.forEach(([h, b, n, col], i) => {
    const x = x0 + i * (bw + gap);
    R(s, x, y, bw, 2.85, { line: col, lw: 1.5 });
    T(s, String(i + 1).padStart(2, "0"), x + 0.2, y + 0.18, 0.8, 0.45, { size: 24, bold: true, color: col });
    T(s, h, x + 0.2, y + 0.78, bw - 0.35, 0.65, { size: 17, bold: true });
    T(s, b, x + 0.2, y + 1.45, bw - 0.35, 0.85, { size: 12.5, color: C.muted });
    T(s, n, x + 0.2, y + 2.4, bw - 0.35, 0.3, { size: 12.5, bold: true, color: col });
    if (i < steps.length - 1) T(s, "›", x + bw - 0.02, y + 1.15, gap + 0.04, 0.5, { size: 28, bold: true, color: C.teal, align: "center" });
  });
  R(s, 0.6, 5.2, 12.1, 1.15, { fill: "0E2A2C", line: C.teal });
  T(s, "Every number shown is computed by code. A language model only writes prose from supplied aggregates, and a validator checks what it wrote.", 0.9, 5.2, 11.5, 1.15, { size: 18, bold: true, valign: "middle" });
  T(s, "Two runtime modes: live (local database) and offline demo (a small committed file of aggregates, no GRID data).", 0.6, 6.55, 12, 0.4, { size: 14, color: C.muted });
  s.addNotes("The pipeline is deliberately simple. Files are streamed and validated, turned into round-level tables in DuckDB, and metrics are computed in SQL and Python. The language model never sees raw events and never produces a number that is shown: it receives aggregates and a list of evidence rounds and writes the explanation. A deterministic template is the fallback, so the app works with no key.");
}

// 5 ---------------------------------------------------------------- metrics
{
  const s = slide("Five metrics, each with its n and confidence", "The metrics");
  const rows = [
    ["Op Presence", "How often does the player hold an Operator when they could?", "estimate", C.amber],
    ["Opening Pick", "Do they win or lose the first duel, within 25 s of the round going live?", "-1 to +1", C.teal],
    ["Anchor Spots", "Do they use the same three spots, compared with the map norm?", "vs random baseline", C.violet],
    ["Utility Link", "Are they caught after an aimed enemy flash or smoke?", "estimate", C.amber],
    ["Re-Peek", "Do they re-engage within 4 s of the first Operator hit?", "damage-based", C.teal],
  ];
  rows.forEach(([m, qn, tag, col], i) => {
    const y = 1.8 + i * 0.93;
    R(s, 0.7, y, 12.0, 0.8);
    s.addShape(pptx.ShapeType.rect, { x: 0.7, y: y + 0.12, w: 0.07, h: 0.56, fill: { color: col }, line: { color: col, width: 0 } });
    T(s, m, 1.0, y, 2.5, 0.8, { size: 19, bold: true, valign: "middle" });
    T(s, qn, 3.55, y, 6.4, 0.8, { size: 15, color: C.muted, valign: "middle" });
    pill(s, tag, 10.35, y + 0.23, 2.1, col);
  });
  T(s, "Confidence: High n >= 15   ·   Medium 8 to 14   ·   Low below 8.   Two metrics are labelled estimates because GRID has no purchase or blind events.", 0.7, 6.55, 12, 0.4, { size: 14, color: C.muted });
  s.addNotes("Each metric carries its sample size and a confidence label. Op Presence and the Utility Link are marked estimate: GRID records no purchase events and no blind events, so eligibility is estimated from money and loadout, and the utility link counts aimed enemy casts shortly before a death. Re-Peek uses damage events because there are no shot events in the data.");
}

// 6 ---------------------------------------------------------------- evidence
{
  const s = slide("Evidence you can click", "Traceable claims");
  const items = [["Select a round", "Its kill and death positions light up on the map"], ["Every round is described", "Series, game and round, side, first contact time and result"], ["Cited rounds are chips", "Click one in the brief and the map answers"], ["An original outline", "Drawn from fight density across 857 series: no game art"]];
  items.forEach(([h, sub], i) => row(s, 0.7, 1.9 + i * 1.12, 4.9, i + 1, h, sub, i % 2 ? C.violet : C.teal, 0.95));
  shot(s, "docs/submission/media/02-round-evidence.png", 6.05, 1.75, 6.7, 1.5, "Round selected on the defence side: its positions are highlighted and described.");
  s.addNotes("A claim is only useful if a coach can check it. Selecting a round highlights its positions and shows the series, game and round numbers, so the claims in the brief can be traced back. The outline is not game art: it is drawn from where fights happen across all the series.");
}

// 7 ---------------------------------------------------------------- grounded AI
{
  const s = slide("Numbers from code, words from a model", "Grounded AI");
  R(s, 0.6, 1.75, 7.0, 3.7, { fill: "FFFFFF", line: C.line, r: 0.14 });
  s.addImage({ path: IMG("docs/submission/deck/figures/ai-chain.png"), x: 0.72, y: 1.83, w: 6.76, h: 3.54, sizing: { type: "contain", w: 6.76, h: 3.54 } });
  const pts = [["The model sees aggregates", "and evidence round ids only, never raw events"], ["A validator rejects", "invented rounds, numbers not in the input, a number on the wrong metric"], ["Cache, live model, template", "works with no key"], ["The badge tells the truth", "template text or AI-written, on every brief"]];
  pts.forEach(([h, sub], i) => row(s, 8.0, 1.8 + i * 0.95, 4.8, i + 1, h, sub, C.violet, 0.9));
  tile(s, 0.6, 5.75, 2.3, 1.15, "10 / 18", "Muse Spark 1.3", C.violet, 26);
  tile(s, 3.05, 5.75, 2.3, 1.15, "8 / 18", "template text", C.muted, 26);
  T(s, "The committed demo holds 18 briefs: 10 written by Muse Spark 1.3 and checked by the validator, 8 template text. The badge on each brief says which.", 5.65, 5.75, 7.0, 1.15, { size: 15, color: C.amber, valign: "middle" });
  s.addNotes("The provider chain tries the cache, then the live model if a key is set, then the template. Every brief, whatever its source, must pass the validator. A real model once called an Anchor value accuracy; that case, and the gaps an independent audit found, are now covered by tests. In this demo 10 of the 18 briefs are AI-written and 8 are template text, and the badge in the app says which. Reading the AI-written briefs found errors that the validator had passed, and each one became a new rule.");
}

// 8 ---------------------------------------------------------------- honest findings
{
  const s = slide("What the data taught us", "Honest findings");
  card(s, 0.6, 1.75, 6.0, 2.35, "The data lacks shots and blind events", "Re-Peek uses damage events and the utility link is a cast-based estimate. Both are labelled in the app and documented.", C.amber, 16);
  card(s, 6.75, 1.75, 6.0, 2.35, "Anchor spots are mostly the map's", "A player's Operator positions are only about 4 points more concentrated than random Operator positions on the same map, so the app always shows the map norm.", C.violet, 16);
  card(s, 0.6, 4.3, 6.0, 2.35, "The full run found real quirks", "Stub games, 15,712 retraction events skipped, one map with wrong bounds, and Operator pick-ups that are not events. All listed in the documentation.", C.rose, 16);
  card(s, 6.75, 4.3, 6.0, 2.35, "A first statistic fooled us", "A grid-size table looked very stable (0.80); it was an artefact of sample size. Re-measured against a random baseline, the signal is weak.", C.teal, 16);
  s.addNotes("We would rather show what the data cannot say. There are no shot or blind events, the anchor signal is weaker than it first looked, and the full run found stub games and skipped retraction events. Each of these is written down in the repository, and the interface labels the estimates.");
}

// 9 ---------------------------------------------------------------- quality
{
  const s = slide("How we checked it", "Verification");
  [["99", "backend tests"], ["24", "UI unit tests"], ["5", "browser tests"], ["3", "metrics recomputed from the raw files"]].forEach(([n, l], i) =>
    tile(s, 0.6 + i * 3.08, 1.7, 2.9, 1.75, n, l, i === 3 ? C.violet : C.teal, 40));
  const pts = [
    "Each metric has a unit test with a hand-computed expected value",
    "Three real rounds checked by hand against the raw event stream",
    "A second agent in a fresh context recomputed OPR, OPI and RPA from the raw files with its own code: all matched",
    "Anchor Concentration and UDV recomputed from the database tables by a separate script: 18 of 18 demo profiles matched",
    "The audit found validator gaps; five were closed with tests, the rest documented",
    "Fresh clone in an empty folder: setup, tests and demo work with no key, data or network",
    "An evidence log of every working step, failures included",
  ];
  pts.forEach((t, i) => { const y = 3.75 + i * 0.44; check(s, 0.75, y + 0.02); T(s, t, 1.25, y, 11.4, 0.4, { size: 15, valign: "middle" }); });
  s.addNotes("Verification is layered. Every metric has a hand-computed unit test, and three real rounds were checked against the raw stream. For an independent view, a second agent recomputed three of the five metrics from the raw files with its own code and matched the app, and the other two, Anchor Concentration and UDV, were recomputed for all 18 demo profiles from the database tables by a separate script and matched. The audit also found gaps in our validator, which we closed. The audit is in the repository.");
}

// 10 --------------------------------------------------------------- JetBrains
{
  const s = slide("Built with JetBrains tools", "How it was built");
  const tools = [
    ["PyCharm", "The project IDE. Its Agents panel hosts the coding agent.", `${tags["JB:PyCharm"] ?? 0} commit`, C.teal],
    ["JetBrains Air", "The agent that wrote the code and the documents.", `${tags["JB:Air"] ?? 0} commits tagged [JB:Air]`, C.violet],
    ["Junie", "One session: 22 new UI unit tests in about two minutes.", `${tags["JB:Junie"] ?? 0} commit tagged [JB:Junie]`, C.amber],
  ];
  tools.forEach(([h, b, n, col], i) => {
    const y = 1.75 + i * 1.62;
    R(s, 0.6, y, 5.9, 1.45, { line: col, lw: 1.5 });
    T(s, h, 0.9, y + 0.15, 3.2, 0.4, { size: 20, bold: true, color: col });
    T(s, b, 0.9, y + 0.6, 5.35, 0.5, { size: 13.5, color: C.text });
    T(s, n, 0.9, y + 1.08, 5.35, 0.3, { size: 12.5, bold: true, color: C.muted });
  });
  T(s, "Every commit is tagged by the tool that wrote it; every working step is in the evidence log, with the failures. A human reads the changes and runs every push.", 6.9, 6.35, 5.85, 0.6, { size: 12.5, color: C.muted });
  shot(s, "docs/evidence/screenshots/junie-session-t1-result-2026-12-09.png", 6.9, 1.7, 5.85, 2428 / 1284, "Junie's UI test session: its report and the two changed files.");
  T(s, "Junie and the other agent show the same model name, so this is a second tool, not a second model.", 6.9, 5.7, 5.85, 0.6, { size: 12.5, italic: true, color: C.muted });
  s.addNotes(`The project was developed in PyCharm with a coding agent in JetBrains Air. Commits by tool, from the git history at ${commit}: ${Object.entries(tags).map(([k, v]) => `${k} ${v}`).join(", ")}. Junie did one bounded task in its own git worktree: unit tests for the Canvas drawing and the formatting helpers. A human committed the result and the other agent re-ran the tests rather than trusting the summary. We do not claim more than that.`);
}

// 11 --------------------------------------------------------------- try it
{
  const s = slide("Try it: one command, fully offline", "For judges");
  R(s, 0.7, 1.8, 6.8, 2.0, { fill: "05080D" });
  ["#FF5F57", "#FEBC2E", "#28C840"].forEach((c, i) => s.addShape(pptx.ShapeType.ellipse, { x: 0.95 + i * 0.26, y: 1.97, w: 0.15, h: 0.15, fill: { color: c.slice(1) }, line: { color: c.slice(1), width: 0 } }));
  s.addText([
    { text: "$ git clone https://github.com/LordArris2025/qubro-valsniper.git", options: { breakLine: true } },
    { text: "$ cd qubro-valsniper", options: { breakLine: true } },
    { text: "$ ./demo.sh", options: { color: C.teal, bold: true } },
  ], { x: 0.95, y: 2.3, w: 6.4, h: 1.4, fontFace: "Courier New", fontSize: 13.5, color: C.text, margin: 0, valign: "middle", paraSpaceAfter: 6 });
  [["Sets itself up the first time, starts the app, opens your browser"], ["No API key, no GRID download, no network"], ["Needs Python 3.12+ and Node 20+ (Node only builds the UI)"], ["Open source, AGPL-3.0"]].forEach(([t], i) => { const y = 4.15 + i * 0.62; check(s, 0.75, y + 0.04); T(s, t, 1.25, y, 6.3, 0.45, { size: 15.5, valign: "middle" }); });
  R(s, 8.0, 1.8, 4.75, 4.85);
  T(s, "READ MORE IN THE REPOSITORY", 8.3, 2.0, 4.2, 0.3, { size: 12, bold: true, color: C.amber, cs: 3 });
  [["README", "run steps"], ["JUDGES.md", "one-page guide"], ["docs/METHODOLOGY.md", "metric definitions"], ["docs/AUDIT.md", "independent audit"], ["AI_SHOWCASE.md", "the workflow story"], ["System documentation", "PDF"]].forEach(([a, b], i) => {
    const y = 2.5 + i * 0.68;
    T(s, a, 8.3, y, 4.2, 0.3, { size: 15, bold: true, font: "Courier New" });
    T(s, b, 8.3, y + 0.3, 4.2, 0.3, { size: 12.5, color: C.muted });
  });
  s.addNotes("A judge clones the repository and runs one command. The script creates the environment, builds the interface, finds a free port, waits until the server answers and opens the browser. The demo uses committed aggregate fixtures, so it needs no key, no GRID data and no network.");
}

// 12 --------------------------------------------------------------- limits and next
{
  const s = slide("Limits and next steps", "Honest status");
  const lim = ["Two metrics are estimates", "No coach has reviewed the metrics or the interface", "The demo has three players on four maps", "Of 18 demo briefs, 10 are AI-written and 8 template", "The validator checks numbers and citations, not every sentence", "Tested on one Python and one Node version"];
  const nxt = ["A coach review, recorded in the evidence log", "Require a caveat in every brief with a small sample", "Recompute Anchor and Utility from the raw files", "Handle retraction events; add shooter positions", "A hosted demo and a CI workflow"];
  R(s, 0.6, 1.75, 6.0, 4.95); R(s, 6.75, 1.75, 6.0, 4.95);
  s.addShape(pptx.ShapeType.rect, { x: 0.9, y: 1.75, w: 0.7, h: 0.06, fill: { color: C.rose }, line: { color: C.rose, width: 0 } });
  s.addShape(pptx.ShapeType.rect, { x: 7.05, y: 1.75, w: 0.7, h: 0.06, fill: { color: C.teal }, line: { color: C.teal, width: 0 } });
  T(s, "Limits", 0.9, 2.0, 5.4, 0.45, { size: 21, bold: true, color: C.rose });
  T(s, "Next", 7.05, 2.0, 5.4, 0.45, { size: 21, bold: true, color: C.teal });
  lim.forEach((t, i) => { const y = 2.65 + i * 0.66; T(s, "—", 0.9, y, 0.4, 0.55, { size: 16, bold: true, color: C.rose, valign: "middle" }); T(s, t, 1.3, y, 5.1, 0.55, { size: 15.5, valign: "middle" }); });
  nxt.forEach((t, i) => { const y = 2.65 + i * 0.78; T(s, "→", 7.05, y, 0.4, 0.62, { size: 17, bold: true, color: C.teal, valign: "middle" }); T(s, t, 7.5, y, 5.0, 0.62, { size: 15.5, valign: "middle" }); });
  s.addNotes("These limits are also written in the methodology document. The most valuable next step is a coach reviewing the metrics and the interface, because the definitions are ours and have not been validated by someone who scouts for a living.");
}

// 13 --------------------------------------------------------------- close
{
  const s = pptx.addSlide({ masterName: "TITLE" });
  s.addImage({ path: LOGO, x: 0.8, y: 1.6, w: 7.2, h: 7.2 * 280 / 1280 });
  T(s, "Measured first, explained second, evidence always.", 0.8, 3.7, 9.5, 1.2, { size: 34, bold: true, lsm: 0.95 });
  T(s, "github.com/LordArris2025/qubro-valsniper   ·   AGPL-3.0", 0.8, 5.5, 11, 0.4, { size: 17, color: C.teal, bold: true });
  T(s, "Built in PyCharm with JetBrains Air and Junie", 0.8, 5.95, 11, 0.4, { size: 15, color: C.muted });
  s.addNotes("Thank you. The repository has everything: the code, the evidence log with its failures, the methodology, the independent audit and the one-command demo.");
}

const out = resolve(ROOT, "docs/submission/Qubro_ValSniper_Deck.pptx");
await pptx.writeFile({ fileName: out });
console.log("wrote", out, "| commit", commit, "| tags", JSON.stringify(tags));
