@echo off
REM QET Analysis Suite Launcher
REM This batch file launches the QET GUI application

echo QET Analysis Suite - Simple GUI
echo ================================
echo.

REM Pick an interpreter for creating the virtual environment
set "BASE_PY=py -3.12"
%BASE_PY% --version >nul 2>&1
if errorlevel 1 set "BASE_PY=py -3"
%BASE_PY% --version >nul 2>&1
if errorlevel 1 set "BASE_PY=python"

REM Check that the virtual environment exists AND actually runs.
REM A .venv copied from another machine (e.g. via OneDrive) has a python.exe
REM that exists but points at a base interpreter path that isn't here.
set "NEED_VENV="
if not exist ".venv\Scripts\python.exe" (
    set "NEED_VENV=1"
) else (
    ".venv\Scripts\python.exe" -c "pass" >nul 2>&1
    if errorlevel 1 set "NEED_VENV=1"
)

if defined NEED_VENV (
    if exist ".venv" (
        echo Existing virtual environment is broken ^(wrong machine or missing base Python^).
        echo Removing and recreating...
        rmdir /s /q ".venv"
    ) else (
        echo Virtual environment not found. Creating...
    )
    %BASE_PY% -m venv .venv
    if errorlevel 1 (
        echo Failed to create virtual environment.
        echo Please ensure Python is installed and accessible.
        pause
        exit /b 1
    )
)

REM Activate virtual environment and install dependencies
echo Checking dependencies...
".venv\Scripts\python.exe" -c "import pandas" 2>nul
if errorlevel 1 (
    echo Installing pandas...
    ".venv\Scripts\python.exe" -m pip install pandas
    if errorlevel 1 (
        echo Failed to install pandas.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import PySide6" 2>nul
if errorlevel 1 (
    echo Installing PySide6...
    ".venv\Scripts\python.exe" -m pip install PySide6
    if errorlevel 1 (
        echo Failed to install PySide6.
        echo Falling back to simple GUI...
    )
)

REM Launch the application
echo Starting QET Analysis Suite...
echo.
".venv\Scripts\python.exe" qet_simple_gui.py

REM Check if application closed with error
if errorlevel 1 (
    echo.
    echo Application closed with error.
    pause
)
