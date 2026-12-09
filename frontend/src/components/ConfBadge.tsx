import type { Level } from "../api";
import { levelLabel } from "../lib/format";

/** Confidence as text plus a 3-bar glyph, so it never relies on colour alone. */
export function ConfBadge({ level, n }: { level: Level; n?: number }) {
  return (
    <span className={`conf ${level}`} title={`${levelLabel[level]} confidence${n != null ? `, n = ${n}` : ""}`}>
      <span className="d" aria-hidden="true"><i /><i /><i /></span>
      {levelLabel[level]}
    </span>
  );
}
