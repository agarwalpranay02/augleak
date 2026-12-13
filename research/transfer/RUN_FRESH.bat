@echo off
setlocal
cd /d "%~dp0"
if not defined PYTHON set "PYTHON=python"
"%PYTHON%" download.py || goto :fail
"%PYTHON%" -u transfer.py fashion digit svhn path flowers --out new_results || goto :fail
"%PYTHON%" -u train_patch.py fashion digit svhn path flowers --frozen new_results --out new_patch || goto :fail
"%PYTHON%" -u evaluate_new.py || goto :fail
echo See new_summary.
exit /b 0
:fail
echo Check the error above. Use python download.py --fetch after reviewing terms if the inputs are missing.
exit /b 1
