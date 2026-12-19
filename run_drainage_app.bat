@echo off
title Unity Homes Drainage Design
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Install Python 3 from python.org (tick "Add Python to PATH"), then run this again.
  pause
  exit /b
)
if not exist .venv (
  echo First-time setup - this takes a minute...
  python -m venv .venv
  call .venv\Scripts\activate.bat
  python -m pip install --upgrade pip
  pip install -r requirements.txt
) else (
  call .venv\Scripts\activate.bat
)
streamlit run app.py --browser.gatherUsageStats false
pause
