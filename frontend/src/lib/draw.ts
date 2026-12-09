import type { Cell, Footprint, Hotspot, RoundCard } from "../api";

export const HEAT_GRID = 32; // display cells of the heat and the round points
const COLORS = { kill: "#2dd4bf", death: "#fb7185", ring: "#2dd4bf", amber: "245,185,66" };

export interface Scene {
  footprint: Footprint | null;
  heat: Cell[];
  hotspots: Hotspot[];
  rounds: RoundCard[];
  selected: number | null;
}

/** Unit square (v up) to canvas pixels (y down). */
export const px = (u: number, w: number): number => u * w;
export const py = (v: number, h: number): number => (1 - v) * h;

/** The 32 x 32 cell under a canvas point, or null outside the map. */
export function cellAt(x: number, y: number, w: number, h: number): { i: number; j: number } | null {
  if (x < 0 || y < 0 || x > w || y > h) return null;
  return { i: Math.min(HEAT_GRID - 1, Math.floor((x / w) * HEAT_GRID)), j: Math.min(HEAT_GRID - 1, Math.floor((1 - y / h) * HEAT_GRID)) };
}

function drawBackground(ctx: CanvasRenderingContext2D, w: number, h: number): void {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, "#0e1622");
  g.addColorStop(1, "#0a111b");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = "rgba(147,166,189,0.07)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let k = 1; k < 8; k++) {
    ctx.moveTo((k / 8) * w, 0); ctx.lineTo((k / 8) * w, h);
    ctx.moveTo(0, (k / 8) * h); ctx.lineTo(w, (k / 8) * h);
  }
  ctx.stroke();
}

/** Original outline: where fights happen across all players, drawn as a soft density silhouette. */
function drawFootprint(ctx: CanvasRenderingContext2D, fp: Footprint, w: number, h: number): void {
  const cw = w / fp.grid, ch = h / fp.grid;
  for (const c of fp.cells) {
    const a = 0.08 + 0.5 * c.v;
    ctx.fillStyle = `rgba(110,140,185,${a.toFixed(3)})`;
    ctx.fillRect(c.i * cw, (fp.grid - 1 - c.j) * ch, cw + 0.6, ch + 0.6);
  }
}

function drawHeat(ctx: CanvasRenderingContext2D, heat: Cell[], w: number, h: number): void {
  const max = Math.max(1, ...heat.map((c) => c.v));
  const cw = w / HEAT_GRID, ch = h / HEAT_GRID;
  ctx.globalCompositeOperation = "lighter";
  for (const c of heat) {
    const a = 0.22 + 0.7 * Math.sqrt(c.v / max);
    const cx = (c.i + 0.5) * cw, cy = (HEAT_GRID - c.j - 0.5) * ch, r = Math.max(cw, ch) * 2.4;
    const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
    g.addColorStop(0, `rgba(${COLORS.amber},${a.toFixed(3)})`);
    g.addColorStop(1, `rgba(${COLORS.amber},0)`);
    ctx.fillStyle = g;
    ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
  }
  ctx.globalCompositeOperation = "source-over";
}

function drawHotspots(ctx: CanvasRenderingContext2D, spots: Hotspot[], w: number, h: number): void {
  const r = Math.min(w, h) / 12 / 2 + 3;
  spots.forEach((s, k) => {
    const x = px(s.x, w), y = py(s.y, h);
    ctx.strokeStyle = COLORS.ring;
    ctx.lineWidth = 2;
    ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#052e2a";
    ctx.beginPath(); ctx.arc(x - r * 0.72, y - r * 0.72, 9, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = COLORS.ring; ctx.lineWidth = 1.5; ctx.stroke();
    ctx.fillStyle = "#e8eef6"; ctx.font = "700 11px system-ui"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(String(k + 1), x - r * 0.72, y - r * 0.72 + 0.5);
  });
}

function marker(ctx: CanvasRenderingContext2D, kind: string, x: number, y: number, size: number): void {
  ctx.beginPath();
  if (kind === "death") {
    ctx.moveTo(x, y - size); ctx.lineTo(x + size, y); ctx.lineTo(x, y + size); ctx.lineTo(x - size, y); ctx.closePath();
  } else {
    ctx.arc(x, y, size, 0, Math.PI * 2);
  }
}

function drawPoints(ctx: CanvasRenderingContext2D, rounds: RoundCard[], selected: number | null, w: number, h: number): void {
  const cw = w / HEAT_GRID, ch = h / HEAT_GRID;
  rounds.forEach((rc, idx) => {
    if (idx === selected) return;
    rc.points.forEach((p, k) => {
      ctx.fillStyle = rc.kinds[k] === "death" ? "rgba(251,113,133,0.55)" : "rgba(45,212,191,0.55)";
      marker(ctx, rc.kinds[k], (p.i + 0.5) * cw, (HEAT_GRID - p.j - 0.5) * ch, 2.8);
      ctx.fill();
    });
  });
  if (selected == null || !rounds[selected]) return;
  const rc = rounds[selected];
  rc.points.forEach((p, k) => {
    const x = (p.i + 0.5) * cw, y = (HEAT_GRID - p.j - 0.5) * ch;
    const kind = rc.kinds[k];
    ctx.strokeStyle = "rgba(255,255,255,0.9)"; ctx.lineWidth = 2;
    ctx.fillStyle = kind === "death" ? COLORS.death : COLORS.kill;
    marker(ctx, kind, x, y, 7); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = kind === "death" ? "rgba(251,113,133,0.5)" : "rgba(45,212,191,0.5)";
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(x, y, 13, 0, Math.PI * 2); ctx.stroke();
  });
}

export function drawScene(ctx: CanvasRenderingContext2D, w: number, h: number, s: Scene): void {
  ctx.clearRect(0, 0, w, h);
  drawBackground(ctx, w, h);
  if (s.footprint) drawFootprint(ctx, s.footprint, w, h);
  drawHeat(ctx, s.heat, w, h);
  drawHotspots(ctx, s.hotspots, w, h);
  drawPoints(ctx, s.rounds, s.selected, w, h);
}
