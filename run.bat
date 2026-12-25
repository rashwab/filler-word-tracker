@echo off
cd /d "%~dp0"
if not exist .venv\ready (
  echo First run: installing, this takes a few minutes...
  py -3 -m venv .venv || goto :fail
  .venv\Scripts\python -m pip install -r requirements.txt || goto :fail
  echo ok> .venv\ready
)
start "" .venv\Scripts\pythonw -m filler_tracker
exit /b
:fail
echo.
echo Setup failed. Install 64-bit Python 3.11 to 3.13 from python.org, then run this again.
pause
