#!/usr/bin/env bash
# macOS / Linux: ./start.sh   (on macOS you can also double-click start.command)
cd "$(dirname "$0")"
fail() { echo; echo "[EROARE] $1"; echo; read -r -p "Apasa Enter pentru a inchide..." _; exit 1; }
PY=$(command -v python3 || command -v python) || true
[ -n "$PY" ] || fail "Python 3.9+ nu este instalat: https://www.python.org/downloads/"
"$PY" --version
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || fail "Ai nevoie de Python 3.9 sau mai nou."
if [ ! -x .venv/bin/python ]; then
  echo "Prima rulare: creez mediul virtual .venv ..."
  "$PY" -m venv .venv || fail "Nu am putut crea .venv"
fi
echo "Instalez/verific dependintele..."
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt || fail "pip install a esuat - verifica internetul"
[ -f .env ] || cp .env.example .env
.venv/bin/python -m advertoria_intel serve "$@" || fail "Aplicatia s-a oprit cu eroare (vezi textul de mai sus)."
