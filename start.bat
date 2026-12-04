@echo off
rem SQL Trainer - start on Windows (double-click)
rem Finds Python 3: the py launcher, python on PATH, or the Python of ArcGIS Pro.
rem When there is none, offers to install it with winget.
rem Options: --update (update without asking), --no-update (skip the update check)
chcp 65001 >nul
cd /d "%~dp0"
setlocal

call :find_python
if not defined PYEXE (
    echo.
    echo Python 3 was not found on this computer.
    echo Python 3 na tomto pocitaci neni nainstalovany.
    where winget >nul 2>nul
    if not errorlevel 1 (
        echo.
        choice /C YAN /M "Install Python 3.12 now (winget)? / Nainstalovat Python 3.12 ted? [Y/A = yes, N = no]"
        if not errorlevel 3 (
            winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
            call :find_python
        )
    )
)
if not defined PYEXE (
    echo.
    echo Install Python 3.11 or newer from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH". Then run start.bat again.
    echo Nainstalujte Python 3.11 nebo novejsi z https://www.python.org/downloads/
    echo a zaskrtnete "Add python.exe to PATH". Pak spustte start.bat znovu.
    pause
    exit /b 1
)

%PYEXE% start.py %*
if errorlevel 1 (
    echo.
    echo SQL Trainer ended with an error - see the messages above.
    echo SQL Trainer skoncil s chybou - viz hlaseni vyse.
    pause
)
endlocal
exit /b 0

:find_python
set "PYEXE="
py -3 --version >nul 2>nul && set "PYEXE=py -3"
if not defined PYEXE python --version >nul 2>nul && set "PYEXE=python"
rem right after a winget install the PATH of this window is not refreshed yet
if not defined PYEXE (
    for %%P in (
        "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
        "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
        "%ProgramFiles%\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe"
        "%LOCALAPPDATA%\Programs\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe"
    ) do if not defined PYEXE if exist %%P set PYEXE="%%~P"
)
exit /b 0
