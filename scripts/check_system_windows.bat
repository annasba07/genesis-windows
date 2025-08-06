@echo off
REM Windows system check for Genesis Generative Engine

echo ================================================================
echo    Genesis Generative Engine - Windows System Check
echo ================================================================
echo.

REM Check Windows version
echo 🪟 Windows Version:
ver
echo.

REM Check Python
echo 🐍 Python Check:
python --version 2>nul
if %errorlevel% neq 0 (
    echo ❌ Python not found in PATH
    echo Please install Python from https://python.org
) else (
    echo ✅ Python found
    python -c "import sys; print(f'Architecture: {sys.maxsize > 2**32 and \"64-bit\" or \"32-bit\"}')"
)
echo.

REM Check pip
echo 📦 Pip Check:
python -m pip --version 2>nul
if %errorlevel% neq 0 (
    echo ❌ Pip not available
) else (
    echo ✅ Pip available
)
echo.

REM Check Git
echo 🔧 Git Check:
git --version 2>nul
if %errorlevel% neq 0 (
    echo ⚠️  Git not found (optional but recommended)
    echo Download from: https://git-scm.com/download/windows
) else (
    echo ✅ Git available
)
echo.

REM Check CUDA (optional)
echo 🎮 CUDA Check:
nvidia-smi >nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️  NVIDIA GPU/CUDA not detected (CPU backend will be used)
) else (
    echo ✅ NVIDIA GPU detected
    nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader,nounits 2>nul
)
echo.

REM Check available disk space
echo 💾 Disk Space Check:
for /f "tokens=3" %%a in ('dir C:\ ^| find "bytes free"') do set FREE_BYTES=%%a
set /a FREE_GB=%FREE_BYTES:~0,-9%
if %FREE_GB% LSS 5 (
    echo ⚠️  Low disk space: %FREE_GB%GB free (Genesis needs at least 5GB)
) else (
    echo ✅ Sufficient disk space: %FREE_GB%GB free
)
echo.

REM Check Visual C++ Redistributable
echo 🔧 Visual C++ Redistributable Check:
reg query "HKLM\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64" >nul 2>&1
if %errorlevel% neq 0 (
    echo ⚠️  Visual C++ Redistributable not detected
    echo Some packages may need it: https://aka.ms/vs/17/release/vc_redist.x64.exe
) else (
    echo ✅ Visual C++ Redistributable found
)
echo.

REM Check Python packages
echo 📚 Python Packages Check:
python -c "
import subprocess
import sys

packages = ['torch', 'numpy', 'scipy', 'taichi', 'genesis']
for pkg in packages:
    try:
        __import__(pkg)
        print(f'✅ {pkg}')
    except ImportError:
        print(f'❌ {pkg} (not installed)')
" 2>nul

echo.

REM Check Generative Engine
echo 🧠 Generative Engine Check:
python -c "
try:
    from genesis.generation import GenerativeEngine
    engine = GenerativeEngine()
    status = engine.get_engine_status()
    print(f'✅ Generative Engine available')
    print(f'   LLM Available: {status[\"llm_available\"]}')
    if status['llm_available']:
        provider_info = status['llm_provider']
        print(f'   Provider: {provider_info[\"provider\"]}')
        print(f'   Model: {provider_info[\"model\"]}')
except ImportError:
    print('❌ Generative Engine not available')
except Exception as e:
    print(f'⚠️  Generative Engine error: {e}')
" 2>nul

echo.

REM Check environment variables
echo 🔑 Environment Variables Check:
if defined OPENAI_API_KEY (
    echo ✅ OPENAI_API_KEY is set
) else (
    echo ❌ OPENAI_API_KEY not set
)

if defined ANTHROPIC_API_KEY (
    echo ✅ ANTHROPIC_API_KEY is set  
) else (
    echo ❌ ANTHROPIC_API_KEY not set
)

if not defined OPENAI_API_KEY if not defined ANTHROPIC_API_KEY (
    echo ⚠️  No LLM API keys found - you'll need at least one for generation
)
echo.

REM Check Windows features
echo 🔧 Windows Features Check:

REM Windows Subsystem for Linux (optional)
dism /online /get-features | find "Microsoft-Windows-Subsystem-Linux" | find "Enabled" >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ WSL available (optional)
) else (
    echo ⚠️  WSL not enabled (optional)
)

REM Windows Terminal (recommended)
where wt >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Windows Terminal available
) else (
    echo ⚠️  Windows Terminal not found (install from Microsoft Store)
)

echo.
echo 📊 System Check Complete!
echo.
echo If you see any ❌ errors for required components, please install them.
echo ⚠️  warnings are for optional components that can enhance your experience.
echo.

pause