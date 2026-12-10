#!/usr/bin/env python3
"""Read-only scan of the WHOLE git history (all refs) for keys and raw GRID data.

Run from the repository root:  python3 scripts/scan_history.py
It never prints a secret: a match shows the file, the pattern name, the first 4 characters and the length.
It changes nothing.
"""
import re, subprocess, sys

def git(*a, text=True):
    return subprocess.run(["git", *a], capture_output=True, text=text, check=True).stdout

def mask(b: bytes) -> str:
    s = b.decode("latin-1")
    return f"{s[:4]}... (length {len(s)})"

problems = []
def flag(kind, where, detail=""):
    problems.append((kind, where, detail))
    print(f"FLAG [{kind}] {where} {detail}")

refs = git("for-each-ref", "--format=%(refname)").split()
print("refs scanned:", len(refs), "| commits:", len(git("rev-list", "--all").split()))
print("tags:", git("tag").split() or "none", "| branches:", [r for r in refs if "heads" in r or "remotes" in r])

# 1. every path that ever existed
paths = sorted({p for p in git("log", "--all", "--name-only", "--format=").split("\n") if p})
print("distinct paths ever committed:", len(paths))
BAD_NAME = re.compile(r"(^|/)(key\.json|\.env(\.[^e].*)?|.*\.pem|.*\.p12|id_rsa.*|credentials.*|.*\.key|.*\.zst|.*\.duckdb(\.wal)?|.*\.jsonl|.*\.ndjson)$", re.I)
for p in paths:
    if BAD_NAME.search(p) or p.startswith("data/grid/"):
        flag("suspicious path", p)

# 2. every unique blob: size, and content patterns
objs = git("rev-list", "--objects", "--all").split("\n")
blobs = {}
for line in objs:
    if not line.strip():
        continue
    sha, _, path = line.partition(" ")
    blobs.setdefault(sha, path)
print("distinct objects:", len(blobs))

PATTERNS = {
    "MUSE/META key assignment": re.compile(rb"(MUSE|META)_API_KEY[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{20,}"),
    "api key / secret / token assignment": re.compile(rb"(api[_-]?key|secret|token|passwd|password)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-\.]{24,}", re.I),
    "Bearer token": re.compile(rb"Bearer\s+[A-Za-z0-9_\-\.]{20,}"),
    "sk-/pk- key": re.compile(rb"\b(sk|pk)-[A-Za-z0-9]{20,}"),
    "GitHub token": re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    "AWS key id": re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
    "Google key": re.compile(rb"\bAIza[0-9A-Za-z_\-]{35}\b"),
    "private key block": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
TOKEN48 = re.compile(rb"(?<![A-Za-z0-9_\-])[A-Za-z0-9_\-]{48}(?![A-Za-z0-9_\-])")
ENVELOPE = re.compile(rb'^\{.*"seriesId".*"events"\s*:\s*\[', re.M)

big = []
proc = subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
for sha, path in blobs.items():
    proc.stdin.write((sha + "\n").encode()); proc.stdin.flush()
    head = proc.stdout.readline().split()
    typ, size = head[1].decode(), int(head[2])
    data = proc.stdout.read(size); proc.stdout.read(1)
    if typ != "blob":
        continue
    if size > 1_000_000:
        big.append((size, path))
    for name, rx in PATTERNS.items():
        for m in rx.finditer(data):
            tail = re.split(rb"[:=\s\"']+", m.group(0))[-1] if name != "private key block" else m.group(0)
            flag("key pattern: " + name, path or sha[:10], mask(tail))
            break
    for m in ([] if path.endswith(("package-lock.json", ".lock")) else TOKEN48.finditer(data)):
        t = m.group(0)
        if re.search(rb"[A-Za-z]", t) and re.search(rb"[0-9]", t) and not re.fullmatch(rb"[0-9a-f]{48}", t):
            flag("possible 48-character token", path or sha[:10], mask(t)); break
    n = len(ENVELOPE.findall(data))
    if n:
        flag("raw GRID envelope lines", path or sha[:10], f"{n} lines")
proc.stdin.close(); proc.wait()

print("\nblobs over 1 MB (expected: images, deck, fixture):")
for size, path in sorted(big, reverse=True)[:15]:
    print(f"  {size/1e6:6.2f} MB  {path}")
print("\nRESULT:", "NOTHING FLAGGED" if not problems else f"{len(problems)} FLAGS, read them above")
sys.exit(1 if problems else 0)
