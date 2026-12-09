import type { BriefOut, EvidenceRef, Profile, Side } from "../api";
import { api } from "../api";
import { refKey } from "../lib/format";
import { ConfBadge } from "./ConfBadge";

interface Props {
  out: BriefOut; profile: Profile; side: Side; selectedRef: string | null; onCite: (ref: EvidenceRef) => void;
}

/** Label by how the text was first made, so a cached template is never shown as AI. */
function sourceOf(out: BriefOut): { label: string; cls: string; hint: string } {
  const made = out.origin ?? (out.source === "cache" ? null : out.source);
  if (made === "live") return { label: out.source === "cache" ? "AI-written · cached" : "AI-written", cls: "ai", hint: out.model ?? "Muse Spark" };
  if (made === "template") return { label: "Template · no AI", cls: "demo", hint: "Deterministic text built from the metrics" };
  return { label: "Cached brief", cls: "", hint: "Stored earlier" };
}

export function BriefCard({ out, profile, side, selectedRef, onCite }: Props) {
  const b = out.brief;
  const src = sourceOf(out);
  const known = new Set(profile.rounds.map(refKey));
  return (
    <section className="panel brief" aria-label="Counter-play brief">
      <div className="panel-pad row" style={{ paddingBottom: 6 }}>
        <span className="panel-h">Counter-play brief</span>
        <span className="spacer" />
        <span className={`pill ${src.cls}`} data-testid="brief-source" title={src.hint}>{src.label}</span>
        <ConfBadge level={b.confidence_level} n={profile.payload.operator_rounds} />
      </div>
      <div className="brief-body">
        <h3 data-testid="brief-headline">{b.tendency_headline}</h3>
        {b.counter_utility_plan.length > 0 && (
          <>
            <h4>Plan</h4>
            <ul>{b.counter_utility_plan.map((t, i) => <li key={i}>{t}</li>)}</ul>
          </>
        )}
        {b.caveats.length > 0 && (
          <>
            <h4>Caveats</h4>
            <ul className="cav">{b.caveats.map((t, i) => <li key={i}>{t}</li>)}</ul>
          </>
        )}
        {b.map_hotspots.length > 0 && (
          <>
            <h4>Anchor cells on the map</h4>
            <ul>{b.map_hotspots.map((h, i) => <li key={i}>{h.label}</li>)}</ul>
          </>
        )}
        {out.warnings.length > 0 && <p className="warn" role="status">Note: {out.warnings.join(" · ")}</p>}
        <h4>Evidence cited ({b.cited_rounds.length})</h4>
        <div className="refs">
          {b.cited_rounds.map((r) => {
            const k = refKey(r);
            return (
              <button key={k} className={`ref ${k === selectedRef ? "active" : ""}`} disabled={!known.has(k)}
                onClick={() => onCite(r)} title="Show this round on the map">{k}</button>
            );
          })}
          {b.cited_rounds.length === 0 && <span style={{ color: "var(--dim)", fontSize: 12 }}>No rounds cited.</span>}
        </div>
      </div>
      <div className="panel-pad row" style={{ borderTop: "1px solid var(--line)" }}>
        <span style={{ fontSize: 11, color: "var(--dim)", flex: 1 }}>
          Numbers are computed by code, never by the AI, and the text may cite only rounds in its input. Estimate: GRID has no purchase or blind events.
        </span>
        <a className="btn primary" href={api.briefingUrl(profile.player.player_id, profile.payload.map_name, side)}
          target="_blank" rel="noreferrer" data-testid="export">Export briefing</a>
      </div>
    </section>
  );
}
