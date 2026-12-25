@echo off
cd /d "%~dp0"
fc /b requirements.txt .venv\installed.txt >nul 2>&1
if errorlevel 1 (
  echo Installing, this takes a few minutes...
  py -3 -m venv .venv || goto :fail
  .venv\Scripts\python -m pip install -r requirements.txt || goto :fail
  copy /y requirements.txt .venv\installed.txt >nul
)
start "" .venv\Scripts\pythonw -m filler_tracker
exit /b
:fail
echo.
echo Setup failed. Install 64-bit Python 3.11 or newer from python.org, then run this again.
pause
