@echo off
setlocal
cd /d "%~dp0"
set "ROOT=%~1"
if not defined ROOT set "ROOT=%CD%"
set "PY=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Could not find the prepared Python environment in "%ROOT%".
  echo Pass the prepared AugLeak GPU folder as the first argument.
  goto :failed
)
if not exist "%ROOT%\weights\sscd_disc_mixup.torchscript.pt" goto :missing
if not exist "%ROOT%\weights\vit_b_32-quickgelu-laion400m_e32.pt" goto :missing
set "OUT=%CD%\external_run"
set "PYTHONDONTWRITEBYTECODE=1"
set "OPENBLAS_NUM_THREADS=2"
echo Verifying EuroSAT and preparing 18,000 distinct source tiles.
echo The dataset will download from Zenodo only if EuroSAT_RGB.zip is absent.
"%PY%" -u src\external.py --root "%ROOT%" --out "%OUT%" --archive "%CD%\EuroSAT_RGB.zip" --precision fp32 || goto :failed
"%PY%" -u src\external_check.py --out "%OUT%" || goto :failed
"%PY%" -u src\own_errors.py --out "%OUT%" --save "%OUT%\own_eurosat.json" || goto :failed
"%PY%" -u src\external_summary.py "%OUT%" --save "%OUT%" || goto :failed
"%PY%" -u src\external_verify_choice.py --out "%OUT%" || goto :failed
"%PY%" -u src\export_votes.py --out "%OUT%" --save "%OUT%\predictions_eurosat.csv" || goto :failed
"%PY%" -u src\verify_votes.py "%OUT%" eurosat || goto :failed
echo Success. Results are in "%OUT%".
echo Read external_summary.json and compare against the archived counts.
if not defined AUGLEAK_BATCH pause
exit /b 0
:missing
echo The original SSCD or CLIP weights are missing under "%ROOT%\weights".
:failed
echo The experiment did not complete. Correct the error above and rerun to resume.
if not defined AUGLEAK_BATCH pause
exit /b 1
