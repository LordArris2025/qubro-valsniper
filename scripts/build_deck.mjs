// Build docs/submission/Qubro_ValSniper_Deck.pptx (16:9, English, with speaker notes).
// Needs pptxgenjs, which is not a project dependency:
//   mkdir /tmp/pptx_build && cd /tmp/pptx_build && npm init -y && npm install pptxgenjs
//   node scripts/build_deck.mjs            (PPTXGENJS_DIR overrides /tmp/pptx_build)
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

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.title = "Qubro ValSniper: Operator tendency dossier";
pptx.author = "Qubro ValSniper";
pptx.defineSlideMaster({
  title: "MAIN",
  background: { color: C.bg },
  objects: [
    { text: { text: "Qubro ValSniper  ·  github.com/LordArris2025/qubro-valsniper  ·  AGPL-3.0", options: { x: 0.55, y: 7.08, w: 9, h: 0.3, fontFace: F, fontSize: 10, color: C.dim } } },
  ],
  slideNumber: { x: 12.2, y: 7.08, w: 0.6, h: 0.3, fontFace: F, fontSize: 10, color: C.dim, align: "right" },
});

function slide(title, kicker) {
  const s = pptx.addSlide({ masterName: "MAIN" });
  s.addShape(pptx.ShapeType.rect, { x: 0.55, y: 0.52, w: 0.07, h: 0.62, fill: { color: C.teal }, line: { color: C.teal, width: 0 } });
  if (kicker) s.addText(kicker.toUpperCase(), { x: 0.75, y: 0.38, w: 11, h: 0.3, fontFace: F, fontSize: 11, bold: true, color: C.teal, charSpacing: 3, margin: 0 });
  s.addText(title, { x: 0.75, y: 0.66, w: 12, h: 0.65, fontFace: F, fontSize: 30, bold: true, color: C.text, margin: 0, valign: "top" });
  return s;
}
const bullets = (s, items, o) =>
  s.addText(
    items.map((t) => (typeof t === "string" ? { text: t, options: { bullet: { indent: 18 }, breakLine: true } } : { text: t.text, options: { bullet: { indent: 18 }, breakLine: true, bold: t.bold, color: t.color } })),
    { fontFace: F, fontSize: 18, color: C.text, valign: "top", margin: 0, paraSpaceAfter: 9, ...o },
  );
function card(s, x, y, w, h, head, body, color = C.teal, size = 15) {
  s.addShape(pptx.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.1, fill: { color: C.panel }, line: { color: C.line, width: 1 } });
  s.addShape(pptx.ShapeType.rect, { x, y: y + 0.12, w: 0.06, h: h - 0.24, fill: { color }, line: { color, width: 0 } });
  s.addText(head, { x: x + 0.25, y: y + 0.12, w: w - 0.4, h: 0.4, fontFace: F, fontSize: 16, bold: true, color, margin: 0, valign: "top" });
  s.addText(body, { x: x + 0.25, y: y + 0.55, w: w - 0.4, h: h - 0.65, fontFace: F, fontSize: size, color: C.text, margin: 0, valign: "top", paraSpaceAfter: 7 });
}
function shot(s, path, x, y, w, ratio, cap) {
  const h = w / ratio;
  s.addShape(pptx.ShapeType.roundRect, { x: x - 0.06, y: y - 0.06, w: w + 0.12, h: h + 0.12, rectRadius: 0.08, fill: { color: C.panel2 }, line: { color: C.line, width: 1 } });
  s.addImage({ path: IMG(path), x, y, w, h });
  if (cap) s.addText(cap, { x, y: y + h + 0.1, w, h: 0.5, fontFace: F, fontSize: 11, italic: true, color: C.muted, margin: 0, valign: "top" });
}

// 1 ---------------------------------------------------------------- title
{
  const s = pptx.addSlide({ masterName: "MAIN" });
  s.addShape(pptx.ShapeType.ellipse, { x: 0.8, y: 1.55, w: 0.75, h: 0.75, fill: { color: C.bg }, line: { color: C.teal, width: 3 } });
  s.addShape(pptx.ShapeType.ellipse, { x: 1.075, y: 1.825, w: 0.2, h: 0.2, fill: { color: C.teal }, line: { color: C.teal, width: 0 } });
  s.addText("CLOUD9 x JETBRAINS: SKY'S THE LIMIT HACKATHON 2026  ·  CATEGORY 1 (VAL/GC)", { x: 0.8, y: 2.55, w: 11.5, h: 0.35, fontFace: F, fontSize: 13, bold: true, color: C.teal, charSpacing: 3, margin: 0 });
  s.addText("Qubro ValSniper", { x: 0.8, y: 2.95, w: 11.5, h: 1.2, fontFace: F, fontSize: 60, bold: true, color: C.text, margin: 0 });
  s.addText("Pre-match Operator tendency dossiers from official GRID data: five measured metrics, evidence rounds, and a counter-play brief that can only cite what it was given.", { x: 0.8, y: 4.25, w: 10.5, h: 1.2, fontFace: F, fontSize: 22, color: C.muted, margin: 0, valign: "top" });
  s.addText(`github.com/LordArris2025/qubro-valsniper   ·   AGPL-3.0   ·   ${today}`, { x: 0.8, y: 6.2, w: 11.5, h: 0.35, fontFace: F, fontSize: 14, color: C.dim, margin: 0 });
  s.addNotes("Qubro ValSniper turns official GRID match data into a pre-match dossier on an opposing Operator player. It is built for Category 1 of the Cloud9 x JetBrains hackathon. Everything shown in this deck comes from the repository: the numbers, the test counts and the screenshots.");
}

// 2 ---------------------------------------------------------------- problem
{
  const s = slide("Hours of video review for one question", "The problem");
  bullets(s, [
    "Before a match, a coaching staff studies how an opposing Operator (sniper) player behaves.",
    "Where do they hold? When do they take the rifle? Do they win the first duel? What disrupts them?",
    "The answer is in the event data, but nobody has time to query it by hand for every player and map.",
    { text: "The goal: the same answer in under a minute, with the evidence a coach can open.", bold: true, color: C.teal },
  ], { x: 0.75, y: 1.7, w: 6.4, h: 4.6 });
  const stats = [["857", "official GRID series parsed"], ["298,700", "kills in the database"], ["14,977", "Operator rounds"], ["631", "players with an Operator round"]];
  stats.forEach(([n, l], i) => {
    const x = 7.7 + (i % 2) * 2.7, y = 1.85 + Math.floor(i / 2) * 2.1;
    s.addShape(pptx.ShapeType.roundRect, { x, y, w: 2.5, h: 1.85, rectRadius: 0.1, fill: { color: C.panel }, line: { color: C.line, width: 1 } });
    s.addText(n, { x, y: y + 0.25, w: 2.5, h: 0.8, fontFace: F, fontSize: 38, bold: true, color: C.teal, align: "center", margin: 0 });
    s.addText(l, { x: x + 0.15, y: y + 1.05, w: 2.2, h: 0.65, fontFace: F, fontSize: 13, color: C.muted, align: "center", margin: 0, valign: "top" });
  });
  s.addNotes("Before a match, a coaching staff spends hours in video review to learn how an opposing Operator player behaves. The data to answer this exists in the GRID feed. We parsed all 857 VALORANT series in the dataset: about 300 thousand kills and almost 15 thousand rounds where someone held an Operator.");
}

// 3 ---------------------------------------------------------------- what you get
{
  const s = slide("What a coach gets in under a minute", "The result");
  bullets(s, [
    "Five defined metrics, each with its sample size and a High / Medium / Low confidence label",
    "An original minimap: the outline is drawn from where fights happen, not game art",
    "Evidence rounds behind every claim, one click away",
    "A counter-play brief that may cite only rounds it was given",
    "A one-page printable briefing",
  ], { x: 0.75, y: 1.75, w: 4.6, h: 4.9, fontSize: 17 });
  shot(s, "docs/submission/media/01-overview.png", 5.65, 1.55, 7.2, 1.5, "The offline demo: one player on one map, with the five metrics and the brief.");
  s.addNotes("This is the workbench. Pick a player, a map and a side. The glow is where this player's Operator kills and deaths happen, the numbered rings are the three busiest cells, and the cards on the right are the five metrics with their sample size and confidence. The brief at the bottom names its source in a badge. Of the 18 demo briefs, 10 are written by Muse Spark 1.3 and 8 are template text; the badge says which.");
}

// 4 ---------------------------------------------------------------- how it works (native shapes)
{
  const s = slide("From raw feed to a grounded brief", "How it works");
  const steps = [
    ["GRID feed", ".jsonl.zst, one file per series", "857 series", C.line],
    ["Streaming ingest", "parse, validate, track game / round / session", "0 bad lines", C.teal],
    ["DuckDB", "rounds, kills, damage, casts, Operator rounds", "1.1 M damage events", C.teal],
    ["Metrics + spatial", "SQL and Python, hand-computed tests", "5 metrics", C.teal],
    ["Grounded brief", "cache, live model, or template; validated", "no key needed", C.violet],
    ["Workbench UI", "React + Canvas, FastAPI behind it", "offline demo", C.amber],
  ];
  const bw = 1.82, gap = 0.2, x0 = 0.55, y = 2.0;
  steps.forEach(([h, b, n, col], i) => {
    const x = x0 + i * (bw + gap);
    s.addShape(pptx.ShapeType.roundRect, { x, y, w: bw, h: 2.6, rectRadius: 0.1, fill: { color: C.panel }, line: { color: col, width: 1.5 } });
    s.addText(String(i + 1), { x: x + 0.12, y: y + 0.1, w: 0.4, h: 0.35, fontFace: F, fontSize: 14, bold: true, color: col === C.line ? C.muted : col, margin: 0 });
    s.addText(h, { x: x + 0.12, y: y + 0.5, w: bw - 0.24, h: 0.65, fontFace: F, fontSize: 16, bold: true, color: C.text, margin: 0, valign: "top" });
    s.addText(b, { x: x + 0.12, y: y + 1.15, w: bw - 0.24, h: 1.0, fontFace: F, fontSize: 12, color: C.muted, margin: 0, valign: "top" });
    s.addText(n, { x: x + 0.12, y: y + 2.1, w: bw - 0.24, h: 0.35, fontFace: F, fontSize: 12, bold: true, color: col === C.line ? C.muted : col, margin: 0 });
    if (i < steps.length - 1) s.addText("›", { x: x + bw - 0.02, y: y + 1.0, w: gap + 0.04, h: 0.5, fontFace: F, fontSize: 26, bold: true, color: C.teal, align: "center", margin: 0 });
  });
  s.addText("Every number shown is computed by code. A language model only writes prose from supplied aggregates, and a validator checks what it wrote.", { x: 0.75, y: 5.15, w: 11.8, h: 0.9, fontFace: F, fontSize: 19, color: C.text, margin: 0, valign: "top" });
  s.addText("Two runtime modes: live (local database) and offline demo (a small committed file of aggregates, no GRID data).", { x: 0.75, y: 6.0, w: 11.8, h: 0.6, fontFace: F, fontSize: 15, color: C.muted, margin: 0, valign: "top" });
  s.addNotes("The pipeline is deliberately simple. Files are streamed and validated, turned into round-level tables in DuckDB, and metrics are computed in SQL and Python. The language model never sees raw events and never produces a number that is shown: it receives aggregates and a list of evidence rounds and writes the explanation. A deterministic template is the fallback, so the app works with no key.");
}

// 5 ---------------------------------------------------------------- metrics
{
  const s = slide("Five metrics, each with its n and confidence", "The metrics");
  const head = (t) => ({ text: t, options: { bold: true, color: C.bg, fill: { color: C.teal }, fontFace: F, fontSize: 14 } });
  const cell = (t, o = {}) => ({ text: t, options: { color: C.text, fill: { color: C.panel }, fontFace: F, fontSize: 14, valign: "middle", ...o } });
  const rows = [
    [head("Metric"), head("The question"), head("Note")],
    [cell("Op Presence", { bold: true }), cell("How often does the player hold an Operator when they could?"), cell("estimate", { color: C.amber })],
    [cell("Opening Pick", { bold: true }), cell("Do they win or lose the first duel, within 25 s of the round going live?"), cell("-1 to +1")],
    [cell("Anchor Spots", { bold: true }), cell("Do they use the same three spots, compared with the map norm?"), cell("vs random baseline")],
    [cell("Utility Link", { bold: true }), cell("Are they caught after an aimed enemy flash or smoke?"), cell("estimate", { color: C.amber })],
    [cell("Re-Peek", { bold: true }), cell("Do they re-engage within 4 s of the first Operator hit?"), cell("damage-based")],
  ];
  s.addTable(rows, { x: 0.75, y: 1.65, w: 11.8, colW: [2.2, 7.3, 2.3], rowH: 0.6, border: { type: "solid", color: C.line, pt: 1 }, margin: [0.05, 0.12, 0.05, 0.12] });
  s.addText("Confidence: High n >= 15   ·   Medium 8 to 14   ·   Low below 8.   Two metrics are labelled estimates because GRID has no purchase or blind events.", { x: 0.75, y: 5.5, w: 11.8, h: 0.8, fontFace: F, fontSize: 16, color: C.muted, margin: 0, valign: "top" });
  s.addNotes("Each metric carries its sample size and a confidence label. Op Presence and the Utility Link are marked estimate: GRID records no purchase events and no blind events, so eligibility is estimated from money and loadout, and the utility link counts aimed enemy casts shortly before a death. Re-Peek uses damage events because there are no shot events in the data.");
}

// 6 ---------------------------------------------------------------- evidence
{
  const s = slide("Evidence you can click", "Traceable claims");
  bullets(s, [
    "Select a round: its kill and death positions light up on the map",
    "Series, game and round, side, first contact time and result",
    "Cited rounds in the brief are clickable chips",
    "The outline is drawn from fight density across 857 series: original, no game art",
  ], { x: 0.75, y: 1.8, w: 4.7, h: 4.6, fontSize: 18 });
  shot(s, "docs/submission/media/02-round-evidence.png", 5.75, 1.45, 7.1, 1.5, "Round selected on the defence side: its positions are highlighted and described.");
  s.addNotes("A claim is only useful if a coach can check it. Selecting a round highlights its positions and shows the series, game and round numbers, so the claims in the brief can be traced back. The outline is not game art: it is drawn from where fights happen across all the series.");
}

// 7 ---------------------------------------------------------------- grounded AI
{
  const s = slide("Numbers from code, words from a model", "Grounded AI");
  s.addShape(pptx.ShapeType.roundRect, { x: 0.6, y: 1.55, w: 7.3, h: 3.6, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: C.line, width: 1 } });
  s.addImage({ path: IMG("docs/submission/deck/figures/ai-chain.png"), x: 0.7, y: 1.62, w: 7.1, h: 3.46, sizing: { type: "contain", w: 7.1, h: 3.46 } });
  bullets(s, [
    "The model sees aggregates and evidence round ids only, never raw events",
    "A validator rejects invented rounds, numbers not in the input, and a number placed on the wrong metric",
    "Cache, live Muse Spark, then a deterministic template: works with no key",
    "The brief always shows whether it is template text or AI-written",
  ], { x: 8.2, y: 1.6, w: 4.6, h: 4.2, fontSize: 15 });
  s.addText("The committed demo holds 18 briefs: 10 written by Muse Spark 1.3 and checked by the validator, 8 template text. The badge on each brief says which.", { x: 0.75, y: 5.6, w: 11.8, h: 0.8, fontFace: F, fontSize: 15, color: C.amber, margin: 0, valign: "top" });
  s.addNotes("The provider chain tries the cache, then the live model if a key is set, then the template. Every brief, whatever its source, must pass the validator. A real model once called an Anchor value accuracy; that case, and the gaps an independent audit found, are now covered by tests. In this demo 10 of the 18 briefs are AI-written and 8 are template text, and the badge in the app says which. Reading the AI-written briefs found errors that the validator had passed, and each one became a new rule.");
}

// 8 ---------------------------------------------------------------- honest findings
{
  const s = slide("What the data taught us", "Honest findings");
  card(s, 0.6, 1.6, 6.0, 2.3, "The data lacks shots and blind events", "Re-Peek uses damage events and the utility link is a cast-based estimate. Both are labelled in the app and documented.", C.amber, 18);
  card(s, 6.8, 1.6, 6.0, 2.3, "Anchor spots are mostly the map's", "A player's Operator positions are only about 4 points more concentrated than random Operator positions on the same map, so the app always shows the map norm.", C.violet, 18);
  card(s, 0.6, 4.1, 6.0, 2.3, "The full run found real quirks", "Stub games, 15,712 retraction events skipped, one map with wrong bounds, and Operator pick-ups that are not events. All listed in the documentation.", C.rose, 18);
  card(s, 6.8, 4.1, 6.0, 2.3, "A first statistic fooled us", "A grid-size table looked very stable (0.80); it was an artefact of sample size. Re-measured against a random baseline, the signal is weak.", C.teal, 18);
  s.addNotes("We would rather show what the data cannot say. There are no shot or blind events, the anchor signal is weaker than it first looked, and the full run found stub games and skipped retraction events. Each of these is written down in the repository, and the interface labels the estimates.");
}

// 9 ---------------------------------------------------------------- quality
{
  const s = slide("How we checked it", "Verification");
  const big = [["99", "backend tests"], ["24", "UI unit tests"], ["5", "browser tests"], ["3", "metrics recomputed from the raw files"]];
  big.forEach(([n, l], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pptx.ShapeType.roundRect, { x, y: 1.6, w: 2.9, h: 1.7, rectRadius: 0.1, fill: { color: C.panel }, line: { color: C.line, width: 1 } });
    s.addText(n, { x, y: 1.7, w: 2.9, h: 0.9, fontFace: F, fontSize: 42, bold: true, color: C.teal, align: "center", margin: 0 });
    s.addText(l, { x: x + 0.1, y: 2.6, w: 2.7, h: 0.6, fontFace: F, fontSize: 14, color: C.muted, align: "center", margin: 0, valign: "top" });
  });
  bullets(s, [
    "Each metric has a unit test with a hand-computed expected value",
    "Three real rounds checked by hand against the raw event stream",
    "A second agent in a fresh context recomputed OPR, OPI and RPA from the raw files with its own code: all matched",
    "Anchor Concentration and UDV recomputed from the database tables by a separate script: 18 of 18 demo profiles matched",
    "The audit found validator gaps; five were closed with tests, the rest documented",
    "Fresh clone in an empty folder: setup, tests and demo work with no key, data or network",
    "An evidence log of every working step, failures included",
  ], { x: 0.75, y: 3.6, w: 11.8, h: 3.2, fontSize: 16 });
  s.addNotes("Verification is layered. Every metric has a hand-computed unit test, and three real rounds were checked against the raw stream. For an independent view, a second agent recomputed three of the five metrics from the raw files with its own code and matched the app, and the other two, Anchor Concentration and UDV, were recomputed for all 18 demo profiles from the database tables by a separate script and matched. The audit also found gaps in our validator, which we closed. The audit is in the repository.");
}

// 10 --------------------------------------------------------------- JetBrains
{
  const s = slide("Built with JetBrains tools", "How it was built");
  bullets(s, [
    { text: "PyCharm: the project IDE; its Agents panel hosts the coding agent", bold: true },
    { text: `JetBrains Air: the agent wrote the code and documents (${tags["JB:Air"] ?? 0} commits tagged [JB:Air])`, bold: true },
    { text: `Junie: one session, 22 new UI unit tests in about two minutes (${tags["JB:Junie"] ?? 0} commit tagged [JB:Junie])`, bold: true },
    "Every commit is tagged by the tool that wrote it; every working step is in the evidence log, with the failures",
    "A human reads the changes and runs every push",
  ], { x: 0.75, y: 1.65, w: 5.6, h: 5.0, fontSize: 16 });
  shot(s, "docs/evidence/screenshots/junie-session-t1-result-2026-12-09.png", 6.75, 1.5, 6.1, 2428 / 1284, "Junie's UI test session: its report and the two changed files");
  shot(s, "docs/evidence/screenshots/pycharm-agent-sessions-panel-2026-12-09.png", 6.75, 5.25, 2.5, 2536 / 1308, "The agent session in PyCharm");
  s.addText("Junie and the other agent show the same model name, so this is a second tool, not a second model.", { x: 9.6, y: 5.3, w: 3.3, h: 1.4, fontFace: F, fontSize: 13, italic: true, color: C.muted, margin: 0, valign: "top" });
  s.addNotes(`The project was developed in PyCharm with a coding agent in JetBrains Air. Commits by tool, from the git history at ${commit}: ${Object.entries(tags).map(([k, v]) => `${k} ${v}`).join(", ")}. Junie did one bounded task in its own git worktree: unit tests for the Canvas drawing and the formatting helpers. A human committed the result and the other agent re-ran the tests rather than trusting the summary. We do not claim more than that.`);
}

// 11 --------------------------------------------------------------- try it
{
  const s = slide("Try it: one command, fully offline", "For judges");
  s.addShape(pptx.ShapeType.roundRect, { x: 0.75, y: 1.7, w: 7.0, h: 1.9, rectRadius: 0.08, fill: { color: "05080D" }, line: { color: C.line, width: 1 } });
  s.addText([
    { text: "git clone https://github.com/LordArris2025/qubro-valsniper.git", options: { breakLine: true } },
    { text: "cd qubro-valsniper", options: { breakLine: true } },
    { text: "./demo.sh", options: { color: C.teal, bold: true } },
  ], { x: 1.0, y: 1.85, w: 6.6, h: 1.6, fontFace: "Courier New", fontSize: 15, color: C.text, margin: 0, valign: "middle", paraSpaceAfter: 6 });
  bullets(s, [
    "Sets itself up the first time, starts the app, opens your browser",
    "No API key, no GRID download, no network",
    "Needs Python 3.12+ and Node 20+ (Node only builds the UI)",
    "Open source, AGPL-3.0",
  ], { x: 0.75, y: 3.95, w: 7.0, h: 2.8, fontSize: 17 });
  card(s, 8.2, 1.7, 4.6, 3.9, "Read more in the repository", "README: run steps\nJUDGES.md: one-page guide\ndocs/METHODOLOGY.md\ndocs/AUDIT.md: independent audit\nAI_SHOWCASE.md: the workflow story\nSystem documentation (PDF)", C.amber, 17);
  s.addNotes("A judge clones the repository and runs one command. The script creates the environment, builds the interface, finds a free port, waits until the server answers and opens the browser. The demo uses committed aggregate fixtures, so it needs no key, no GRID data and no network.");
}

// 12 --------------------------------------------------------------- limits and next
{
  const s = slide("Limits and next steps", "Honest status");
  card(s, 0.6, 1.6, 6.0, 4.9, "Limits", "Two metrics are estimates\nNo coach has reviewed the metrics or the interface\nThe demo has three players on four maps\nOf 18 demo briefs, 10 are AI-written and 8 template\nThe validator checks numbers and citations, not every sentence\nTested on one Python and one Node version", C.rose, 18);
  card(s, 6.8, 1.6, 6.0, 4.9, "Next", "A coach review, recorded in the evidence log\nRequire a caveat in every brief with a small sample\nRecompute Anchor and Utility from the raw files\nHandle retraction events; add shooter positions\nA hosted demo and a CI workflow", C.teal, 18);
  s.addNotes("These limits are also written in the methodology document. The most valuable next step is a coach reviewing the metrics and the interface, because the definitions are ours and have not been validated by someone who scouts for a living.");
}

// 13 --------------------------------------------------------------- close
{
  const s = pptx.addSlide({ masterName: "MAIN" });
  s.addText("Thank you", { x: 0.8, y: 2.3, w: 11.5, h: 1.2, fontFace: F, fontSize: 54, bold: true, color: C.text, margin: 0 });
  s.addText("Qubro ValSniper: measured first, explained second, evidence always.", { x: 0.8, y: 3.6, w: 11.5, h: 0.7, fontFace: F, fontSize: 22, color: C.teal, margin: 0 });
  s.addText("github.com/LordArris2025/qubro-valsniper   ·   AGPL-3.0\nBuilt in PyCharm with JetBrains Air and Junie", { x: 0.8, y: 4.7, w: 11.5, h: 1.0, fontFace: F, fontSize: 16, color: C.muted, margin: 0, valign: "top" });
  s.addNotes("Thank you. The repository has everything: the code, the evidence log with its failures, the methodology, the independent audit and the one-command demo.");
}

const out = resolve(ROOT, "docs/submission/Qubro_ValSniper_Deck.pptx");
await pptx.writeFile({ fileName: out });
console.log("wrote", out, "| commit", commit, "| tags", JSON.stringify(tags));
