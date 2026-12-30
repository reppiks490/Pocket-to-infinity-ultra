@echo off
setlocal
where py.exe >nul 2>nul
if errorlevel 1 goto fallback
py -3 -I -B "%~dp0Launch.py"
goto done
:fallback
where python.exe >nul 2>nul
if errorlevel 1 goto missing
python -I -B "%~dp0Launch.py"
goto done
:missing
echo Python 3.10 or later is required to run this launcher.
pause
exit /b 1
:done
if errorlevel 1 pause
