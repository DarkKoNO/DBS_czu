@echo off
rem SQL Trainer - start on Windows (double-click)
rem Finds Python 3: the py launcher, python on PATH, or the Python of ArcGIS Pro.
chcp 65001 >nul
cd /d "%~dp0"
setlocal

set "PYEXE="
py -3 --version >nul 2>nul && set "PYEXE=py -3"
if not defined PYEXE python --version >nul 2>nul && set "PYEXE=python"
if not defined PYEXE (
    for %%P in (
        "%ProgramFiles%\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe"
        "%LOCALAPPDATA%\Programs\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe"
    ) do if not defined PYEXE if exist %%P set PYEXE="%%~P"
)
if not defined PYEXE (
    echo Python 3 was not found.
    echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
    pause
    exit /b 1
)

%PYEXE% start.py %*
if errorlevel 1 (
    echo.
    echo SQL Trainer ended with an error. If Python is missing, install it from https://www.python.org/downloads/
    pause
)
endlocal
