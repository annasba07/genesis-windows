@echo off
REM Genesis Generative Engine - Windows Installation Batch Script

echo ================================================================
echo    Genesis Generative Engine - Windows Installation
echo ================================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is not installed or not in PATH
    echo.
    echo Please install Python from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

echo ✅ Python found
python --version

echo.
echo 🚀 Starting installation...
echo.

REM Run the Python installation script
python "%~dp0install_windows.py"

echo.
echo Installation script completed.
pause