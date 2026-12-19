@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call Install.cmd
if errorlevel 1 exit /b 1
call npm.cmd install --no-audit --no-fund || goto error
.venv\Scripts\python.exe get_model.py || goto error
echo Offline voices and Hindi caption support installed.
pause
exit /b 0
:error
echo Check Node.js and network access. The main app remains available.
pause
