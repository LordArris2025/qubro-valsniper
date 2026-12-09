import type { Level, Metric } from "../api";

export const pct = (v: number | null | undefined, digits = 0): string =>
  v == null ? "n/a" : `${(v * 100).toFixed(digits)}%`;

export const signed = (v: number | null | undefined, digits = 2): string =>
  v == null ? "n/a" : `${v > 0 ? "+" : ""}${v.toFixed(digits)}`;

export const titleCase = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);

export const levelLabel: Record<Level, string> = { high: "High", medium: "Medium", low: "Low" };

export function numberDetail(m: Metric, key: string): number | null {
  const v = m.details[key];
  return typeof v === "number" ? v : null;
}

export function refKey(r: { series_id: string; game_number: number; round_number: number }): string {
  return `${r.series_id}/${r.game_number}/${r.round_number}`;
}

/** Player label: the nickname in live mode, the id in the committed demo. */
export function playerLabel(p: { player_id: string; name: string | null }): string {
  return p.name ?? `Player ${p.player_id}`;
}
