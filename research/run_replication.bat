@echo off
setlocal
cd /d "%~dp0"
set "ROOT=%~1"
if not defined ROOT set "ROOT=%CD%"
if not exist "%ROOT%\data\manifests\cifar10.csv" (
  echo Pass your prepared GPU folder as the first argument. See README_GPU.md.
  exit /b 1
)
set "PY=python"
if exist "%ROOT%\.venv\Scripts\python.exe" set "PY=%ROOT%\.venv\Scripts\python.exe"
set "OUT=%CD%\replication_%RANDOM%_%RANDOM%"
"%PY%" -u src\replicate.py --root "%ROOT%" --out "%OUT%" || exit /b 1
"%PY%" -u src\check_panels.py --root "%ROOT%" --out "%OUT%" || exit /b 1
"%PY%" -u src\ridge_panels.py --out "%OUT%" || exit /b 1
"%PY%" -u src\field_transfer.py --root "%ROOT%" --out "%OUT%" || exit /b 1
"%PY%" -u src\selection.py --root "%ROOT%" --out "%OUT%" || exit /b 1
echo Results saved under "%OUT%"
