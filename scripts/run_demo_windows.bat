@echo off
REM Quick demo launcher for Windows

echo ================================================================
echo    Genesis Generative Engine - Demo Launcher  
echo ================================================================
echo.

REM Get script directory
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..

REM Check if Genesis is installed
python -c "import genesis" >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Genesis is not installed
    echo Please run setup_genesis_windows.bat first
    pause
    exit /b 1
)

echo ✅ Genesis found
echo.

REM Check if generative engine is available
python -c "from genesis.generation import GenerativeEngine; print('Generative Engine available')" >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Generative Engine not available
    echo Please run setup_genesis_windows.bat first
    pause
    exit /b 1
)

echo ✅ Generative Engine available
echo.

echo 🎮 Choose a demo to run:
echo.
echo 1. Basic Demo (examples/generative_engine_demo.py)
echo 2. Interactive Demo (genesis.generation.examples)
echo 3. Test Script (scripts/test_genesis_windows.py)
echo 4. LLM Setup (scripts/setup_llm_windows.py)
echo 5. Exit
echo.

set /p DEMO_CHOICE=Enter your choice (1-5): 

if "%DEMO_CHOICE%"=="1" (
    echo.
    echo 🚀 Running basic demo...
    cd /d "%PROJECT_ROOT%"
    python examples\generative_engine_demo.py
) else if "%DEMO_CHOICE%"=="2" (
    echo.
    echo 🎯 Running interactive demo...
    python -m genesis.generation.examples
) else if "%DEMO_CHOICE%"=="3" (
    echo.
    echo 🧪 Running test script...
    python "%SCRIPT_DIR%test_genesis_windows.py"
) else if "%DEMO_CHOICE%"=="4" (
    echo.
    echo 🤖 Running LLM setup...
    python "%SCRIPT_DIR%setup_llm_windows.py"
) else if "%DEMO_CHOICE%"=="5" (
    echo 👋 Goodbye!
    exit /b 0
) else (
    echo ❌ Invalid choice
    pause
    goto :eof
)

echo.
echo Demo completed!
pause