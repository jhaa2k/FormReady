@echo off
setlocal
cd /d "%~dp0"
echo Building FormReady for Windows x64...
where py >nul 2>nul
if errorlevel 1 (
    set "PY_CMD=python"
) else (
    set "PY_CMD=py -3.10"
)
%PY_CMD% -c "import sys,struct; assert sys.version_info[:2]==(3,10), 'Python 3.10 is required for this tested build'; assert struct.calcsize('P')==8, 'Install 64-bit Python'"
if errorlevel 1 goto :failed
if not exist ".venv\Scripts\python.exe" (
    %PY_CMD% -m venv .venv
    if errorlevel 1 goto :failed
)
".venv\Scripts\python.exe" -m pip install -r requirements-build.txt
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" -m PyInstaller --onefile --windowed --clean --noconfirm --icon=assets\icon.ico --add-data "assets;assets" --name FormReady --exclude-module pandas --exclude-module numpy main.py
if errorlevel 1 goto :failed
if not exist "dist\FormReady.exe" goto :failed
".venv\Scripts\python.exe" collect_licenses.py
if errorlevel 1 goto :failed
start /wait "" "dist\FormReady.exe" --smoke-test
if errorlevel 1 goto :failed
if not exist "formready-smoke.txt" goto :failed
findstr /B /C:"PASS:" "formready-smoke.txt" >nul
if errorlevel 1 goto :failed
copy /y LICENSE dist >nul
copy /y LICENSE-AGPL dist >nul
copy /y THIRD_PARTY_NOTICES.md dist >nul
copy /y README.md dist >nul
echo Build complete
echo EXE: %CD%\dist\FormReady.exe
for %%I in ("dist\FormReady.exe") do echo Size: %%~zI bytes
echo Run the Windows acceptance checklist before distribution.
exit /b 0
:failed
echo Build failed. Read the error output above.
exit /b 1
