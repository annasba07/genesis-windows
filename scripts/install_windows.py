"""
Windows Installation Script for Genesis Generative Engine

This script helps set up the Genesis Generative Engine on Windows systems,
handling common compatibility issues and dependency installation.
"""

import os
import sys
import subprocess
import json
from pathlib import Path
from typing import List, Dict, Optional

def print_header():
    """Print installation header"""
    print("=" * 60)
    print("🪟 Genesis Generative Engine - Windows Installation")
    print("=" * 60)
    print()

def check_python_version():
    """Check if Python version is compatible"""
    print("🐍 Checking Python version...")
    
    version = sys.version_info
    if version < (3, 8):
        print(f"❌ Python {version.major}.{version.minor} is too old!")
        print("   Genesis requires Python 3.8 or higher.")
        print("   Please install a newer Python version from https://python.org")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
    return True

def check_git():
    """Check if Git is available"""
    print("🔧 Checking for Git...")
    
    try:
        result = subprocess.run(['git', '--version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"✅ {result.stdout.strip()}")
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    print("⚠️  Git not found. Some features may not work.")
    print("   Download from: https://git-scm.com/download/windows")
    return False

def install_package(package: str, display_name: str = None) -> bool:
    """Install a Python package"""
    if display_name is None:
        display_name = package
    
    print(f"📦 Installing {display_name}...")
    
    try:
        # Use --user flag for Windows to avoid permission issues
        cmd = [sys.executable, '-m', 'pip', 'install', '--user', '--upgrade', package]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print(f"✅ {display_name} installed successfully")
            return True
        else:
            print(f"❌ Failed to install {display_name}")
            print(f"   Error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"❌ Installation of {display_name} timed out")
        return False
    except Exception as e:
        print(f"❌ Error installing {display_name}: {e}")
        return False

def install_genesis_dependencies():
    """Install Genesis core dependencies"""
    print("\n🏗️  Installing Genesis Dependencies")
    print("-" * 40)
    
    core_packages = [
        ('torch', 'PyTorch'),
        ('numpy>=1.26.4', 'NumPy'),
        ('scipy>=1.14', 'SciPy'),
        ('taichi>=1.7.2', 'Taichi'),
        ('trimesh', 'Trimesh'),
        ('mujoco>=3.3.0,<3.4.0', 'MuJoCo'),
    ]
    
    success_count = 0
    for package, name in core_packages:
        if install_package(package, name):
            success_count += 1
    
    print(f"\n📊 Core dependencies: {success_count}/{len(core_packages)} installed")
    return success_count == len(core_packages)

def install_generative_dependencies():
    """Install Generative Engine dependencies"""
    print("\n🧠 Installing Generative Engine Dependencies")
    print("-" * 40)
    
    print("Choose your LLM provider(s):")
    print("1. OpenAI (recommended)")
    print("2. Anthropic Claude")
    print("3. Both")
    print("4. Skip (use local models only)")
    
    while True:
        choice = input("\nEnter your choice (1-4): ").strip()
        if choice in ['1', '2', '3', '4']:
            break
        print("Please enter 1, 2, 3, or 4")
    
    packages_to_install = []
    
    if choice in ['1', '3']:
        packages_to_install.append(('openai', 'OpenAI'))
    
    if choice in ['2', '3']:
        packages_to_install.append(('anthropic', 'Anthropic'))
    
    # Optional packages
    optional_packages = [
        ('requests', 'Requests (for local LLMs)'),
        ('pydantic>=2.7.1', 'Pydantic'),
    ]
    
    packages_to_install.extend(optional_packages)
    
    success_count = 0
    for package, name in packages_to_install:
        if install_package(package, name):
            success_count += 1
    
    print(f"\n📊 Generative dependencies: {success_count}/{len(packages_to_install)} installed")
    return success_count > 0

def setup_environment_variables():
    """Help user set up environment variables"""
    print("\n🔧 Environment Variables Setup")
    print("-" * 40)
    
    # Check for existing API keys
    openai_key = os.environ.get('OPENAI_API_KEY')
    anthropic_key = os.environ.get('ANTHROPIC_API_KEY')
    
    print("API Key Status:")
    print(f"  OpenAI API Key: {'✅ Set' if openai_key else '❌ Not set'}")
    print(f"  Anthropic API Key: {'✅ Set' if anthropic_key else '❌ Not set'}")
    
    if not openai_key and not anthropic_key:
        print("\n⚠️  No API keys found!")
        print("To use the Generative Engine, you need at least one API key.")
        print("\nTo set up API keys:")
        print("1. Get API key from OpenAI (https://platform.openai.com/api-keys)")
        print("   or Anthropic (https://console.anthropic.com/)")
        print("2. Add to Windows environment variables:")
        print("   - Press Win+R, type 'sysdm.cpl', press Enter")
        print("   - Click 'Environment Variables'")
        print("   - Add new variable:")
        print("     Name: OPENAI_API_KEY (or ANTHROPIC_API_KEY)")
        print("     Value: your-api-key-here")
        print("3. Restart your command prompt/IDE")
        
        input("\nPress Enter after setting up your API keys...")

def create_test_script():
    """Create a test script to verify installation"""
    test_script = '''"""
Genesis Generative Engine - Windows Test Script
"""

import sys
import os

def test_imports():
    """Test basic imports"""
    print("🧪 Testing imports...")
    
    try:
        import genesis as gs
        print("✅ Genesis imported successfully")
    except ImportError as e:
        print(f"❌ Genesis import failed: {e}")
        return False
    
    try:
        from genesis.generation import GenerativeEngine
        print("✅ Generative Engine imported successfully")
    except ImportError as e:
        print(f"❌ Generative Engine import failed: {e}")
        return False
    
    return True

def test_llm_providers():
    """Test LLM provider availability"""
    print("\\n🤖 Testing LLM providers...")
    
    from genesis.generation import LLMInterface
    
    interface = LLMInterface()
    if interface.is_available():
        provider_info = interface.get_provider_info()
        print(f"✅ LLM provider available: {provider_info['provider']}")
        return True
    else:
        print("❌ No LLM provider available")
        print("   Make sure you have API keys set up or Ollama running")
        return False

def test_basic_generation():
    """Test basic generation without execution"""
    print("\\n🎯 Testing code generation...")
    
    try:
        from genesis.generation import GenerativeEngine
        
        engine = GenerativeEngine()
        if not engine.llm_interface.is_available():
            print("⚠️  Skipping generation test - no LLM provider")
            return True
        
        # Test code-only generation (safe)
        code = engine.generate_code_only("A simple bouncing ball")
        
        if code and len(code) > 50:
            print("✅ Code generation working")
            print(f"   Generated {len(code.split('\\n'))} lines of code")
            return True
        else:
            print("❌ Code generation failed")
            return False
            
    except Exception as e:
        print(f"❌ Generation test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🪟 Genesis Generative Engine - Windows Test")
    print("=" * 50)
    
    tests = [
        ("Basic Imports", test_imports),
        ("LLM Providers", test_llm_providers), 
        ("Code Generation", test_basic_generation)
    ]
    
    passed = 0
    for test_name, test_func in tests:
        print(f"\\n📋 {test_name}")
        print("-" * 30)
        
        if test_func():
            passed += 1
    
    print(f"\\n📊 Test Results: {passed}/{len(tests)} passed")
    
    if passed == len(tests):
        print("🎉 All tests passed! Genesis Generative Engine is ready to use.")
        print("\\nTry running:")
        print("   python -c \\"import genesis as gs; gs.init(); print('Genesis ready!')\\"")
    else:
        print("⚠️  Some tests failed. Check the error messages above.")
        print("   You may need to install missing dependencies or set up API keys.")

if __name__ == "__main__":
    main()
'''
    
    script_path = Path("test_genesis_windows.py")
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(test_script)
    
    print(f"\n📝 Created test script: {script_path}")
    print("   Run 'python test_genesis_windows.py' to verify installation")

def show_next_steps():
    """Show next steps after installation"""
    print("\n🎉 Installation Complete!")
    print("=" * 40)
    print("Next steps:")
    print("1. Restart your command prompt/IDE")
    print("2. Set up API keys (if not done already)")
    print("3. Run the test script: python test_genesis_windows.py")
    print("4. Try the demo: python examples/generative_engine_demo.py")
    print()
    print("📚 Documentation:")
    print("   genesis/generation/README.md")
    print()
    print("🆘 Need help?")
    print("   - Check Windows compatibility: genesis.generation.utils.check_windows_dependencies()")
    print("   - Join Genesis Discord: https://discord.gg/nukCuhB47p")

def main():
    """Main installation function"""
    
    # Check for test-only mode
    if len(sys.argv) > 1 and sys.argv[1] == '--test-only':
        # Just run tests, don't do full installation
        try:
            import genesis
            print("✅ Genesis available")
            
            from genesis.generation import GenerativeEngine
            print("✅ Generative Engine available")
            
            engine = GenerativeEngine()
            status = engine.get_engine_status()
            print(f"✅ Engine status: LLM available = {status['llm_available']}")
            
            return
        except ImportError as e:
            print(f"❌ Import failed: {e}")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Test failed: {e}")
            sys.exit(1)
    
    print_header()
    
    # Check system requirements
    if not check_python_version():
        input("Press Enter to exit...")
        return
    
    check_git()
    
    # Install dependencies
    genesis_ok = install_genesis_dependencies()
    generative_ok = install_generative_dependencies()
    
    if not genesis_ok:
        print("\n❌ Genesis core dependencies failed to install.")
        print("   You may need to install them manually.")
    
    if not generative_ok:
        print("\n❌ Some generative dependencies failed to install.")
        print("   The engine may work with limited functionality.")
    
    # Set up environment
    setup_environment_variables()
    
    # Create test script
    create_test_script()
    
    # Show next steps
    show_next_steps()
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()