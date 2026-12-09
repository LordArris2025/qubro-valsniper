import { describe, expect, it } from "vitest";
import type { Footprint, Hotspot, RoundCard } from "../../src/api";
import { HEAT_GRID, cellAt, drawScene, px, py, type Scene } from "../../src/lib/draw";

interface Call {
  name: string;
  args: unknown[];
  fillStyle: unknown;
  strokeStyle: unknown;
  lineWidth: unknown;
  composite: unknown;
}

/** A fake 2D context: records every method call together with the style state at that moment. */
function fakeContext(): { ctx: CanvasRenderingContext2D; calls: Call[] } {
  const calls: Call[] = [];
  const state: Record<string, unknown> = {};
  const target = {};
  const ctx = new Proxy(target, {
    get(_t, prop: string) {
      if (prop in state) return state[prop];
      return (...args: unknown[]) => {
        calls.push({
          name: prop,
          args,
          fillStyle: state.fillStyle,
          strokeStyle: state.strokeStyle,
          lineWidth: state.lineWidth,
          composite: state.globalCompositeOperation,
        });
        if (prop === "createLinearGradient" || prop === "createRadialGradient") {
          return { addColorStop: () => undefined };
        }
        return undefined;
      };
    },
    set(_t, prop: string, value: unknown) {
      state[prop] = value;
      return true;
    },
  }) as unknown as CanvasRenderingContext2D;
  return { ctx, calls };
}

const W = 640;
const H = 320;

const round = (points: { i: number; j: number }[], kinds: string[]): RoundCard => ({
  series_id: "S1", game_number: 1, round_number: 1, side: "attacker", origin: null,
  held_at_buy_end: null, op_kills: 0, op_damage_events: 0, first_contact_s: null,
  duel: null, won: null, planted: false,
  points: points.map((p) => ({ ...p, v: 1 })), kinds,
});

const footprint: Footprint = {
  map: "lotus", grid: 4, aspect: 1,
  cells: [{ i: 0, j: 0, v: 0 }, { i: 3, j: 3, v: 1 }],
};
const spots: Hotspot[] = [
  { cell: [5, 5], x: 0.25, y: 0.75, count: 3, share: 0.5, evidence: [] },
  { cell: [20, 10], x: 0.5, y: 0.25, count: 2, share: 0.3, evidence: [] },
];
const empty: Scene = { footprint: null, heat: [], hotspots: [], rounds: [], selected: null };

describe("cellAt", () => {
  it("maps the four corners (y is up: the top of the canvas is the highest row)", () => {
    expect(cellAt(0, H, W, H)).toEqual({ i: 0, j: 0 }); // bottom-left
    expect(cellAt(0, 0, W, H)).toEqual({ i: 0, j: HEAT_GRID - 1 }); // top-left
    expect(cellAt(W, H, W, H)).toEqual({ i: HEAT_GRID - 1, j: 0 }); // bottom-right
    expect(cellAt(W, 0, W, H)).toEqual({ i: HEAT_GRID - 1, j: HEAT_GRID - 1 }); // top-right
  });

  it("clamps the far edges (x = width, y = height) into the last cell instead of overflowing", () => {
    expect(cellAt(W, H / 2, W, H)?.i).toBe(HEAT_GRID - 1);
    expect(cellAt(W / 2, H, W, H)?.j).toBe(0);
    expect(cellAt(W / 2, 0, W, H)?.j).toBe(HEAT_GRID - 1);
  });

  it("returns null outside the map", () => {
    expect(cellAt(-0.01, 10, W, H)).toBeNull();
    expect(cellAt(10, -0.01, W, H)).toBeNull();
    expect(cellAt(W + 0.01, 10, W, H)).toBeNull();
    expect(cellAt(10, H + 0.01, W, H)).toBeNull();
  });

  it("orients rows upward and finds interior cells", () => {
    const top = cellAt(W / 2, 1, W, H)!;
    const bottom = cellAt(W / 2, H - 1, W, H)!;
    expect(top.j).toBeGreaterThan(bottom.j);
    expect(top.j).toBe(HEAT_GRID - 1);
    expect(bottom.j).toBe(0);
    // centre of cell (i=10, j=20): x = (10.5/32) W, y = (1 - 20.5/32) H
    expect(cellAt((10.5 / HEAT_GRID) * W, (1 - 20.5 / HEAT_GRID) * H, W, H)).toEqual({ i: 10, j: 20 });
  });

  it("converts unit coordinates with px/py (v up)", () => {
    expect(px(0.25, W)).toBe(160);
    expect(py(1, H)).toBe(0);
    expect(py(0, H)).toBe(H);
  });
});

describe("drawScene", () => {
  it("clears the canvas first", () => {
    const { ctx, calls } = fakeContext();
    drawScene(ctx, W, H, empty);
    expect(calls[0].name).toBe("clearRect");
    expect(calls[0].args).toEqual([0, 0, W, H]);
  });

  it("runs without error and draws no overlays when there is no footprint and no heat", () => {
    const { ctx, calls } = fakeContext();
    expect(() => drawScene(ctx, W, H, empty)).not.toThrow();
    expect(calls.some((c) => c.name === "createRadialGradient")).toBe(false);
    expect(calls.some((c) => typeof c.fillStyle === "string" && c.fillStyle.startsWith("rgba(110,140,185"))).toBe(false);
    expect(calls.some((c) => c.name === "arc")).toBe(false);
  });

  it("draws one footprint cell per cell, flipped to canvas coordinates", () => {
    const { ctx, calls } = fakeContext();
    drawScene(ctx, W, H, { ...empty, footprint });
    const cells = calls.filter((c) => c.name === "fillRect" && String(c.fillStyle).startsWith("rgba(110,140,185"));
    expect(cells).toHaveLength(footprint.cells.length);
    const cw = W / 4, ch = H / 4;
    // cell (0,0) is bottom-left on screen, cell (3,3) is top-right
    expect(cells[0].args[0]).toBe(0);
    expect(cells[0].args[1]).toBe(3 * ch);
    expect(cells[1].args[0]).toBe(3 * cw);
    expect(cells[1].args[1]).toBe(0);
    // a denser cell is more opaque
    const alpha = (c: Call) => Number(/,([\d.]+)\)$/.exec(String(c.fillStyle))![1]);
    expect(alpha(cells[1])).toBeGreaterThan(alpha(cells[0]));
  });

  it("draws one additive heat blob per heat cell and restores the compositing mode", () => {
    const { ctx, calls } = fakeContext();
    const heat = [{ i: 0, j: 0, v: 1 }, { i: 10, j: 12, v: 4 }, { i: 31, j: 31, v: 2 }];
    drawScene(ctx, W, H, { ...empty, heat });
    const blobs = calls.filter((c) => c.name === "createRadialGradient");
    expect(blobs).toHaveLength(heat.length);
    expect(blobs.every((c) => c.composite === "lighter")).toBe(true);
    const cw = W / HEAT_GRID, ch = H / HEAT_GRID;
    // cell (10, 12): centre x = 10.5 cw, centre y = (32 - 12 - 0.5) ch
    expect(blobs[1].args[0]).toBeCloseTo(10.5 * cw);
    expect(blobs[1].args[1]).toBeCloseTo(19.5 * ch);
    expect(calls.filter((c) => c.name === "fillRect").at(-1)?.composite).toBe("lighter");
  });

  it("draws a dashed anchor ring at each hotspot", () => {
    const { ctx, calls } = fakeContext();
    drawScene(ctx, W, H, { ...empty, hotspots: spots });
    const dashed = calls
      .map((c, idx) => ({ c, idx }))
      .filter(({ c }) => c.name === "setLineDash" && (c.args[0] as number[]).length === 2);
    expect(dashed).toHaveLength(spots.length);
    const r = Math.min(W, H) / 12 / 2 + 3;
    spots.forEach((s, k) => {
      const ring = calls[dashed[k].idx + 2]; // setLineDash, beginPath, arc
      expect(ring.name).toBe("arc");
      expect(ring.args[0]).toBeCloseTo(px(s.x, W));
      expect(ring.args[1]).toBeCloseTo(py(s.y, H));
      expect(ring.args[2]).toBeCloseTo(r);
    });
    const labels = calls.filter((c) => c.name === "fillText").map((c) => c.args[0]);
    expect(labels).toEqual(["1", "2"]);
  });

  it("draws the selected round's points last, highlighted", () => {
    const { ctx, calls } = fakeContext();
    const rounds = [
      round([{ i: 1, j: 1 }, { i: 2, j: 2 }], ["kill", "death"]),
      round([{ i: 8, j: 9 }, { i: 20, j: 21 }], ["kill", "death"]),
      round([{ i: 30, j: 3 }], ["kill"]),
    ];
    drawScene(ctx, W, H, { footprint, heat: [{ i: 3, j: 3, v: 2 }], hotspots: spots, rounds, selected: 1 });

    const dim = (c: Call) => c.name === "fill" && String(c.fillStyle).endsWith("0.55)");
    const bright = (c: Call) => c.name === "fill" && (c.fillStyle === "#2dd4bf" || c.fillStyle === "#fb7185");
    const dimIdx = calls.flatMap((c, k) => (dim(c) ? [k] : []));
    const brightIdx = calls.flatMap((c, k) => (bright(c) ? [k] : []));

    expect(dimIdx).toHaveLength(3); // the two other rounds: 2 + 1 points
    expect(brightIdx).toHaveLength(2); // the selected round's two points
    expect(Math.min(...brightIdx)).toBeGreaterThan(Math.max(...dimIdx));

    // highlighted points are outlined in white and everything after the first one is part of the selection
    const firstBright = Math.min(...brightIdx);
    expect(calls[firstBright].strokeStyle).toBe("rgba(255,255,255,0.9)");
    expect(brightIdx.map((k) => calls[k].fillStyle)).toEqual(["#2dd4bf", "#fb7185"]);
    expect(calls.slice(firstBright).some((c) => c.name === "fillRect")).toBe(false);
    // the two selected points sit at their cell centres: kill = circle (arc), death = diamond (moveTo)
    const cw = W / HEAT_GRID, ch = H / HEAT_GRID;
    const killArc = calls.slice(firstBright - 1, firstBright).find((c) => c.name === "arc")!;
    expect(killArc.args.slice(0, 3)).toEqual([8.5 * cw, (HEAT_GRID - 9 - 0.5) * ch, 7]);
  });

  it("draws no highlight when nothing is selected, or the selection is out of range", () => {
    const rounds = [round([{ i: 1, j: 1 }], ["kill"])];
    for (const selected of [null, 5]) {
      const { ctx, calls } = fakeContext();
      drawScene(ctx, W, H, { ...empty, rounds, selected });
      expect(calls.some((c) => c.strokeStyle === "rgba(255,255,255,0.9)")).toBe(false);
      expect(calls.filter((c) => c.name === "fill")).toHaveLength(1); // only the dim point of the single round
    }
  });
});
