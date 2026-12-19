@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto packages
python -c "import tkinter,sys;assert sys.version_info >= (3,11)" 2>nul
if errorlevel 1 goto launcher
python -m venv .venv || goto error
goto packages
:launcher
py -3 -m venv .venv || goto error
:packages
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
.venv\Scripts\python.exe -c "import sports,edge_tts; sports.root.withdraw();sports.root.update(); sports.root.destroy()" || goto error
echo News 60 installed. Use Start.cmd to open it.
pause
exit /b 0
:error
echo Setup failed. Check your internet connection and Windows Python installation with Tcl/Tk.
pause
exit /b 1
