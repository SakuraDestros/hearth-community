@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -B -m unittest -v
) else (
  py -3 -B -m unittest -v
)
set "code=%errorlevel%"
pause
exit /b %code%
