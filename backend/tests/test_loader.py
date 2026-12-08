"""Loader tests: DuckDB row counts, idempotence, Operator ownership, meta validity."""

from pathlib import Path

import duckdb
import pytest
from valsniper.ingest.extract import extract_series
from valsniper.ingest.loader import (
    apply_meta_validity,
    build_operator_rounds,
    connect,
    load_series,
)
from valsniper.synthetic import GAME_ID, SERIES_ID, write_series


@pytest.fixture
def con(tmp_path: Path) -> duckdb.DuckDBPyConnection:
    main, supp = write_series(tmp_path)
    c = connect(tmp_path / "t.duckdb")
    load_series(c, extract_series(main, supp))
    return c


def count(con: duckdb.DuckDBPyConnection, table: str) -> int:
    row = con.execute(f"SELECT count(*) FROM {table}").fetchone()
    assert row is not None
    return int(row[0])


def test_exact_row_counts(con: duckdb.DuckDBPyConnection) -> None:
    expected = {
        "series": 1, "games": 1, "players": 10, "rounds": 3, "round_players": 30,
        "kills": 3, "damage": 3, "ability_events": 1, "casts": 2, "ingest_log": 1,
    }  # fmt: skip
    assert {t: count(con, t) for t in expected} == expected
    log = con.execute("SELECT lines, envelopes, events, bad_lines FROM ingest_log").fetchone()
    assert log == (23, 23, 26, 0)


def test_reload_is_idempotent(tmp_path: Path, con: duckdb.DuckDBPyConnection) -> None:
    main, supp = write_series(tmp_path / "again")
    load_series(con, extract_series(main, supp))
    assert count(con, "kills") == 3 and count(con, "round_players") == 30
    assert count(con, "series") == 1


def test_operator_rounds_hand_values(con: duckdb.DuckDBPyConnection) -> None:
    """101: round 1 acquired in buy phase (1 Operator hit, 1 kill); round 2 carried over."""
    assert build_operator_rounds(con) == 2
    rows = con.execute(
        "SELECT player_id, round_number, held_at_buy_end, held_at_round_end, op_damage_events,"
        " op_kills, origin FROM operator_rounds ORDER BY round_number"
    ).fetchall()
    assert rows == [
        ("101", 1, True, True, 1, 1, "acquired_in_buy_phase"),
        ("101", 2, True, False, 0, 0, "carried_over"),
    ]


def test_first_kill_within_25s_hand_count(con: duckdb.DuckDBPyConnection) -> None:
    """Rounds whose first kill is within 25.0 s of live start: rounds 1 (10 s) and 2 (12 s)."""
    row = con.execute(
        "SELECT count(*) FROM kills WHERE first_in_round AND t_live_s <= 25.0"
    ).fetchone()
    assert row == (2,)


def test_meta_validity_marks_invalid_session(
    con: duckdb.DuckDBPyConnection, tmp_path: Path
) -> None:
    csv = tmp_path / "games.csv"
    csv.write_text(
        "title,series_id,game_id,session,session_valid\n"
        f"val,{SERIES_ID},{GAME_ID},1,False\n"
        "lol,1,other,1,True\n"
    )
    assert apply_meta_validity(con, csv) == (1, 0)
    assert con.execute("SELECT valid FROM games").fetchone() == (False,)


def test_game_missing_from_meta_is_a_stub_and_invalid(
    con: duckdb.DuckDBPyConnection, tmp_path: Path
) -> None:
    csv = tmp_path / "games.csv"
    csv.write_text("title,series_id,game_id,session,session_valid\nval,1,other,1,True\n")
    assert apply_meta_validity(con, csv) == (0, 1)
    assert con.execute("SELECT valid FROM games").fetchone() == (False,)
