@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment Kantin POS belum tersedia.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -B jalankan_uas.py
if errorlevel 1 pause
