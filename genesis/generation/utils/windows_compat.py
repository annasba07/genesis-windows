"""
Windows compatibility utilities for Genesis Generative Engine.
"""

import os
import sys
import platform
from pathlib import Path
from typing import Optional, Union

def is_windows() -> bool:
    """Check if running on Windows"""
    return platform.system().lower() == 'windows'

def get_safe_path(path: Union[str, Path]) -> str:
    """Convert path to Windows-safe format"""
    if path is None:
        return None
    
    # Convert to Path object for cross-platform handling
    safe_path = Path(path)
    
    # On Windows, ensure we use forward slashes for Genesis compatibility
    # but keep native paths for file operations
    return str(safe_path).replace('\\', '/')

def get_native_path(path: Union[str, Path]) -> str:
    """Convert path to native Windows format for file operations"""
    if path is None:
        return None
    
    return str(Path(path))

def get_genesis_assets_path() -> str:
    """Get Genesis assets path in Windows-compatible format"""
    try:
        import genesis as gs
        assets_dir = gs.utils.get_assets_dir()
        return get_safe_path(assets_dir)
    except:
        # Fallback to relative path
        current_dir = Path(__file__).parent.parent.parent
        assets_dir = current_dir / "assets"
        return get_safe_path(assets_dir)

def fix_urdf_path(urdf_path: str) -> str:
    """Fix URDF paths for Windows compatibility"""
    if not urdf_path:
        return urdf_path
    
    # Convert backslashes to forward slashes for Genesis
    fixed_path = urdf_path.replace('\\', '/')
    
    # If it's a relative path starting with assets/, make it absolute
    if fixed_path.startswith('assets/'):
        assets_dir = get_genesis_assets_path()
        fixed_path = f"{assets_dir}/{fixed_path[7:]}"  # Remove 'assets/' prefix
    
    return fixed_path

def get_temp_dir() -> str:
    """Get a temporary directory that works on Windows"""
    import tempfile
    temp_dir = tempfile.gettempdir()
    return get_safe_path(temp_dir)

def ensure_directory(path: Union[str, Path]) -> str:
    """Ensure directory exists, create if necessary"""
    native_path = get_native_path(path)
    os.makedirs(native_path, exist_ok=True)
    return get_safe_path(path)

def get_executable_extension() -> str:
    """Get executable extension for current platform"""
    return '.exe' if is_windows() else ''

def get_python_executable() -> str:
    """Get the Python executable path"""
    return sys.executable

def fix_environment_variables():
    """Fix common Windows environment variable issues"""
    
    # Fix CUDA paths if they exist
    if 'CUDA_PATH' in os.environ:
        cuda_path = os.environ['CUDA_PATH']
        os.environ['CUDA_PATH'] = get_native_path(cuda_path)
    
    # Ensure PATH uses native separators
    if 'PATH' in os.environ:
        path_entries = os.environ['PATH'].split(os.pathsep)
        fixed_entries = [get_native_path(entry) for entry in path_entries]
        os.environ['PATH'] = os.pathsep.join(fixed_entries)
    
    # Set encoding to UTF-8 if not set
    if 'PYTHONIOENCODING' not in os.environ:
        os.environ['PYTHONIOENCODING'] = 'utf-8'

def setup_windows_console():
    """Setup Windows console for better output"""
    if not is_windows():
        return
    
    try:
        # Enable ANSI color codes on Windows 10+
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
    except:
        pass  # Ignore if this fails on older Windows versions

def get_windows_long_path_prefix() -> str:
    """Get Windows long path prefix for paths > 260 characters"""
    return '\\\\?\\' if is_windows() else ''

def handle_long_paths(path: str) -> str:
    """Handle Windows long path limitations"""
    if not is_windows():
        return path
    
    native_path = get_native_path(path)
    
    # If path is longer than 260 characters, use long path prefix
    if len(native_path) > 260:
        if not native_path.startswith('\\\\?\\'):
            return f'\\\\?\\{native_path}'
    
    return native_path

def check_windows_dependencies() -> dict:
    """Check Windows-specific dependencies and requirements"""
    
    issues = []
    recommendations = []
    
    if not is_windows():
        return {"issues": [], "recommendations": [], "compatible": True}
    
    # Check Python version
    python_version = sys.version_info
    if python_version < (3, 8):
        issues.append(f"Python {python_version.major}.{python_version.minor} is too old. Python 3.8+ recommended.")
    
    # Check for Visual C++ Redistributable (needed for some packages)
    try:
        import ctypes
        try:
            ctypes.CDLL('msvcr120.dll')
        except OSError:
            recommendations.append("Install Visual C++ Redistributable 2013 for better compatibility")
    except:
        pass
    
    # Check for Windows SDK (useful for compilation)
    windows_sdk_paths = [
        r"C:\Program Files (x86)\Windows Kits\10",
        r"C:\Program Files\Windows Kits\10"
    ]
    
    has_windows_sdk = any(os.path.exists(path) for path in windows_sdk_paths)
    if not has_windows_sdk:
        recommendations.append("Consider installing Windows SDK for development tools")
    
    # Check available disk space
    try:
        import shutil
        total, used, free = shutil.disk_usage("C:\\")
        free_gb = free // (1024**3)
        if free_gb < 5:
            issues.append(f"Low disk space: {free_gb}GB free. Genesis requires at least 5GB.")
    except:
        pass
    
    # Check PATH length (Windows has limits)
    path_length = len(os.environ.get('PATH', ''))
    if path_length > 2000:
        recommendations.append("PATH environment variable is very long, may cause issues")
    
    return {
        "issues": issues,
        "recommendations": recommendations,
        "compatible": len(issues) == 0,
        "python_version": f"{python_version.major}.{python_version.minor}.{python_version.micro}",
        "windows_version": platform.release(),
        "architecture": platform.architecture()[0]
    }

# Initialize Windows compatibility on import
if is_windows():
    fix_environment_variables()
    setup_windows_console()