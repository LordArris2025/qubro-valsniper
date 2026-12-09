"""Command line: ingest GRID series into a local DuckDB file.

    python -m valsniper.ingest --data data/grid --db data/valsniper.duckdb [--limit N]

The database is derived from licensed data: keep it local (``*.duckdb`` is git-ignored).
"""

from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

from valsniper.ingest.extract import extract_series
from valsniper.ingest.loader import apply_meta_validity, build_operator_rounds, connect, load_series

log = logging.getLogger("valsniper.ingest")


def main(argv: list[str] | None = None) -> int:
    """Run the ingestion; returns a process exit code (1 if any series failed)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--data", type=Path, default=Path("data/grid"))
    ap.add_argument("--db", type=Path, default=Path("data/valsniper.duckdb"))
    ap.add_argument("--limit", type=int, default=None, help="only the first N series (sorted)")
    ap.add_argument("--every", type=int, default=1, help="take every K-th series (spread sample)")
    ap.add_argument("--series", nargs="*", default=None, help="only these series ids")
    ap.add_argument("--resume", action="store_true", help="skip series already in the database")
    ap.add_argument("--no-meta", action="store_true", help="skip meta/games.csv validity")
    ap.add_argument("-q", "--quiet", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(
        level=logging.WARNING if args.quiet else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    main_dir, supp_dir = args.data / "val", args.data / "val-ability-supplements"
    files = sorted(main_dir.glob("events_*_grid.jsonl.zst"))
    if not files:
        log.error("no series files in %s (not fabricating data)", main_dir)
        return 2
    if args.series:
        wanted = set(args.series)
        files = [f for f in files if f.name.split("_")[1] in wanted]
    files = files[:: max(1, args.every)]
    if args.limit is not None:
        files = files[: args.limit]

    args.db.parent.mkdir(parents=True, exist_ok=True)
    con = connect(args.db)
    if args.resume:
        done = {r[0] for r in con.execute("SELECT series_id FROM series").fetchall()}
        files = [f for f in files if f.name.split("_")[1] not in done]
        log.info("resume: %d series already loaded, %d to go", len(done), len(files))
    t0 = time.time()
    failed: list[str] = []
    for i, f in enumerate(files, start=1):
        sid = f.name.split("_")[1]
        t = time.time()
        try:
            rows = extract_series(f, supp_dir / f"{sid}.jsonl.zst", sid)
            load_series(con, rows)
        except Exception:
            log.exception("series %s failed", sid)
            failed.append(sid)
            continue
        log.info(
            "[%d/%d] %s: %d rounds, %d kills, %d damage, %d casts, %d bad lines (%.1fs)",
            i, len(files), sid, len(rows.rounds), len(rows.kills), len(rows.damage),
            len(rows.casts), rows.parse.bad, time.time() - t,
        )  # fmt: skip

    n_valid: tuple[int, int] | None = None
    games_csv = args.data / "meta" / "games.csv"
    if not args.no_meta and games_csv.exists():
        n_valid = apply_meta_validity(con, games_csv)
    n_op = build_operator_rounds(con)
    _summary(con, len(files), failed, n_op, n_valid, time.time() - t0)
    con.close()
    return 1 if failed else 0


def _summary(
    con, n_files: int, failed: list[str], n_op: int, n_valid: tuple[int, int] | None, secs: float
):  # type: ignore[no-untyped-def]
    q = lambda sql: con.execute(sql).fetchone()[0]
    print(f"\nIngested {n_files - len(failed)}/{n_files} series in {secs:.0f}s -> database")
    for t in ("series", "games", "rounds", "round_players", "kills", "damage", "casts",
              "operator_rounds"):  # fmt: skip
        print(f"  {t:<16}{q(f'SELECT count(*) FROM {t}'):>10}")
    print(f"  operator_rounds  {n_op} (players holding or using an Operator)")
    print(f"  bad lines {q('SELECT coalesce(sum(bad_lines),0) FROM ingest_log')}, "
          f"read errors {q('SELECT coalesce(sum(read_errors),0) FROM ingest_log')}")  # fmt: skip
    if n_valid is not None:
        print(f"  games matched in meta: {n_valid[0]}; stub games not in meta (valid=false): "
              f"{n_valid[1]}; valid=false in total: "
              f"{q('SELECT count(*) FROM games WHERE valid = false')}")  # fmt: skip
    if failed:
        print(f"  FAILED series: {', '.join(failed)}")
