@echo off
REM ============================================================
REM  Doorbell Notification System - one-click start
REM  Double-click this file. It starts the system and opens the
REM  dashboard in your browser.
REM ============================================================
title Doorbell Notification System
cd /d "%~dp0"

echo.
echo   Starting the Doorbell Notification System...
echo.

REM Is Python actually here?
python --version >nul 2>&1
if errorlevel 1 (
  echo   [X] Python was not found.
  echo       Install it from python.org and tick "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

REM Are the libraries installed?
python -c "import serial, flask, requests" >nul 2>&1
if errorlevel 1 (
  echo   Installing the required libraries, one moment...
  python -m pip install -r requirements.txt
  echo.
)

REM Open the dashboard a few seconds after the server starts.
start "" /b cmd /c "timeout /t 4 >nul & start http://localhost:5000"

python main.py

echo.
echo   The system has stopped. Press any key to close this window.
pause >nul
