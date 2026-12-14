#!/usr/bin/env bash
# macOS / Linux: ./start.sh   (on macOS you can also double-click start.command)
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then echo "Instaleaza Python 3.9+ de pe https://www.python.org/downloads/"; exit 1; fi
if [ ! -d .venv ]; then
  echo "Prima rulare: creez mediul virtual..."
  "$PY" -m venv .venv
  .venv/bin/python -m pip install --quiet --upgrade pip
fi
.venv/bin/python -m pip install --quiet -r requirements.txt
[ -f .env ] || cp .env.example .env
exec .venv/bin/python -m advertoria_intel serve "$@"
