@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -I -B build.py
) else (
  py -3 -I -B build.py
)
if errorlevel 1 echo Build failed. See output above.
pause
