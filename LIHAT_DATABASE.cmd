@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -B lihat_database.py
if errorlevel 1 pause
