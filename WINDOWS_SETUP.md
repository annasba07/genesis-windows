# 🪟 Genesis Generative Engine - Windows Setup Guide

Complete guide for setting up the Genesis Generative Engine on Windows systems.

## 🚀 Quick Start (Recommended)

### Option 1: Automatic Setup
1. **Run the automated installer:**
   ```cmd
   # Double-click or run from Command Prompt
   scripts\setup_genesis_windows.bat
   ```

2. **Follow the prompts** to install dependencies and set up LLM providers

3. **Test the installation:**
   ```cmd
   scripts\run_demo_windows.bat
   ```

### Option 2: Manual Setup
If you prefer manual control or the automatic setup fails:

```cmd
# 1. Check system compatibility
scripts\check_system_windows.bat

# 2. Install Python dependencies
python scripts\install_windows.py

# 3. Set up LLM providers
python scripts\setup_llm_windows.py

# 4. Test installation
python scripts\test_genesis_windows.py
```

## 📋 System Requirements

### Required
- **Windows 10/11** (64-bit recommended)
- **Python 3.8+** with pip
- **5GB+ free disk space**
- **4GB+ RAM** (8GB+ recommended)

### Optional but Recommended
- **Git** for development features
- **Visual C++ Redistributable** for some packages
- **NVIDIA GPU** with CUDA for better performance
- **Windows Terminal** for better command-line experience

## 🛠️ Detailed Installation Steps

### Step 1: Check System Compatibility

Run the system checker to ensure your Windows system is ready:

```cmd
cd C:\path\to\Genesis
scripts\check_system_windows.bat
```

This will check:
- Windows version and architecture
- Python installation and version
- Available disk space
- CUDA/GPU availability
- Required system components

### Step 2: Install Python Dependencies

#### Automatic Installation
```cmd
scripts\install_windows.bat
```

#### Manual Installation
```cmd
# Core Genesis dependencies
pip install --user --upgrade torch torchvision
pip install --user --upgrade numpy>=1.26.4 scipy>=1.14
pip install --user --upgrade taichi>=1.7.2 trimesh
pip install --user --upgrade "mujoco>=3.3.0,<3.4.0"

# Generative Engine dependencies
pip install --user --upgrade openai anthropic  # Choose based on your LLM provider
pip install --user --upgrade requests pydantic>=2.7.1

# Install Genesis itself
pip install --user -e .
```

### Step 3: Set Up LLM Providers

The Generative Engine supports multiple LLM providers:

#### Option A: OpenAI (Recommended)
```cmd
# Run interactive setup
python scripts\setup_llm_windows.py

# Or set manually:
# 1. Get API key from https://platform.openai.com/api-keys
# 2. Set environment variable:
#    - Press Win+R, type 'sysdm.cpl', press Enter
#    - Click 'Environment Variables'
#    - Add: OPENAI_API_KEY = your-api-key-here
```

#### Option B: Anthropic Claude
```cmd
# 1. Get API key from https://console.anthropic.com/
# 2. Set environment variable: ANTHROPIC_API_KEY = your-api-key-here
```

#### Option C: Local Models (Ollama)
```cmd
# 1. Download Ollama from https://ollama.ai/download
# 2. Install and run: ollama serve
# 3. Install a model: ollama pull codellama:7b
```

### Step 4: Test Installation

```cmd
# Quick test
python -c "import genesis as gs; print('Genesis ready!')"

# Comprehensive test
python scripts\test_genesis_windows.py

# Interactive demo
python scripts\run_demo_windows.bat
```

## 🎯 Usage Examples

### Basic Generation
```python
import genesis as gs

# Initialize Genesis
gs.init()

# Generate a simple simulation
scene = gs.generate("A bouncy ball falling onto a table")

# Generate with specific parameters
scene = gs.generate(
    "A robotic arm picking up a red cube",
    show_viewer=True,
    simulation_steps=1000
)
```

### Advanced Multi-Physics
```python
complex_description = """
A Franka robotic arm positioned next to a container.
Water is being poured from above into the container
while sand particles are already inside.
A piece of cloth partially covers the container opening.
The setup is on a wooden table with realistic lighting.
"""

scene = gs.generate(complex_description, simulation_steps=2000)
```

### Interactive Demo
```cmd
# Run the interactive CLI demo
python -m genesis.generation.examples
```

## 🔧 Troubleshooting

### Common Windows Issues

#### Issue: "Python not found"
**Solution:**
```cmd
# Make sure Python is in PATH
# Reinstall Python from https://python.org
# Check "Add Python to PATH" during installation
```

#### Issue: "Genesis import failed"
**Solution:**
```cmd
# Check if Genesis is installed
pip show genesis-world

# Reinstall if needed
pip uninstall genesis-world
pip install genesis-world
```

#### Issue: "No LLM provider available"
**Solution:**
```cmd
# Check environment variables
echo %OPENAI_API_KEY%
echo %ANTHROPIC_API_KEY%

# Set up API keys using
python scripts\setup_llm_windows.py
```

#### Issue: "Firewall blocking local LLM"
**Solution:**
```cmd
# If using Ollama, try:
# 1. Allow Ollama through Windows Firewall
# 2. Or use 127.0.0.1 instead of localhost
# 3. Check Ollama is running: ollama serve
```

#### Issue: "Unicode/encoding errors"
**Solution:**
```cmd
# Set UTF-8 encoding
set PYTHONIOENCODING=utf-8

# Or add to environment variables permanently
```

#### Issue: "Long path errors"
**Solution:**
```cmd
# Enable long paths in Windows:
# 1. Run as Administrator: gpedit.msc
# 2. Go to: Computer Config > Administrative Templates > System > Filesystem
# 3. Enable "Enable Win32 long paths"
```

### Performance Issues

#### Slow Generation
- Use GPU backend: `gs.init(backend=gs.gpu)`
- Reduce simulation complexity
- Use simpler LLM models (Claude Haiku vs GPT-4)

#### Memory Issues
- Close other applications
- Use CPU backend if GPU memory is limited
- Reduce simulation steps: `simulation_steps=500`

### Development Issues

#### Package Conflicts
```cmd
# Create a clean virtual environment
python -m venv genesis_env
genesis_env\Scripts\activate.bat
pip install genesis-world
```

#### Missing Visual C++ Redistributable
```cmd
# Download and install from:
# https://aka.ms/vs/17/release/vc_redist.x64.exe
```

## 🎨 Windows-Specific Features

### Batch Scripts
- `setup_genesis_windows.bat` - Complete automated setup
- `run_demo_windows.bat` - Quick demo launcher
- `check_system_windows.bat` - System compatibility checker

### Registry Integration
The LLM setup script can automatically set Windows environment variables through the registry.

### Windows Terminal Integration
Enhanced command-line experience with colors and Unicode support.

### Firewall Configuration
Automatic detection and handling of Windows Firewall restrictions for local LLM providers.

## 📁 Windows File Structure

```
Genesis/
├── scripts/
│   ├── setup_genesis_windows.bat    # Main setup script
│   ├── install_windows.py           # Python installer
│   ├── setup_llm_windows.py         # LLM configuration
│   ├── check_system_windows.bat     # System checker
│   └── run_demo_windows.bat         # Demo launcher
├── genesis/
│   └── generation/
│       ├── utils/
│       │   └── windows_compat.py    # Windows compatibility
│       └── windows_test.py          # Windows-specific tests
└── examples/
    └── generative_engine_demo.py    # Demo script
```

## 🆘 Getting Help

### Built-in Diagnostics
```python
# Check Windows compatibility
from genesis.generation.utils import check_windows_dependencies
status = check_windows_dependencies()
print(status)

# Check engine status
from genesis.generation import GenerativeEngine
engine = GenerativeEngine()
print(engine.get_engine_status())
```

### Community Support
- **Genesis Discord:** https://discord.gg/nukCuhB47p
- **GitHub Issues:** https://github.com/Genesis-Embodied-AI/Genesis/issues
- **Documentation:** genesis/generation/README.md

### Log Files
Check these locations for detailed error logs:
- Windows Event Viewer
- Python error traces in console
- Genesis log files (if configured)

## 🎉 Success Indicators

You know everything is working when:

✅ **System Check:** `scripts\check_system_windows.bat` shows all green checkmarks  
✅ **Import Test:** `python -c "import genesis as gs; print('Success!')"` works  
✅ **Generation Test:** `gs.generate("simple test")` creates a scene  
✅ **Demo Runs:** `scripts\run_demo_windows.bat` completes without errors  

## 🚀 Next Steps

Once setup is complete:

1. **Try the Examples:**
   ```cmd
   python examples\generative_engine_demo.py
   ```

2. **Explore Interactive Mode:**
   ```cmd
   python -m genesis.generation.examples
   ```

3. **Create Your First Simulation:**
   ```python
   import genesis as gs
   gs.init()
   scene = gs.generate("Your simulation idea here!")
   ```

4. **Read the Documentation:**
   - `genesis\generation\README.md` - Full API documentation
   - `examples\` - More example scripts
   - Online docs at genesis-world.readthedocs.io

---

**Happy Simulating on Windows! 🎊**