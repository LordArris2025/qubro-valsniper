#!/usr/bin/env python3
"""Pre-submission checks: licence, JetBrains folders, evidence log, secrets. Exit 1 on failures."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET = re.compile(
    r"(sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|"
    r"(?i:api[_-]?key|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-/+=]{16,}['\"])"
)
fails: list[str] = []
warns: list[str] = []


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


tracked = git("ls-files").splitlines()

lic = ROOT / "LICENSE"
if not lic.exists() or "GNU AFFERO GENERAL PUBLIC LICENSE" not in lic.read_text(errors="ignore"):
    fails.append("LICENSE missing or not AGPL-3.0 text")

for folder, hard in ((".idea/", True), (".junie/", True), (".air/", False)):
    n = sum(1 for f in tracked if f.startswith(folder))
    if n == 0:
        (fails if hard else warns).append(f"{folder} has no tracked files")

log = (ROOT / "docs/evidence/EVIDENCE_LOG.md").read_text(encoding="utf-8")
rows = [r for r in log.splitlines() if re.match(r"\|\s*\d+\s*\|", r) and r.count("|") > 8]
filled = [r for r in rows if len([c for c in r.split("|")[1:-1] if c.strip()]) >= 8]
if len(filled) < 8:
    warns.append(f"only {len(filled)} completed evidence-log rows (aim for one per working session)")

shots = [f for f in tracked if f.startswith("docs/evidence/screenshots/") and not f.endswith(".gitkeep")]
if len(shots) < 8:
    warns.append(f"only {len(shots)} evidence screenshots")

for f in tracked:
    p = ROOT / f
    if p.suffix in {".pdf", ".png", ".jpg", ".zst", ".duckdb"} or not p.is_file():
        continue
    try:
        text = p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    if f == "scripts/check_evidence.py":
        continue
    for m in SECRET.finditer(text):
        fails.append(f"possible secret in {f}: {m.group(0)[:12]}...")

for f in tracked:
    if f.endswith(".jsonl.zst") and not f.startswith("data/sample/"):
        fails.append(f"raw data file tracked outside data/sample: {f}")

for f in ("AI_SHOWCASE.md", "docs/METHODOLOGY.md", "README.md", "JUDGES.md"):
    t = (ROOT / f).read_text(encoding="utf-8")
    n = t.count("TO COMPLETE") + t.count("PENDING")
    if n:
        warns.append(f"{f}: {n} TO COMPLETE/PENDING markers left")

print("FAIL:" if fails else "No failures.")
print("\n".join(f"  - {x}" for x in fails))
print("WARN:" if warns else "No warnings.")
print("\n".join(f"  - {x}" for x in warns))
sys.exit(1 if fails else 0)
