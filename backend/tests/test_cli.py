"""CLI test: end to end on the synthetic series, and the no-data behaviour."""

from pathlib import Path

import duckdb
from valsniper.ingest.cli import main
from valsniper.synthetic import write_series


def test_cli_ingests_synthetic_series(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    data, db = tmp_path / "grid", tmp_path / "out" / "v.duckdb"
    write_series(data)
    assert main(["--data", str(data), "--db", str(db), "-q"]) == 0
    out = capsys.readouterr().out
    assert "Ingested 1/1 series" in out and "operator_rounds" in out
    con = duckdb.connect(str(db))
    assert con.execute("SELECT count(*) FROM kills").fetchone() == (3,)
    assert con.execute("SELECT count(*) FROM operator_rounds").fetchone() == (2,)


def test_cli_without_data_exits_2_and_creates_nothing(tmp_path: Path) -> None:
    db = tmp_path / "v.duckdb"
    assert main(["--data", str(tmp_path / "missing"), "--db", str(db), "-q"]) == 2
    assert not db.exists()


def test_cli_resume_skips_loaded_series(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    data, db = tmp_path / "grid", tmp_path / "v.duckdb"
    write_series(data)
    assert main(["--data", str(data), "--db", str(db), "-q"]) == 0
    capsys.readouterr()
    assert main(["--data", str(data), "--db", str(db), "-q", "--resume"]) == 0
    assert "Ingested 0/0 series" in capsys.readouterr().out
    assert duckdb.connect(str(db)).execute("SELECT count(*) FROM kills").fetchone() == (3,)
