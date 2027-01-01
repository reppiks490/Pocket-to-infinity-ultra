@echo off
setlocal
cd /d "%~dp0"
echo Pocket to Infinity - keep this window open while using Foundry.
where python >nul 2>nul
if errorlevel 1 goto launcher
python -I -B -X utf8 pocket.py foundry serve --port 0 --open
goto done
:launcher
py -3 -I -B -X utf8 pocket.py foundry serve --port 0 --open
:done
if errorlevel 1 (
  echo Pocket could not start. Check that Python 3.11 or newer is available and the ZIP is fully extracted.
  pause
)
endlocal
