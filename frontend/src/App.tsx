import { useEffect, useState } from "react";
import { api, type EvidenceRef, type Footprint, type Side } from "./api";
import { BriefCard } from "./components/BriefCard";
import { MetricCards } from "./components/MetricCards";
import { Minimap } from "./components/Minimap";
import { RoundTimeline } from "./components/RoundTimeline";
import { Selector } from "./components/Selector";
import { TopBar } from "./components/TopBar";
import { refKey } from "./lib/format";
import { useAsync } from "./lib/useAsync";

function Placeholder({ title, message, busy }: { title: string; message?: string; busy?: boolean }) {
  return (
    <section className="panel" style={{ flex: 1, display: "flex", flexDirection: "column" }} aria-busy={busy} aria-label={title}>
      <div className="state">
        {busy ? <div className="skeleton" style={{ width: "70%", height: 14 }} /> : null}
        {busy ? <div className="skeleton" style={{ width: "50%", height: 14 }} /> : null}
        <div>{message ?? (busy ? "Loading…" : "")}</div>
      </div>
    </section>
  );
}

export default function App() {
  const status = useAsync(() => api.status(), "status");
  const teams = useAsync(() => api.teams(), "teams");
  const [team, setTeam] = useState("");
  const players = useAsync(() => api.players(team || undefined), `players:${team}`);
  const [playerId, setPlayerId] = useState<string | null>(null);
  const [map, setMap] = useState<string | null>(null);
  const [side, setSide] = useState<Side>("both");
  const [selected, setSelected] = useState<number | null>(null);

  const playerList = players.status === "ok" ? players.data : [];
  useEffect(() => {
    if (players.status !== "ok") return;
    if (!playerId || !players.data.some((p) => p.player_id === playerId)) setPlayerId(players.data[0]?.player_id ?? null);
  }, [players, playerId]);

  const maps = useAsync(playerId ? () => api.maps(playerId) : null, `maps:${playerId}`);
  const mapList = maps.status === "ok" ? maps.data : [];
  useEffect(() => {
    if (maps.status !== "ok") return;
    if (!map || !maps.data.some((m) => m.map === map)) setMap(maps.data[0]?.map ?? null);
  }, [maps, map]);

  const ready = playerId && map && maps.status === "ok" && maps.data.some((m) => m.map === map);
  const dossier = useAsync(ready ? () => api.dossier(playerId, map, side) : null, `d:${playerId}:${map}:${side}`);
  const footprint = useAsync<Footprint | null>(map ? () => api.footprint(map).catch(() => null) : null, `f:${map}`);

  useEffect(() => setSelected(null), [playerId, map, side]);

  const onCite = (ref: EvidenceRef) => {
    if (dossier.status !== "ok") return;
    const i = dossier.data.profile.rounds.findIndex((r) => refKey(r) === refKey(ref));
    if (i >= 0) setSelected(i);
  };

  const dossierOk = ready && dossier.status === "ok" ? dossier.data : null;
  const empty = players.status === "ok" && players.data.length === 0;

  return (
    <div className="app">
      <TopBar status={status.status === "ok" ? status.data : null} />
      <main className="layout">
        <div className="col">
          <Selector
            teams={teams.status === "ok" ? teams.data : []} team={team}
            onTeam={(t) => { setTeam(t); setPlayerId(null); setMap(null); }}
            players={playerList} playerId={playerId} onPlayer={(id) => { setPlayerId(id); setMap(null); }}
            maps={mapList} map={map} onMap={setMap} side={side} onSide={setSide}
          />
        </div>
        {empty ? (
          <div className="col" style={{ gridColumn: "2 / span 2" }}>
            <Placeholder title="No data" message="No Operator data found. Run the ingestion, or restore fixtures/llm_cache/demo.sqlite." />
          </div>
        ) : dossier.status === "error" ? (
          <div className="col" style={{ gridColumn: "2 / span 2" }}>
            <Placeholder title="Error" message={`Could not load this dossier (${dossier.message}). Try another player, map or side.`} />
          </div>
        ) : !dossierOk ? (
          <>
            <div className="col"><Placeholder title="Minimap" busy /></div>
            <div className="col"><Placeholder title="Metrics" busy /></div>
          </>
        ) : (
          <>
            <div className="col">
              <Minimap profile={dossierOk.profile} payload={dossierOk.profile.payload}
                footprint={footprint.status === "ok" ? footprint.data : null} selected={selected} />
              <RoundTimeline rounds={dossierOk.profile.rounds} selected={selected} onSelect={setSelected} />
            </div>
            <div className="col">
              <MetricCards metrics={dossierOk.profile.payload.metrics} />
              <BriefCard out={dossierOk.brief} profile={dossierOk.profile} side={side}
                selectedRef={selected != null ? refKey(dossierOk.profile.rounds[selected]) : null} onCite={onCite} />
            </div>
          </>
        )}
      </main>
    </div>
  );
}
