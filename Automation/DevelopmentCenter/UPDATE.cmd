@echo off
setlocal
cd /d "%~dp0"
call "%~dp0Start_SwagaCup.cmd" --install-only %*
