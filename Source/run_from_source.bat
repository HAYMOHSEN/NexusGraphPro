@echo off
rem Developer launcher: creates a virtual environment on first run, then starts NexusGraph Pro from source.
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3.12 -m venv .venv 2>nul || python -m venv .venv
    if errorlevel 1 goto :error
    ".venv\Scripts\python.exe" -m pip install -r requirements-windows-x64.lock || goto :error
)
set PYTHONPATH=%cd%\src
".venv\Scripts\python.exe" -m nexusgraph
exit /b %errorlevel%
:error
echo Installing dependencies failed. See the messages above.
pause
exit /b 1
