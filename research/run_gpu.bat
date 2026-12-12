@echo off
REM AugLeak GPU runs: SSCD and DINOv2 baselines, and ViT fine-tuning. Needs Python 3.10-3.12 and an NVIDIA driver.
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv || goto :err
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124 || goto :err
pip install timm open_clip_torch scipy scikit-learn pillow numpy matplotlib || goto :err
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"
python gpu\prepare.py || goto :err
python gpu\run_all.py || goto :err
echo.
echo Finished. Send augleak_gpu_results.zip (in this folder) back.
pause
exit /b 0
:err
echo Something failed above. Send a screenshot of this window.
pause
exit /b 1
