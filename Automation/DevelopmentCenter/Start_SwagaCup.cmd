@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
where py >nul 2>nul
if errorlevel 1 (
    python "%~dp0install.py" %*
) else (
    py -3 "%~dp0install.py" %*
)
if errorlevel 1 pause
