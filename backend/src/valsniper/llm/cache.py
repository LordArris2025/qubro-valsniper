"""SQLite cache of briefs, keyed by (player, map, side, dataset hash, prompt version).

It stores the input payload next to the brief so a demo can show a full dossier with no GRID
data and no database. BLUEPRINT 4.3 keys by (player_id, map_name, dataset_hash); the side is part
of the key here because every metric is split by side.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from valsniper.llm.schema import PROMPT_VERSION, CoachingBrief, DossierInput

DDL = """
CREATE TABLE IF NOT EXISTS briefs (
  player_id TEXT NOT NULL, map_name TEXT NOT NULL, side TEXT NOT NULL,
  dataset_hash TEXT NOT NULL, prompt_version TEXT NOT NULL,
  payload_json TEXT NOT NULL, brief_json TEXT NOT NULL, source TEXT NOT NULL,
  model TEXT, PRIMARY KEY (player_id, map_name, side, dataset_hash, prompt_version))
"""


@dataclass
class StoredBrief:
    """A cache row."""

    payload: DossierInput
    brief: CoachingBrief
    source: str
    model: str | None


class BriefCache:
    """Small SQLite wrapper; the file and its folder are created on first use."""

    def __init__(self, path: str | Path, readonly: bool = False) -> None:
        self.path = Path(path)
        self.readonly = readonly
        if readonly:
            return  # a committed fixture file: never created, never written
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._con() as con:
            con.execute(DDL)

    def _con(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def get(self, p: DossierInput) -> StoredBrief | None:
        """The stored brief for this exact payload content, or None."""
        with self._con() as con:
            row = con.execute(
                "SELECT payload_json, brief_json, source, model FROM briefs WHERE player_id=? "
                "AND map_name=? AND side=? AND dataset_hash=? AND prompt_version=?",
                (p.player_id, p.map_name, p.side, p.dataset_hash, PROMPT_VERSION),
            ).fetchone()
        if row is None:
            return None
        return StoredBrief(
            DossierInput.model_validate_json(row[0]),
            CoachingBrief.model_validate_json(row[1]),
            row[2],
            row[3],
        )

    def put(
        self, p: DossierInput, brief: CoachingBrief, source: str, model: str | None = None
    ) -> None:
        """Insert or replace the brief for this payload (a no-op on a read-only cache)."""
        if self.readonly:
            return
        with self._con() as con:
            con.execute(
                "INSERT OR REPLACE INTO briefs VALUES (?,?,?,?,?,?,?,?,?)",
                (p.player_id, p.map_name, p.side, p.dataset_hash, PROMPT_VERSION,
                 p.model_dump_json(), brief.model_dump_json(), source, model),
            )  # fmt: skip

    def list_all(self) -> list[StoredBrief]:
        """Every stored dossier (used by the offline demo to list players)."""
        with self._con() as con:
            rows = con.execute(
                "SELECT payload_json, brief_json, source, model FROM briefs "
                "WHERE prompt_version = ? ORDER BY player_id, map_name, side",
                (PROMPT_VERSION,),
            ).fetchall()
        return [
            StoredBrief(
                DossierInput.model_validate_json(r[0]),
                CoachingBrief.model_validate_json(r[1]),
                r[2],
                r[3],
            )
            for r in rows
        ]
