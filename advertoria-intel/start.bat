@echo off
REM Windows: dublu-click pe start.bat
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
echo Advertoria Intel - pornire...
set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if not defined PY (
  echo.
  echo [EROARE] Python nu este instalat sau nu este in PATH.
  echo Instaleaza Python 3.9+ de pe https://www.python.org/downloads/
  echo si bifeaza "Add python.exe to PATH" la instalare. Apoi ruleaza din nou start.bat.
  goto :end
)
%PY% --version
if not exist .venv\Scripts\python.exe (
  echo Prima rulare: creez mediul virtual .venv ...
  %PY% -m venv .venv || (echo [EROARE] Nu am putut crea .venv & goto :end)
)
echo Instalez/verific dependintele...
.venv\Scripts\python -m pip install --disable-pip-version-check -q -r requirements.txt || (echo [EROARE] pip install a esuat - verifica conexiunea la internet & goto :end)
if not exist .env copy .env.example .env >nul
.venv\Scripts\python -m advertoria_intel serve %*
echo.
echo Aplicatia s-a oprit. Daca vezi o eroare mai sus, trimite-mi textul ei.
:end
echo.
pause
