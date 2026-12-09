import { useEffect, useMemo, useRef, useState } from "react";
import type { Footprint, Payload, Profile } from "../api";
import { cellAt, drawScene } from "../lib/draw";
import { playerLabel, titleCase } from "../lib/format";

interface Props {
  profile: Profile; payload: Payload; footprint: Footprint | null; selected: number | null;
}

export function Minimap({ profile, payload, footprint, selected }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [size, setSize] = useState({ w: 480, h: 480 });
  const [tip, setTip] = useState<{ x: number; y: number; text: string } | null>(null);
  const aspect = footprint?.aspect ?? 1;

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const fit = () => {
      const availW = Math.max(200, el.clientWidth - 28), availH = Math.max(200, el.clientHeight - 20);
      const w = Math.min(availW, availH * aspect);
      setSize({ w: Math.floor(w), h: Math.floor(w / aspect) });
    };
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(el);
    return () => ro.disconnect();
  }, [aspect]);

  useEffect(() => {
    const c = canvas.current;
    if (!c) return;
    const dpr = window.devicePixelRatio || 1;
    c.width = Math.floor(size.w * dpr);
    c.height = Math.floor(size.h * dpr);
    const ctx = c.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    drawScene(ctx, size.w, size.h, {
      footprint, heat: profile.heat, hotspots: payload.hotspots, rounds: profile.rounds, selected,
    });
  }, [size, footprint, profile, payload, selected]);

  const heatMap = useMemo(() => new Map(profile.heat.map((c) => [`${c.i},${c.j}`, c.v])), [profile.heat]);

  const onMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const cell = cellAt(e.clientX - r.left, e.clientY - r.top, r.width, r.height);
    const n = cell ? heatMap.get(`${cell.i},${cell.j}`) : undefined;
    setTip(n ? { x: e.clientX - r.left, y: e.clientY - r.top, text: `${n} Operator ${n === 1 ? "position" : "positions"} here` } : null);
  };

  const spots = payload.hotspots.map((h, k) => `${k + 1}: cell ${h.cell[0]},${h.cell[1]}, ${Math.round(h.share * 100)}% of positions`).join("; ");
  return (
    <section className="panel mapwrap" aria-label="Minimap">
      <div className="maphead">
        <h1>{titleCase(payload.map_name)}</h1>
        <span className="sub">{playerLabel(profile.player)} · {payload.side === "both" ? "both sides" : payload.side}</span>
      </div>
      <div className="canvasbox" ref={box}>
        <canvas
          ref={canvas} className="minimap" style={{ width: size.w, height: size.h }}
          role="img" aria-label={`Operator positions on ${payload.map_name}. Top anchor cells: ${spots || "none"}`}
          onMouseMove={onMove} onMouseLeave={() => setTip(null)} data-testid="minimap"
        />
        {tip && <div className="tip" style={{ left: tip.x + (box.current ? (box.current.clientWidth - size.w) / 2 : 0), top: tip.y }}>{tip.text}</div>}
      </div>
      <div className="legend" aria-hidden="true">
        <span><i className="heat" />Operator positions (kills and deaths)</span>
        <span><i className="ring" />Top 3 anchor cells</span>
        <span><i style={{ background: "var(--accent)" }} />Operator kill</span>
        <span><i className="death" />Death while holding one</span>
        <span>Outline: where fights happen on this map</span>
      </div>
    </section>
  );
}
