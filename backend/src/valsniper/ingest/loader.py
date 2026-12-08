"""Write extracted series rows to DuckDB and derive Operator ownership per round.

Tables: series, games, players, rounds, round_players, kills, damage, ability_events, casts,
ingest_log, and the derived operator_rounds. The database is derived from licensed GRID data, so
it stays local (``*.duckdb`` is git-ignored).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb

from valsniper.ingest.extract import SeriesRows

DDL = """
CREATE TABLE IF NOT EXISTS series (
  series_id VARCHAR PRIMARY KEY, tournament VARCHAR, format VARCHAR, sessions INTEGER,
  source_file VARCHAR);
CREATE TABLE IF NOT EXISTS games (
  series_id VARCHAR, game_id VARCHAR, session INTEGER, game_number INTEGER, map VARCHAR,
  min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, valid BOOLEAN);
CREATE TABLE IF NOT EXISTS players (
  series_id VARCHAR, game_id VARCHAR, session INTEGER, player_id VARCHAR, name VARCHAR,
  team_id VARCHAR, team_name VARCHAR, character VARCHAR);
CREATE TABLE IF NOT EXISTS rounds (
  series_id VARCHAR, game_id VARCHAR, session INTEGER, game_number INTEGER,
  round_number INTEGER, freeze_start_ms BIGINT, live_start_ms BIGINT, end_ms BIGINT,
  winner_team_id VARCHAR, plant_ms BIGINT);
CREATE TABLE IF NOT EXISTS round_players (
  series_id VARCHAR, game_id VARCHAR, session INTEGER, game_number INTEGER,
  round_number INTEGER, player_id VARCHAR, team_id VARCHAR, side VARCHAR, money INTEGER,
  loadout_value INTEGER, net_worth INTEGER, held_at_buy_end BOOLEAN,
  inventory_known_at_buy_end BOOLEAN, held_at_round_end BOOLEAN, x_buy_end DOUBLE,
  y_buy_end DOUBLE);
CREATE TABLE IF NOT EXISTS kills (
  series_id VARCHAR, game_id VARCHAR, session INTEGER, game_number INTEGER,
  round_number INTEGER, t_ms BIGINT, t_live_s DOUBLE, killer_id VARCHAR, victim_id VARCHAR,
  weapon VARCHAR, killer_side VARCHAR, victim_side VARCHAR, killer_x DOUBLE, killer_y DOUBLE,
  victim_x DOUBLE, victim_y DOUBLE, first_in_round BOOLEAN);
CREATE TABLE IF NOT EXISTS damage (
  series_id VARCHAR, game_id VARCHAR, session INTEGER, game_number INTEGER,
  round_number INTEGER, t_ms BIGINT, t_live_s DOUBLE, attacker_id VARCHAR, victim_id VARCHAR,
  weapon VARCHAR, amount INTEGER, attacker_side VARCHAR, attacker_x DOUBLE, attacker_y DOUBLE,
  victim_x DOUBLE, victim_y DOUBLE);
CREATE TABLE IF NOT EXISTS ability_events (
  series_id VARCHAR, session INTEGER, game_id VARCHAR, round_number INTEGER,
  grid_event_id VARCHAR, t_ms BIGINT, player_id VARCHAR, ability VARCHAR, x DOUBLE, y DOUBLE,
  t_live_s DOUBLE);
CREATE TABLE IF NOT EXISTS casts (
  series_id VARCHAR, game_id VARCHAR, session INTEGER, round_number INTEGER,
  grid_event_id VARCHAR, in_grid BOOLEAN, t_ms BIGINT, player_id VARCHAR, ability VARCHAR,
  slot VARCHAR, quality VARCHAR, x DOUBLE, y DOUBLE, z DOUBLE, view_x DOUBLE, view_y DOUBLE,
  view_z DOUBLE);
CREATE TABLE IF NOT EXISTS ingest_log (
  series_id VARCHAR, source_file VARCHAR, lines BIGINT, envelopes BIGINT, events BIGINT,
  bad_lines BIGINT, read_errors BIGINT, retractions BIGINT, skipped VARCHAR);
"""

SERIES_TABLES = [
    "series", "games", "players", "rounds", "round_players", "kills", "damage",
    "ability_events", "casts", "ingest_log",
]  # fmt: skip


def connect(db_path: str | Path) -> duckdb.DuckDBPyConnection:
    """Open (creating if needed) the database and make sure the tables exist."""
    con = duckdb.connect(str(db_path))
    con.execute(DDL)
    return con


def _insert(con: duckdb.DuckDBPyConnection, table: str, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    cols = list(rows[0])
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
    con.executemany(sql, [[r[c] for c in cols] for r in rows])


def load_series(con: duckdb.DuckDBPyConnection, rows: SeriesRows) -> None:
    """Insert one series, replacing any earlier load of the same series (idempotent)."""
    con.execute("BEGIN")
    try:
        for t in SERIES_TABLES:
            con.execute(f"DELETE FROM {t} WHERE series_id = ?", [rows.series_id])
        _insert(con, "series", [{
            "series_id": rows.series_id, "tournament": rows.tournament, "format": rows.format,
            "sessions": rows.sessions, "source_file": rows.source_file}])  # fmt: skip
        _insert(con, "games", [{**g, "valid": None} for g in rows.games.values()])
        _insert(con, "players", list(rows.players.values()))
        _insert(con, "rounds", list(rows.rounds.values()))
        _insert(con, "round_players", list(rows.round_players.values()))
        _insert(con, "kills", rows.kills)
        _insert(con, "damage", rows.damage)
        _insert(con, "ability_events", rows.ability_events)
        _insert(con, "casts", rows.casts)
        p = rows.parse
        _insert(con, "ingest_log", [{
            "series_id": rows.series_id, "source_file": rows.source_file, "lines": p.lines,
            "envelopes": p.envelopes, "events": p.events, "bad_lines": p.bad,
            "read_errors": p.read_errors, "retractions": p.retractions,
            "skipped": ";".join(f"{k}={v}" for k, v in sorted(rows.skipped.items())) or None,
        }])  # fmt: skip
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


def apply_meta_validity(con: duckdb.DuckDBPyConnection, games_csv: Path) -> tuple[int, int]:
    """Set ``games.valid`` from ``meta/games.csv`` (``session_valid``), VALORANT rows only.

    A game present in the feed but absent from the meta table is a stub (observed: 1 to 2 rounds,
    no kills, the same ``game_number`` as the real game) and is marked ``valid = false``.
    Returns ``(matched, unmatched)`` game-row counts.
    """
    con.execute(
        """
        UPDATE games SET valid = (m.session_valid = 'True')
        FROM (SELECT series_id, game_id, session, session_valid
              FROM read_csv(?, header = true, all_varchar = true) WHERE title = 'val') m
        WHERE games.series_id = m.series_id AND games.game_id = m.game_id
          AND CAST(games.session AS VARCHAR) = m.session
        """,
        [str(games_csv)],
    )
    row = con.execute("SELECT count(*) FROM games WHERE valid IS NOT NULL").fetchone()
    matched = int(row[0]) if row else 0
    row = con.execute("SELECT count(*) FROM games WHERE valid IS NULL").fetchone()
    unmatched = int(row[0]) if row else 0
    con.execute("UPDATE games SET valid = false WHERE valid IS NULL")
    return matched, unmatched


OPERATOR_ROUNDS_SQL = """
CREATE OR REPLACE TABLE operator_rounds AS
WITH op_dmg AS (
  SELECT series_id, game_id, session, round_number, attacker_id AS player_id, count(*) AS n
  FROM damage WHERE weapon = 'operator' GROUP BY ALL),
op_kill AS (
  SELECT series_id, game_id, session, round_number, killer_id AS player_id, count(*) AS n
  FROM kills WHERE weapon = 'operator' GROUP BY ALL),
base AS (
  SELECT rp.*, coalesce(d.n, 0) AS op_damage_events, coalesce(k.n, 0) AS op_kills,
         lag(rp.held_at_round_end) OVER (
           PARTITION BY rp.series_id, rp.game_id, rp.session, rp.player_id
           ORDER BY rp.round_number) AS held_prev_round_end,
         lag(rp.round_number) OVER (
           PARTITION BY rp.series_id, rp.game_id, rp.session, rp.player_id
           ORDER BY rp.round_number) AS prev_round_number
  FROM round_players rp
  LEFT JOIN op_dmg d USING (series_id, game_id, session, round_number, player_id)
  LEFT JOIN op_kill k USING (series_id, game_id, session, round_number, player_id))
SELECT series_id, game_id, session, game_number, round_number, player_id, team_id, side,
       held_at_buy_end, held_at_round_end, op_damage_events, op_kills,
       CASE
         WHEN held_at_buy_end AND coalesce(held_prev_round_end, false)
              AND prev_round_number = round_number - 1 THEN 'carried_over'
         WHEN held_at_buy_end THEN 'acquired_in_buy_phase'
         ELSE 'acquired_in_live_phase'
       END AS origin
FROM base
WHERE held_at_buy_end OR op_damage_events > 0 OR op_kills > 0
   OR coalesce(held_at_round_end, false)
"""


def build_operator_rounds(con: duckdb.DuckDBPyConnection) -> int:
    """(Re)build ``operator_rounds`` (METRICS.md section 1, ``operator_round``).

    A row exists when the player held an Operator at the end of the buy phase, dealt Operator
    damage or got an Operator kill, or held an Operator at the end of the round. ``origin`` is
    ``carried_over`` (held at the previous round's end), ``acquired_in_buy_phase`` (held at buy
    end but not carried) or ``acquired_in_live_phase`` (seen only through damage, kill or the
    round-end inventory). Weapons are never picked up through events, so these are inferences.
    """
    con.execute(OPERATOR_ROUNDS_SQL)
    row = con.execute("SELECT count(*) FROM operator_rounds").fetchone()
    return int(row[0]) if row else 0
