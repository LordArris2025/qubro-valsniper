#!/usr/bin/env python3
"""Write the synthetic GRID-shaped demo series (no real data) into a directory.

Usage: python scripts/make_synthetic_series.py --out data/synthetic
The files are git-ignored (`*.jsonl.zst`); they are cheap to regenerate, so nothing is committed.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from valsniper.synthetic import write_series


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("data/synthetic"))
    args = ap.parse_args()
    main_path, supp_path = write_series(args.out)
    print(f"Wrote {main_path}\nWrote {supp_path}")


if __name__ == "__main__":
    main()
