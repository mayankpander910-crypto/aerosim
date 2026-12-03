@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title AeroSim - Flight Physics Studio

echo ============================================================
echo  AeroSim 1.0.0 - Understand flight. Explore physics.
echo ============================================================
echo.

set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
  py -3.11 --version >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=py -3.11"
)
if not defined PYTHON_CMD (
  where python >nul 2>nul
  if not errorlevel 1 set "PYTHON_CMD=python"
)
if not defined PYTHON_CMD (
  echo [ERROR] Python 3.11 or newer was not found.
  echo Install Python from https://www.python.org/downloads/ and enable "Add python.exe to PATH".
  pause
  exit /b 1
)

%PYTHON_CMD% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 (
  echo [ERROR] Python 3.11 or newer is required.
  %PYTHON_CMD% --version
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Creating local virtual environment...
  %PYTHON_CMD% -m venv .venv
  if errorlevel 1 goto :error
) else (
  echo [1/4] Virtual environment found.
)

echo [2/4] Activating environment and checking dependencies...
call ".venv\Scripts\activate.bat"
python -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto :error

echo [3/4] Initializing local aircraft database...
python -m app.data_seed
if errorlevel 1 goto :error

if not exist "data\recordings" mkdir "data\recordings"
if not exist "data\reports" mkdir "data\reports"

echo [4/4] Starting AeroSim at http://127.0.0.1:8000
echo.
echo  Keep this window open while using AeroSim.
echo  Press Ctrl+C to stop the server.
echo ============================================================
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
goto :eof

:error
echo.
echo [ERROR] AeroSim could not be started. Review the messages above.
pause
exit /b 1