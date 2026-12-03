@echo off
setlocal
cd /d "%~dp0.."
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
python main.py
if errorlevel 1 (
  echo.
  echo ORACLE exited with an error. Run scripts\install.bat first, or see data\oracle.log
  pause
)
