@echo off
setlocal
cd /d "%~dp0"
set "VPY=.venv\Scripts\python.exe"
set "CHECK=import sys, tkinter; sys.exit(not ((3,9) <= sys.version_info < (3,15) and sys.maxsize > 2**32))"
set "LOCALPY=%LocalAppData%\Programs\Python\Python313\python.exe"

rem Reuse the private environment if it still works
"%VPY%" -c "%CHECK%" >nul 2>&1 && goto deps
if exist .venv rmdir /s /q .venv

rem Look for a suitable Python already on this PC
set PY=py -3
%PY% -c "%CHECK%" >nul 2>&1 && goto venv
set PY=python
%PY% -c "%CHECK%" >nul 2>&1 && goto venv
set PY="%LOCALPY%"
%PY% -c "%CHECK%" >nul 2>&1 && goto venv

where winget >nul 2>&1 || goto nowinget
echo A suitable Python was not found. Python 3.13 will be installed with WinGet.
echo Continuing accepts the Python and WinGet source license terms.
echo Close this window to cancel.
pause
winget install -e --id Python.Python.3.13 --scope user --accept-package-agreements --accept-source-agreements
%PY% -c "%CHECK%" >nul 2>&1 || goto fail

:venv
echo Creating private environment...
%PY% -m venv .venv || goto fail

:deps
"%VPY%" -c "import faster_whisper" >nul 2>&1 && goto launch
echo Installing dependencies, this can take a few minutes...
"%VPY%" -m pip install -r requirements.txt || goto fail

:launch
start "" ".venv\Scripts\pythonw.exe" transcribe_gui.py
exit /b 0

:nowinget
echo Python was not found and WinGet is not available.
echo Install 64-bit Python 3.13 from https://www.python.org/downloads/ and run this again.
pause
exit /b 1

:fail
echo.
echo Setup failed. See the messages above.
pause
exit /b 1
