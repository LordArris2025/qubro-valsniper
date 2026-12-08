#!/usr/bin/env bash
# Usage: owner/git-update.sh "[JB:Air] short message"
# Sets the owner identity, checks the evidence tag, scans for secrets, commits and pushes.
set -euo pipefail
cd "$(dirname "$0")/.."

git config user.name  "LordArris2025"
git config user.email "193379690+LordArris2025@users.noreply.github.com"
git config core.hooksPath scripts/hooks

MSG="${1:-}"
if [[ -z "$MSG" ]]; then
  echo "Give a commit message that starts with [JB:Air] [JB:Junie] [JB:PyCharm] [Manual]" >&2
  exit 1
fi

if ! git remote get-url origin >/dev/null 2>&1; then
  if [[ -n "${REPO_URL:-}" ]]; then
    git remote add origin "$REPO_URL"
  else
    echo "No remote. Run: REPO_URL=https://github.com/LordArris2025/<repo>.git $0 \"$MSG\"" >&2
    exit 1
  fi
fi

python3 scripts/check_evidence.py || { echo "Fix the FAIL items above before pushing." >&2; exit 1; }

git add -A
if git diff --cached --quiet; then
  echo "Nothing to commit."
else
  git commit -m "$MSG"
fi
python3 scripts/evidence_report.py
if ! git diff --quiet docs/evidence/COMMIT_STATS.md; then
  git add docs/evidence/COMMIT_STATS.md
  git commit -m "[Manual] update commit stats"
fi

git pull --rebase origin main 2>/dev/null || true
git push -u origin main
