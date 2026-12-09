import type { Metric } from "../api";
import { numberDetail, pct, signed } from "../lib/format";
import { ConfBadge } from "./ConfBadge";

interface Def { name: Metric["name"]; title: string; estimate?: boolean }
const DEFS: Def[] = [
  { name: "OPR", title: "Op presence", estimate: true },
  { name: "OPI", title: "Opening pick" },
  { name: "AC", title: "Anchor spots" },
  { name: "UDV", title: "Utility link", estimate: true },
  { name: "RPA", title: "Re-peek" },
];

function cardBody(m: Metric): { value: string; sub: string; bar: React.ReactNode } {
  const d = (k: string) => numberDetail(m, k);
  switch (m.name) {
    case "OPR":
      return {
        value: pct(m.value),
        sub: `${d("operator_rounds") ?? m.n} of ${d("eligible_rounds") ?? "?"} eligible rounds with an Operator`,
        bar: <div className="bar"><i style={{ width: `${(m.value ?? 0) * 100}%` }} /></div>,
      };
    case "OPI": {
      const v = m.value ?? 0;
      const w = Math.abs(v) * 50;
      return {
        value: signed(m.value),
        sub: `${d("op_first_kills") ?? 0} won, ${d("op_first_deaths") ?? 0} lost over ${d("opening_duel_rounds") ?? 0} opening duels (${pct(d("opening_duel_rate"))} of rounds)`,
        bar: (
          <div className="bar centered" aria-hidden="true">
            <i style={{ left: v >= 0 ? "50%" : `${50 - w}%`, width: `${w}%`, background: v >= 0 ? "var(--accent)" : "var(--rose)" }} />
            <u style={{ left: "50%" }} />
          </div>
        ),
      };
    }
    case "AC": {
      const base = d("map_baseline");
      const exc = d("excess_over_baseline");
      return {
        value: pct(m.value),
        sub: `Top 3 cells; map norm ${pct(base)}${exc != null ? ` (${exc >= 0 ? "+" : ""}${Math.round(exc * 100)} pts)` : ""}`,
        bar: (
          <div className="bar" aria-hidden="true">
            <i style={{ width: `${(m.value ?? 0) * 100}%` }} />
            {base != null && <u style={{ left: `${base * 100}%` }} title="Map norm" />}
          </div>
        ),
      };
    }
    case "UDV":
      return {
        value: pct(m.value),
        sub: `${d("operator_deaths") ?? m.n} Operator deaths; flash ${pct(d("flash"))}, smoke ${pct(d("smoke"))}`,
        bar: <div className="bar"><i style={{ width: `${(m.value ?? 0) * 100}%` }} /></div>,
      };
    case "RPA":
      return {
        value: pct(m.value),
        sub: `${d("re_peeks") ?? 0} of ${d("operator_duels") ?? m.n} duels followed by a second engagement`,
        bar: <div className="bar"><i style={{ width: `${(m.value ?? 0) * 100}%` }} /></div>,
      };
  }
}

export function MetricCards({ metrics }: { metrics: Metric[] }) {
  return (
    <section className="panel" aria-label="Metrics">
      <div className="metrics">
        {DEFS.map((def) => {
          const m = metrics.find((x) => x.name === def.name);
          if (!m) return null;
          const b = cardBody(m);
          return (
            <article className="mc" key={def.name} data-testid={`metric-${def.name}`}>
              <div className="top">
                <span className="nm">{def.title}</span>
                {def.estimate && <span className="est" title="Estimate: GRID has no purchase or blind events">estimate</span>}
              </div>
              <div className="val">{m.value == null ? "n/a" : b.value}</div>
              {b.bar}
              <div className="sub">{m.value == null ? "Not enough data for this metric." : b.sub}</div>
              <div className="foot">
                <span>n = {m.n}</span>
                <ConfBadge level={m.confidence} n={m.n} />
              </div>
            </article>
          );
        })}
        <div className="legend-note">
          Computed from GRID events by code, never by the AI. <b>Estimate</b>: GRID has no purchase or blind events. Anchor is shown against the map norm.
        </div>
      </div>
    </section>
  );
}
