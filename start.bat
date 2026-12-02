@echo off
rem SQL Trainer - start on Windows (double-click)
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 start.py %*
) else (
    python start.py %*
)
if errorlevel 1 (
    echo.
    echo SQL Trainer ended with an error. If Python is missing, install it from https://www.python.org/downloads/
    pause
)
