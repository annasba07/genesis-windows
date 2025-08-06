@echo off
REM Genesis Generative Engine - Complete Windows Setup

setlocal EnableDelayedExpansion

echo ================================================================
echo    Genesis Generative Engine - Complete Windows Setup
echo ================================================================
echo.

REM Get script directory
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..

echo 🏠 Project root: %PROJECT_ROOT%
echo.

REM Check Python
echo 🐍 Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is not installed or not in PATH
    echo.
    echo Please install Python 3.8+ from https://python.org
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

python --version
echo ✅ Python found
echo.

REM Check if we're in a virtual environment
echo 🔍 Checking virtual environment...
if defined VIRTUAL_ENV (
    echo ✅ Virtual environment active: %VIRTUAL_ENV%
) else (
    echo ⚠️  No virtual environment detected
    echo.
    echo It's recommended to use a virtual environment.
    echo Would you like to create one? (y/n)
    set /p CREATE_VENV=
    
    if /i "!CREATE_VENV!"=="y" (
        echo 📦 Creating virtual environment...
        python -m venv "%PROJECT_ROOT%\venv"
        
        echo 🔌 Activating virtual environment...
        call "%PROJECT_ROOT%\venv\Scripts\activate.bat"
        
        echo ✅ Virtual environment created and activated
    )
)
echo.

REM Upgrade pip
echo 📦 Upgrading pip...
python -m pip install --upgrade pip
echo.

REM Install Genesis dependencies
echo 🏗️  Installing Genesis and dependencies...
echo This may take several minutes...
echo.

REM Core dependencies
python -m pip install --upgrade torch torchvision
python -m pip install --upgrade numpy>=1.26.4
python -m pip install --upgrade scipy>=1.14
python -m pip install --upgrade taichi>=1.7.2
python -m pip install --upgrade trimesh
python -m pip install --upgrade "mujoco>=3.3.0,<3.4.0"

REM Genesis itself (if installing from PyPI)
REM python -m pip install genesis-world

REM If installing from source (current directory)
echo 🔧 Installing Genesis from source...
cd /d "%PROJECT_ROOT%"
python -m pip install -e .

echo.
echo 🧠 Setting up Generative Engine dependencies...

REM Ask about LLM providers
echo.
echo Which LLM provider would you like to set up?
echo 1. OpenAI (recommended)
echo 2. Anthropic Claude  
echo 3. Both OpenAI and Anthropic
echo 4. Skip (use local models only)
echo.
set /p LLM_CHOICE=Enter your choice (1-4): 

if "!LLM_CHOICE!"=="1" (
    python -m pip install openai
    echo ✅ OpenAI package installed
) else if "!LLM_CHOICE!"=="2" (
    python -m pip install anthropic
    echo ✅ Anthropic package installed
) else if "!LLM_CHOICE!"=="3" (
    python -m pip install openai anthropic
    echo ✅ OpenAI and Anthropic packages installed
) else (
    echo ⏭️  Skipping LLM packages
)

REM Install other optional dependencies
python -m pip install requests pydantic>=2.7.1

echo.
echo 🧪 Running installation test...
python "%SCRIPT_DIR%install_windows.py" --test-only

if %errorlevel% neq 0 (
    echo ❌ Installation test failed
    echo Please check the error messages above
    pause
    exit /b 1
)

echo.
echo 🎉 Installation completed successfully!
echo.
echo Next steps:
echo 1. Set up your LLM API keys (run: python scripts\setup_llm_windows.py)
echo 2. Test the installation (run: python scripts\test_genesis_windows.py)  
echo 3. Try the demo (run: python examples\generative_engine_demo.py)
echo.
echo 📚 Documentation: genesis\generation\README.md
echo.

REM Ask if user wants to set up LLM now
echo Would you like to set up LLM providers now? (y/n)
set /p SETUP_LLM=
if /i "!SETUP_LLM!"=="y" (
    echo.
    echo 🤖 Launching LLM setup...
    python "%SCRIPT_DIR%setup_llm_windows.py"
)

echo.
echo Setup complete! 🎊
pause