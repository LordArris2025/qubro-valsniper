#!/usr/bin/env bash
# Qubro ValSniper: one-command offline demo.
#   ./demo.sh                 set up if needed, start the app, open your browser
#   ./demo.sh --no-open       do not open a browser
#   ./demo.sh --port 8080     preferred port (the next free one is used if it is busy)
#   ./demo.sh --live          use the local database data/valsniper.duckdb if it exists
#   ./demo.sh --rebuild       rebuild the UI even if it looks up to date
# Browser: Chrome if installed, else your default browser. Set BROWSER=firefox (or any command) to choose.
# The demo needs no API key, no GRID data and no network after the first setup. Press Ctrl+C to stop.
set -euo pipefail
cd "$(dirname "$0")"

PORT=8000; OPEN=1; LIVE=0; REBUILD=0
while [ $# -gt 0 ]; do
  case "$1" in
    --port) PORT="${2:?--port needs a number}"; shift ;;
    --no-open) OPEN=0 ;;
    --live) LIVE=1 ;;
    --rebuild) REBUILD=1 ;;
    -h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done

say() { printf '\033[36m==>\033[0m %s\n' "$*"; }
die() { printf '\033[31mERROR:\033[0m %s\n' "$*" >&2; exit 1; }

# 1. Python 3.12+
command -v python3 >/dev/null || die "python3 is not installed (need 3.12 or newer)."
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' \
  || die "Python 3.12 or newer is needed (found $(python3 -V 2>&1))."

# 2. virtual environment and the package
if [ -x .venv/bin/python ]; then PY=.venv/bin/python
elif [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe   # Git Bash on Windows
else
  say "Creating the Python environment (first run only)"
  python3 -m venv .venv
  if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python.exe; fi
fi
if ! "$PY" -c 'import valsniper, fastapi, uvicorn' >/dev/null 2>&1; then
  say "Installing the backend (first run only)"
  "$PY" -m pip install -q -e .
fi

# 3. the UI build
need_build=$REBUILD
[ -f frontend/dist/index.html ] || need_build=1
if [ "$need_build" = 0 ] && [ -n "$(find frontend/src frontend/index.html frontend/package.json -newer frontend/dist/index.html 2>/dev/null | head -1)" ]; then
  need_build=1
fi
if [ "$need_build" = 1 ]; then
  command -v npm >/dev/null || die "Node.js 20+ (npm) is needed once to build the UI. Install it from https://nodejs.org and run this again."
  say "Building the UI"
  ( cd frontend && { [ -d node_modules ] || npm ci --silent; } && npm run build --silent )
fi

# 4. a free port
PORT=$("$PY" - "$PORT" <<'PYEOF'
import socket, sys
start = int(sys.argv[1])
for p in range(start, start + 20):
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", p)) != 0:
            print(p); break
else:
    sys.exit(1)
PYEOF
) || die "No free port found near $PORT."
URL="http://127.0.0.1:$PORT"

# 5. start the server
if [ "$LIVE" = 1 ] && [ -f data/valsniper.duckdb ]; then
  say "Starting the app on the LOCAL DATABASE (live mode)"
  MODE_ENV=""
else
  [ "$LIVE" = 1 ] && echo "No data/valsniper.duckdb found: using the committed offline demo instead."
  say "Starting the offline demo (committed fixtures, no key, no network)"
  MODE_ENV="fixtures"
fi
if [ -n "$MODE_ENV" ]; then
  env -u MUSE_API_KEY VALSNIPER_MODE=fixtures "$PY" -m uvicorn --factory valsniper.api.main:build_app \
    --host 127.0.0.1 --port "$PORT" --log-level warning &
else
  "$PY" -m uvicorn --factory valsniper.api.main:build_app --host 127.0.0.1 --port "$PORT" --log-level warning &
fi
SERVER=$!
trap 'kill "$SERVER" 2>/dev/null || true' EXIT INT TERM

# 6. wait until it answers
ready=0
for _ in $(seq 1 60); do
  kill -0 "$SERVER" 2>/dev/null || die "The server stopped during start-up (see the messages above)."
  if "$PY" -c "import urllib.request,sys; urllib.request.urlopen('$URL/api/status', timeout=1)" >/dev/null 2>&1; then ready=1; break; fi
  sleep 0.5
done
[ "$ready" = 1 ] || die "The server did not answer on $URL within 30 seconds."
say "Ready: $URL   (Ctrl+C to stop)"

# 7. open the browser
open_url() {
  if [ -n "${BROWSER:-}" ]; then "$BROWSER" "$1" >/dev/null 2>&1 || true; return; fi
  case "$(uname -s)" in
    Darwin)
      if [ -d "/Applications/Google Chrome.app" ]; then open -a "Google Chrome" "$1"; else open "$1"; fi ;;
    Linux)
      for b in google-chrome google-chrome-stable chromium chromium-browser xdg-open sensible-browser gio; do
        if command -v "$b" >/dev/null 2>&1; then
          if [ "$b" = gio ]; then gio open "$1" >/dev/null 2>&1 || true; else "$b" "$1" >/dev/null 2>&1 & fi
          return
        fi
      done
      echo "No browser launcher found: open $1 yourself." ;;
    MINGW*|MSYS*|CYGWIN*) start "" "$1" ;;
    *) echo "Open $1 in your browser." ;;
  esac
}
[ "$OPEN" = 1 ] && open_url "$URL"
wait "$SERVER"
