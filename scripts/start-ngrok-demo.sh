#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

: "${CICLOLOCAL_PUBLIC_DEMO_DATABASE_URL:?Set this to a seeded isolated SQLite demo database}"
export PUBLIC_PORT="${PUBLIC_PORT:-8080}"
python="${CICLOLOCAL_PYTHON_BIN:-.venv/bin/python}"
if [[ ! -x "$python" && -x .venv/Scripts/python.exe ]]; then
  python=.venv/Scripts/python.exe
fi
ngrok="${NGROK_BIN:-ngrok}"
command -v "$ngrok" >/dev/null || { echo "Install and configure ngrok first." >&2; exit 1; }
"$python" scripts/public_demo_host.py &
host_pid=$!
trap 'kill "$host_pid" 2>/dev/null || true' EXIT
for _ in {1..30}; do
  if ! kill -0 "$host_pid" 2>/dev/null; then
    wait "$host_pid"
    exit 1
  fi
  if curl -fsS "http://127.0.0.1:${PUBLIC_PORT}/ready" >/dev/null 2>&1; then
    "$ngrok" http "$PUBLIC_PORT" --log=stdout --log-format=logfmt
    exit
  fi
  sleep .5
done
echo "Local demo did not become ready." >&2
exit 1
