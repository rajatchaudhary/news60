@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call Install.cmd
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe sports.py
if errorlevel 1 pause
