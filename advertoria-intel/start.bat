@echo off
REM Windows: dublu-click pe start.bat
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version >nul 2>nul || (echo Instaleaza Python 3.9+ de pe https://www.python.org/downloads/ ^(bifeaza "Add python.exe to PATH"^) & pause & exit /b 1)
if not exist .venv (
  echo Prima rulare: creez mediul virtual...
  %PY% -m venv .venv
  .venv\Scripts\python -m pip install --quiet --upgrade pip
)
.venv\Scripts\python -m pip install --quiet -r requirements.txt
if not exist .env copy .env.example .env >nul
.venv\Scripts\python -m advertoria_intel serve %*
pause
