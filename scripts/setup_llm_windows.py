"""
Windows LLM Setup Helper for Genesis Generative Engine

This script helps Windows users set up their LLM providers (OpenAI, Anthropic, or local models).
"""

import os
import sys
import json
import subprocess
import winreg
from pathlib import Path
from typing import Optional, Dict

def print_header():
    """Print setup header"""
    print("=" * 60)
    print("🤖 Genesis Generative Engine - LLM Setup (Windows)")
    print("=" * 60)
    print()

def check_existing_keys() -> Dict[str, Optional[str]]:
    """Check for existing API keys"""
    keys = {
        'OPENAI_API_KEY': os.environ.get('OPENAI_API_KEY'),
        'ANTHROPIC_API_KEY': os.environ.get('ANTHROPIC_API_KEY')
    }
    
    print("🔍 Checking existing API keys...")
    for key_name, key_value in keys.items():
        status = "✅ Set" if key_value else "❌ Not set"
        print(f"   {key_name}: {status}")
    
    return keys

def set_windows_environment_variable(name: str, value: str, user_level: bool = True) -> bool:
    """Set Windows environment variable using registry"""
    try:
        # Choose registry hive
        if user_level:
            reg_key = winreg.HKEY_CURRENT_USER
            reg_path = "Environment"
        else:
            reg_key = winreg.HKEY_LOCAL_MACHINE
            reg_path = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
        
        # Open registry key
        with winreg.OpenKey(reg_key, reg_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        
        # Notify system of environment change
        import ctypes
        from ctypes import wintypes
        
        HWND_BROADCAST = 0xFFFF
        WM_SETTINGCHANGE = 0x1A
        SMTO_ABORTIFHUNG = 0x0002
        
        user32 = ctypes.windll.user32
        result = ctypes.c_long()
        
        user32.SendMessageTimeoutW(
            HWND_BROADCAST,
            WM_SETTINGCHANGE,
            0,
            "Environment",
            SMTO_ABORTIFHUNG,
            5000,
            ctypes.byref(result)
        )
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to set environment variable: {e}")
        return False

def setup_openai():
    """Set up OpenAI API key"""
    print("\n🔑 OpenAI API Key Setup")
    print("-" * 30)
    
    current_key = os.environ.get('OPENAI_API_KEY')
    if current_key:
        print(f"✅ OpenAI API key already set: {current_key[:8]}...")
        change = input("Do you want to update it? (y/n): ").strip().lower()
        if change != 'y':
            return True
    
    print("To get an OpenAI API key:")
    print("1. Go to https://platform.openai.com/api-keys")
    print("2. Sign in or create account")
    print("3. Click 'Create new secret key'")
    print("4. Copy the key (starts with 'sk-')")
    print()
    
    while True:
        api_key = input("Enter your OpenAI API key (or 'skip' to skip): ").strip()
        
        if api_key.lower() == 'skip':
            return False
        
        if not api_key:
            continue
        
        if not api_key.startswith('sk-'):
            print("⚠️  OpenAI keys usually start with 'sk-'. Are you sure this is correct?")
            confirm = input("Continue anyway? (y/n): ").strip().lower()
            if confirm != 'y':
                continue
        
        # Test the API key
        print("🧪 Testing API key...")
        if test_openai_key(api_key):
            print("✅ API key is valid!")
            
            # Set environment variable
            if set_windows_environment_variable('OPENAI_API_KEY', api_key):
                print("✅ API key saved to Windows environment variables")
                
                # Also set for current session
                os.environ['OPENAI_API_KEY'] = api_key
                return True
            else:
                print("❌ Failed to save API key to environment variables")
                return False
        else:
            print("❌ API key test failed. Please check the key and try again.")

def test_openai_key(api_key: str) -> bool:
    """Test OpenAI API key"""
    try:
        import openai
        client = openai.OpenAI(api_key=api_key)
        
        # Simple test request
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Hello"}],
            max_tokens=5
        )
        return True
        
    except ImportError:
        print("⚠️  OpenAI package not installed. Install with: pip install openai")
        return False
    except Exception as e:
        print(f"❌ API key test failed: {e}")
        return False

def setup_anthropic():
    """Set up Anthropic API key"""
    print("\n🔑 Anthropic API Key Setup")
    print("-" * 30)
    
    current_key = os.environ.get('ANTHROPIC_API_KEY')
    if current_key:
        print(f"✅ Anthropic API key already set: {current_key[:8]}...")
        change = input("Do you want to update it? (y/n): ").strip().lower()
        if change != 'y':
            return True
    
    print("To get an Anthropic API key:")
    print("1. Go to https://console.anthropic.com/")
    print("2. Sign in or create account")
    print("3. Go to API Keys section")
    print("4. Create a new key")
    print("5. Copy the key")
    print()
    
    while True:
        api_key = input("Enter your Anthropic API key (or 'skip' to skip): ").strip()
        
        if api_key.lower() == 'skip':
            return False
        
        if not api_key:
            continue
        
        # Test the API key
        print("🧪 Testing API key...")
        if test_anthropic_key(api_key):
            print("✅ API key is valid!")
            
            # Set environment variable
            if set_windows_environment_variable('ANTHROPIC_API_KEY', api_key):
                print("✅ API key saved to Windows environment variables")
                
                # Also set for current session
                os.environ['ANTHROPIC_API_KEY'] = api_key
                return True
            else:
                print("❌ Failed to save API key to environment variables")
                return False
        else:
            print("❌ API key test failed. Please check the key and try again.")

def test_anthropic_key(api_key: str) -> bool:
    """Test Anthropic API key"""
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        
        # Simple test request
        response = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=5,
            messages=[{"role": "user", "content": "Hello"}]
        )
        return True
        
    except ImportError:
        print("⚠️  Anthropic package not installed. Install with: pip install anthropic")
        return False
    except Exception as e:
        print(f"❌ API key test failed: {e}")
        return False

def setup_local_llm():
    """Set up local LLM (Ollama)"""
    print("\n🏠 Local LLM Setup (Ollama)")
    print("-" * 30)
    
    # Check if Ollama is installed
    try:
        result = subprocess.run(['ollama', '--version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"✅ Ollama found: {result.stdout.strip()}")
        else:
            print("❌ Ollama not found")
            install_ollama()
            return
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("❌ Ollama not found")
        install_ollama()
        return
    
    # Check if Ollama is running
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get('models', [])
            print(f"✅ Ollama is running with {len(models)} models")
            
            if models:
                print("Available models:")
                for model in models[:5]:  # Show first 5
                    print(f"  - {model['name']}")
            else:
                print("No models installed. Installing a recommended model...")
                install_recommended_model()
        else:
            print("❌ Ollama is not running")
            start_ollama()
    except Exception:
        print("❌ Cannot connect to Ollama")
        start_ollama()

def install_ollama():
    """Guide user to install Ollama"""
    print("\nTo install Ollama:")
    print("1. Go to https://ollama.ai/download")
    print("2. Download Ollama for Windows")
    print("3. Run the installer")
    print("4. Restart this script")
    
    open_browser = input("\nOpen download page in browser? (y/n): ").strip().lower()
    if open_browser == 'y':
        import webbrowser
        webbrowser.open("https://ollama.ai/download")

def start_ollama():
    """Guide user to start Ollama"""
    print("\nTo start Ollama:")
    print("1. Open Command Prompt")
    print("2. Run: ollama serve")
    print("3. Keep it running in the background")
    print("4. Come back to this script")
    
    input("Press Enter after starting Ollama...")

def install_recommended_model():
    """Install a recommended model for Genesis"""
    print("\n📦 Installing recommended model...")
    
    models = [
        ("codellama:7b", "Code Llama 7B (good for code generation)"),
        ("llama2:7b", "Llama 2 7B (general purpose)"),
        ("mistral:7b", "Mistral 7B (fast and efficient)")
    ]
    
    print("Choose a model to install:")
    for i, (model, desc) in enumerate(models, 1):
        print(f"{i}. {model} - {desc}")
    
    while True:
        choice = input(f"Enter choice (1-{len(models)}): ").strip()
        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(models):
                model_name = models[choice_idx][0]
                break
        except ValueError:
            pass
        print("Invalid choice, please try again.")
    
    print(f"\n⬇️  Installing {model_name}...")
    print("This may take several minutes depending on your internet connection.")
    
    try:
        result = subprocess.run(['ollama', 'pull', model_name], 
                              capture_output=True, text=True, timeout=1800)  # 30 min timeout
        if result.returncode == 0:
            print(f"✅ {model_name} installed successfully!")
            return True
        else:
            print(f"❌ Failed to install {model_name}")
            print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("❌ Installation timed out")
        return False
    except Exception as e:
        print(f"❌ Installation failed: {e}")
        return False

def test_genesis_integration():
    """Test Genesis integration with LLM"""
    print("\n🧪 Testing Genesis Integration")
    print("-" * 30)
    
    try:
        from genesis.generation import GenerativeEngine
        
        engine = GenerativeEngine()
        status = engine.get_engine_status()
        
        print(f"LLM Available: {status['llm_available']}")
        if status['llm_available']:
            provider_info = status['llm_provider']
            print(f"Provider: {provider_info['provider']}")
            print(f"Model: {provider_info['model']}")
            print("✅ Genesis Generative Engine is ready!")
            return True
        else:
            print("❌ No LLM provider available for Genesis")
            return False
            
    except ImportError:
        print("❌ Genesis Generative Engine not installed")
        return False
    except Exception as e:
        print(f"❌ Error testing integration: {e}")
        return False

def main():
    """Main setup function"""
    print_header()
    
    # Check existing setup
    existing_keys = check_existing_keys()
    
    print("\n🛠️  LLM Provider Setup Options:")
    print("1. Set up OpenAI (recommended)")
    print("2. Set up Anthropic Claude") 
    print("3. Set up Local LLM (Ollama)")
    print("4. Set up multiple providers")
    print("5. Test existing setup")
    print("6. Exit")
    
    while True:
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == '1':
            setup_openai()
            break
        elif choice == '2':
            setup_anthropic()
            break
        elif choice == '3':
            setup_local_llm()
            break
        elif choice == '4':
            print("\nSetting up multiple providers...")
            setup_openai()
            setup_anthropic()
            setup_local_llm()
            break
        elif choice == '5':
            test_genesis_integration()
            break
        elif choice == '6':
            print("👋 Goodbye!")
            return
        else:
            print("Please enter a number from 1-6")
    
    # Final test
    if choice in ['1', '2', '3', '4']:
        print("\n" + "="*50)
        test_genesis_integration()
    
    print("\n🎉 Setup Complete!")
    print("\nNext steps:")
    print("1. Restart your command prompt/IDE to reload environment variables")
    print("2. Try the Genesis Generative Engine:")
    print("   python -c \"import genesis as gs; print(gs.generate('hello world'))\"")
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()