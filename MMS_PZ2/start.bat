@echo off
setlocal
cd /d "%~dp0"
set "POCKETSPHINX_PATH="
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto deps
for %%V in (3.13 3.11 3.12 3.10) do (
 py -%%V -c "import sys" >nul 2>&1 && (
  py -%%V -m venv .venv || goto fail
  goto deps
 )
)
python -m venv .venv || goto fail
:deps
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys;sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)"
if errorlevel 1 (
 "%PY%" -c "import imageio_ffmpeg,pocketsphinx" || goto fail
 if /i "%~1"=="repair" goto fail
)
if /i "%~1"=="repair" (
 "%PY%" -m pip install --force-reinstall --no-cache-dir --only-binary=:all: -r requirements.txt || goto fail
 "%PY%" check_asr.py || goto fail
) else (
 "%PY%" -c "import imageio_ffmpeg,pocketsphinx" >nul 2>&1
 if errorlevel 1 (
  "%PY%" -m pip install --only-binary=:all: -r requirements.txt || goto fail
 )
)
"%PY%" app.py || goto fail
exit /b 0
:fail
echo Check Python 3.10-3.13 x64 and your connection. See README.txt.
pause
exit /b 1
