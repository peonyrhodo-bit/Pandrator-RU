@echo off
chcp 65001 > nul
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Launch.ps1" install
set "result=%ERRORLEVEL%"
pause
exit /b %result%
