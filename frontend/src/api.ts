// Typed client for the FastAPI service. All numbers come from the server (Python/DuckDB).
export type Side = "both" | "attacker" | "defender";
export type Level = "high" | "medium" | "low";

export interface Team { team_id: string; name: string | null; players: number }
export interface Player {
  player_id: string; name: string | null; team_id: string | null;
  team_name: string | null; operator_rounds: number;
}
export interface MapInfo { map: string; attacker: number; defender: number }
export interface Cell { i: number; j: number; v: number }
export interface EvidenceRef { series_id: string; game_number: number; round_number: number }

export interface RoundCard extends EvidenceRef {
  side: string | null; origin: string | null; held_at_buy_end: boolean | null;
  op_kills: number; op_damage_events: number; first_contact_s: number | null;
  duel: "opening kill" | "opening death" | null; won: boolean | null; planted: boolean;
  points: Cell[]; kinds: string[];
}
export interface Metric {
  name: "OPR" | "OPI" | "AC" | "UDV" | "RPA"; value: number | null; n: number; confidence: Level;
  evidence: EvidenceRef[]; details: Record<string, number | string | boolean | null>;
}
export interface Hotspot { cell: [number, number]; x: number; y: number; count: number; share: number; evidence: EvidenceRef[] }
export interface Payload {
  player_id: string; map_name: string; side: Side; operator_rounds: number; confidence: Level;
  metrics: Metric[]; hotspots: Hotspot[]; timing_window_sec: number | null; timing_n: number;
}
export interface Profile { player: Player; payload: Payload; heat: Cell[]; rounds: RoundCard[] }
export interface Brief {
  tendency_headline: string; map_hotspots: { x: number; y: number; label: string; evidence: EvidenceRef[] }[];
  timing_window_sec: number | null; counter_utility_plan: string[]; confidence_level: Level;
  cited_rounds: EvidenceRef[]; caveats: string[];
}
export interface BriefOut {
  brief: Brief; source: "cache" | "live" | "template"; model: string | null;
  origin: "live" | "template" | null; warnings: string[];
}
export interface Dossier { profile: Profile; brief: BriefOut }
export interface Footprint { map: string; grid: number; aspect: number; cells: Cell[] }
export interface Status { mode: "live" | "fixtures"; llm: string; players: number; note: string }

async function get<T>(path: string, params: Record<string, string> = {}): Promise<T> {
  const qs = new URLSearchParams(params).toString();
  const res = await fetch(`/api/${path}${qs ? `?${qs}` : ""}`);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return (await res.json()) as T;
}

export const api = {
  status: () => get<Status>("status"),
  teams: () => get<Team[]>("teams"),
  players: (team?: string) => get<Player[]>("players", team ? { team } : {}),
  maps: (player: string) => get<MapInfo[]>("maps", { player }),
  footprint: (map: string) => get<Footprint>("footprint", { map }),
  dossier: (player_id: string, map: string, side: Side) => get<Dossier>("dossier", { player_id, map, side }),
  briefingUrl: (player_id: string, map: string, side: Side) =>
    `/api/briefing?${new URLSearchParams({ player_id, map, side }).toString()}`,
};
