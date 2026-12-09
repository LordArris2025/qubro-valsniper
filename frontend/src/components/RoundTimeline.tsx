import { useEffect, useRef } from "react";
import type { RoundCard } from "../api";

interface Props {
  rounds: RoundCard[]; selected: number | null; onSelect: (i: number | null) => void;
}

const dash = <span>—</span>;

export function RoundTimeline({ rounds, selected, onSelect }: Props) {
  const root = useRef<HTMLElement>(null);
  const rc = selected != null ? rounds[selected] : null;

  useEffect(() => {
    root.current?.querySelector<HTMLElement>('[aria-pressed="true"]')?.scrollIntoView({ block: "nearest" });
  }, [selected]);

  const step = (d: number) => {
    if (!rounds.length) return;
    onSelect(selected == null ? (d > 0 ? 0 : rounds.length - 1) : Math.min(rounds.length - 1, Math.max(0, selected + d)));
  };

  return (
    <section
      className="panel timeline" aria-label="Operator rounds" ref={root} tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
        if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
        if (e.key === "Escape") onSelect(null);
      }}
    >
      <div className="tl-head">
        <span className="panel-h">Operator rounds ({rounds.length})</span>
        <span className="spacer" />
        <span className="sr-only">Use the left and right arrow keys to move between rounds.</span>
        <button className="btn" onClick={() => step(-1)} disabled={selected === 0} aria-label="Previous round">‹</button>
        <button className="btn" onClick={() => step(1)} disabled={selected === rounds.length - 1} aria-label="Next round">›</button>
      </div>
      <div className="tl-grid" role="group" aria-label="Rounds, teal = opening kill, rose = opening death, faded = round lost">
        {rounds.map((r, i) => (
          <button
            key={`${r.series_id}-${r.game_number}-${r.round_number}`}
            className={`rb ${r.duel === "opening kill" ? "kill" : r.duel === "opening death" ? "death" : ""} ${r.won === false ? "lost" : ""}`}
            aria-pressed={i === selected} onClick={() => onSelect(i === selected ? null : i)}
            title={`Series ${r.series_id}, game ${r.game_number}, round ${r.round_number}${r.duel ? `: ${r.duel}` : ""}`}
            aria-label={`Series ${r.series_id} game ${r.game_number} round ${r.round_number}${r.duel ? `, ${r.duel}` : ""}`}
            data-testid="round-marker"
          />
        ))}
      </div>
      <div className="detail" data-testid="round-detail">
        {rc ? (
          <>
            <div><span>Series / game / round</span><b>{rc.series_id} / {rc.game_number} / {rc.round_number}</b></div>
            <div><span>Side · Operator</span><b>{rc.side ?? "?"} · {rc.origin?.replaceAll("_", " ") ?? dash}</b></div>
            <div><span>First Operator contact</span><b>{rc.first_contact_s != null ? `${rc.first_contact_s.toFixed(1)} s` : dash}</b></div>
            <div><span>Result</span><b>{rc.duel ?? "no opening duel"} · {rc.won == null ? "?" : rc.won ? "round won" : "round lost"}{rc.planted ? " · spike planted" : ""}</b></div>
          </>
        ) : (
          <div style={{ gridColumn: "1 / -1", color: "var(--dim)" }}>Select a round (or cited round) to highlight its positions on the map.</div>
        )}
      </div>
    </section>
  );
}
