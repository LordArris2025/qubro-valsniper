import type { MapInfo, Player, Side, Team } from "../api";
import { playerLabel, titleCase } from "../lib/format";

interface Props {
  teams: Team[]; team: string; onTeam: (t: string) => void;
  players: Player[]; playerId: string | null; onPlayer: (id: string) => void;
  maps: MapInfo[]; map: string | null; onMap: (m: string) => void;
  side: Side; onSide: (s: Side) => void;
}

const SIDES: { id: Side; label: string }[] = [
  { id: "both", label: "Both" },
  { id: "attacker", label: "Attack" },
  { id: "defender", label: "Defence" },
];

export function Selector(p: Props) {
  return (
    <section className="panel selector panel-pad" aria-label="Selection">
      <div className="field">
        <label className="panel-h" htmlFor="team">Team</label>
        <select id="team" value={p.team} onChange={(e) => p.onTeam(e.target.value)}>
          <option value="">All teams</option>
          {p.teams.map((t) => (
            <option key={t.team_id} value={t.team_id}>{t.name ?? `Team ${t.team_id}`} ({t.players})</option>
          ))}
        </select>
      </div>
      <div className="panel-h" style={{ marginBottom: 6 }}>Operator player</div>
      <div className="players" role="list" aria-label="Players">
        {p.players.length === 0 && <div className="state">No players with Operator rounds.</div>}
        {p.players.map((pl) => (
          <button
            key={pl.player_id} role="listitem" className="player" aria-pressed={pl.player_id === p.playerId}
            onClick={() => p.onPlayer(pl.player_id)} data-testid={`player-${pl.player_id}`}
          >
            <span className="nm">{playerLabel(pl)}</span>
            <span className="tm">{pl.team_name ?? "Unknown team"}</span>
            <span className="ct" title="Operator rounds">{pl.operator_rounds}<small>rounds</small></span>
          </button>
        ))}
      </div>
      <div className="field" style={{ marginTop: 12 }}>
        <div className="panel-h">Map</div>
        <div className="chips">
          {p.maps.map((m) => (
            <button key={m.map} className="chip" aria-pressed={m.map === p.map} onClick={() => p.onMap(m.map)}
              data-testid={`map-${m.map}`}>
              {titleCase(m.map)}<small>{m.attacker + m.defender}</small>
            </button>
          ))}
        </div>
      </div>
      <div className="field" style={{ marginBottom: 0 }}>
        <div className="panel-h">Side</div>
        <div className="seg" role="group" aria-label="Side">
          {SIDES.map((s) => (
            <button key={s.id} aria-pressed={p.side === s.id} onClick={() => p.onSide(s.id)} data-testid={`side-${s.id}`}>
              {s.label}
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
