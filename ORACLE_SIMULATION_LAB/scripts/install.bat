@echo off
setlocal
cd /d "%~dp0.."
echo ===== ORACLE Simulation Lab installer =====
set PY=
py -3.13 --version >nul 2>nul && set PY=py -3.13
if "%PY%"=="" py -3 --version >nul 2>nul && set PY=py -3
if "%PY%"=="" where python >nul 2>nul && set PY=python
if "%PY%"=="" (
  echo Python was not found. Install Python 3.13 from https://www.python.org/downloads/ and tick "Add Python to PATH".
  pause
  exit /b 1
)
echo Using: %PY%
if not exist .venv (
  %PY% -m venv .venv
  if errorlevel 1 ( echo Could not create the virtual environment. & pause & exit /b 1 )
)
call .venv\Scripts\activate.bat
python --version
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 ( echo Install failed. Check your internet connection. & pause & exit /b 1 )
echo.
echo Running self-test ^(verifies the maths against known probabilities^)...
python main.py --selftest
echo.
echo Done. Start the lab with scripts\run.bat
pause
