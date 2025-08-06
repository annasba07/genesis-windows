"""
Secure Code Executor for Genesis Generative Engine

This module provides a hardened, sandboxed environment for executing
LLM-generated code with comprehensive security controls.
"""

import ast
import sys
import os
import signal
try:
    import resource
except ImportError:
    # Windows doesn't have the resource module
    resource = None
import tempfile
import subprocess
import threading
import time
from typing import Dict, List, Optional, Any, Tuple, Set
from contextlib import contextmanager
from io import StringIO

import genesis as gs

class SecurityError(Exception):
    """Raised when code violates security policies"""
    pass

class ResourceLimitError(Exception):
    """Raised when code exceeds resource limits"""
    pass

class CodeValidator:
    """Validates generated code for security and safety"""
    
    # Allowed imports - whitelist approach
    ALLOWED_IMPORTS = {
        'genesis', 'gs', 'numpy', 'np', 'math', 'time', 'random'
    }
    
    # Dangerous functions/attributes - blacklist
    DANGEROUS_FUNCTIONS = {
        'exec', 'eval', 'compile', '__import__', 'open', 'file',
        'input', 'raw_input', 'reload', 'vars', 'locals', 'globals',
        'dir', 'hasattr', 'getattr', 'setattr', 'delattr',
        'isinstance', 'issubclass', 'callable', 'classmethod', 'staticmethod',
        'super', 'property', 'slice', 'buffer', 'memoryview'
    }
    
    # Dangerous modules
    DANGEROUS_MODULES = {
        'os', 'sys', 'subprocess', 'socket', 'urllib', 'httplib',
        'ftplib', 'telnetlib', 'poplib', 'imaplib', 'smtplib',
        'pickle', 'cPickle', 'marshal', 'shelve', 'anydbm',
        'ctypes', 'threading', 'multiprocessing', 'signal'
    }
    
    def __init__(self):
        self.violations = []
    
    def validate_ast(self, code: str) -> Tuple[bool, List[str]]:
        """Validate code using AST analysis"""
        self.violations = []
        
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return False, [f"Syntax error: {e}"]
        
        self._check_node(tree)
        
        return len(self.violations) == 0, self.violations
    
    def _check_node(self, node: ast.AST):
        """Recursively check AST nodes for security violations"""
        
        # Check imports
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            self._check_import(node)
        
        # Check function calls
        elif isinstance(node, ast.Call):
            self._check_function_call(node)
        
        # Check attribute access
        elif isinstance(node, ast.Attribute):
            self._check_attribute_access(node)
        
        # Check subscript access (could be used for code injection)
        elif isinstance(node, ast.Subscript):
            self._check_subscript_access(node)
        
        # Recursively check child nodes
        for child in ast.iter_child_nodes(node):
            self._check_node(child)
    
    def _check_import(self, node: ast.AST):
        """Check import statements"""
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = alias.name.split('.')[0]
                if module_name in self.DANGEROUS_MODULES:
                    self.violations.append(f"Dangerous import: {module_name}")
                elif module_name not in self.ALLOWED_IMPORTS:
                    self.violations.append(f"Unauthorized import: {module_name}")
        
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                module_name = node.module.split('.')[0]
                if module_name in self.DANGEROUS_MODULES:
                    self.violations.append(f"Dangerous import from: {module_name}")
                elif module_name not in self.ALLOWED_IMPORTS:
                    self.violations.append(f"Unauthorized import from: {module_name}")
    
    def _check_function_call(self, node: ast.Call):
        """Check function calls for dangerous operations"""
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            if func_name in self.DANGEROUS_FUNCTIONS:
                self.violations.append(f"Dangerous function call: {func_name}")
    
    def _check_attribute_access(self, node: ast.Attribute):
        """Check attribute access for dangerous operations"""
        dangerous_attrs = {
            '__class__', '__bases__', '__subclasses__', '__mro__',
            '__dict__', '__globals__', '__locals__', '__builtins__',
            '__code__', '__func__', '__self__', '__module__'
        }
        
        if node.attr in dangerous_attrs:
            self.violations.append(f"Dangerous attribute access: {node.attr}")
    
    def _check_subscript_access(self, node: ast.Subscript):
        """Check subscript access for potential code injection"""
        # This is a simplified check - could be expanded
        if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
            if any(dangerous in node.slice.value for dangerous in ['__', 'exec', 'eval']):
                self.violations.append(f"Suspicious subscript access: {node.slice.value}")

class SecureExecutor:
    """Secure code executor with resource limits and sandboxing"""
    
    def __init__(self, 
                 max_memory_mb: int = 512,
                 max_cpu_time: int = 30,
                 max_wall_time: int = 60,
                 temp_dir: Optional[str] = None):
        
        self.max_memory_mb = max_memory_mb
        self.max_cpu_time = max_cpu_time
        self.max_wall_time = max_wall_time
        self.temp_dir = temp_dir or tempfile.gettempdir()
        
        self.validator = CodeValidator()
        self.execution_log = []
    
    def execute_code(self, code: str, description: str = "") -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Execute code in a secure, sandboxed environment
        
        Returns:
            Tuple of (execution_result, execution_info)
        """
        
        execution_info = {
            "success": False,
            "error": None,
            "warnings": [],
            "execution_time": 0,
            "memory_used": 0,
            "code_lines": len(code.split('\n')),
            "description": description,
            "security_violations": []
        }
        
        # Step 1: Validate code security
        is_safe, violations = self.validator.validate_ast(code)
        execution_info["security_violations"] = violations
        
        if not is_safe:
            execution_info["error"] = f"Security violations found: {violations}"
            raise SecurityError(execution_info["error"])
        
        # Step 2: Execute in isolated process (safer than same-process exec)
        try:
            result, exec_info = self._execute_in_subprocess(code)
            execution_info.update(exec_info)
            return result, execution_info
            
        except Exception as e:
            execution_info["error"] = str(e)
            raise
    
    def _execute_in_subprocess(self, code: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Execute code in a separate subprocess for isolation"""
        
        # Create temporary script file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            # Wrap code with resource limits and result extraction
            wrapper_code = self._create_wrapper_code(code)
            f.write(wrapper_code)
            script_path = f.name
        
        try:
            # Execute with resource limits
            start_time = time.time()
            
            env = os.environ.copy()
            env['PYTHONPATH'] = os.pathsep.join(sys.path)
            
            process = subprocess.Popen(
                [sys.executable, script_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                cwd=self.temp_dir
            )
            
            # Apply timeout
            try:
                stdout, stderr = process.communicate(timeout=self.max_wall_time)
                execution_time = time.time() - start_time
                
                if process.returncode != 0:
                    raise RuntimeError(f"Code execution failed: {stderr}")
                
                # Parse result from stdout
                result = self._parse_execution_result(stdout)
                
                exec_info = {
                    "success": True,
                    "execution_time": execution_time,
                    "warnings": stderr.split('\n') if stderr else [],
                    "memory_used": 0  # Would need additional monitoring
                }
                
                return result, exec_info
                
            except subprocess.TimeoutExpired:
                process.kill()
                raise ResourceLimitError(f"Code execution timed out after {self.max_wall_time}s")
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(script_path)
            except:
                pass
    
    def _create_wrapper_code(self, user_code: str) -> str:
        """Create wrapper code with resource limits and result extraction"""
        
        wrapper = f'''
import sys
import os
import json
import signal

# Import resource module if available (not on Windows)
try:
    import resource
except ImportError:
    resource = None

# Set resource limits
try:
    if resource:
        # Memory limit (in bytes)
        memory_limit = {self.max_memory_mb * 1024 * 1024}
        resource.setrlimit(resource.RLIMIT_AS, (memory_limit, memory_limit))
        
        # CPU time limit
        resource.setrlimit(resource.RLIMIT_CPU, ({self.max_cpu_time}, {self.max_cpu_time}))
except:
    pass  # Resource limits may not be available on all platforms

# Timeout handler
def timeout_handler(signum, frame):
    raise TimeoutError("Code execution timed out")

signal.signal(signal.SIGALRM, timeout_handler)
signal.alarm({self.max_wall_time})

# Restricted execution environment
exec_globals = {{
    '__builtins__': {{
        'print': print,
        'len': len,
        'range': range,
        'list': list,
        'dict': dict,
        'tuple': tuple,
        'set': set,
        'str': str,
        'int': int,
        'float': float,
        'bool': bool,
        'min': min,
        'max': max,
        'sum': sum,
        'abs': abs,
        'round': round,
    }}
}}

# Add safe imports
try:
    import genesis as gs
    exec_globals['gs'] = gs
    exec_globals['genesis'] = gs
except ImportError:
    pass

try:
    import numpy as np
    exec_globals['np'] = np
    exec_globals['numpy'] = np
except ImportError:
    pass

try:
    import math
    exec_globals['math'] = math
except ImportError:
    pass

# Execute user code
try:
    exec("""
{user_code}
""", exec_globals)
    
    # Extract scene object
    scene = None
    for name in ['scene', 'sim', 'simulation']:
        if name in exec_globals:
            scene = exec_globals[name]
            break
    
    # Output result (JSON format for parsing)
    result = {{
        'success': True,
        'scene_found': scene is not None,
        'variables': list(exec_globals.keys())
    }}
    
    print("RESULT_START")
    print(json.dumps(result))
    print("RESULT_END")
    
except Exception as e:
    error_result = {{
        'success': False,
        'error': str(e),
        'error_type': type(e).__name__
    }}
    print("RESULT_START")
    print(json.dumps(error_result))
    print("RESULT_END")
    sys.exit(1)

finally:
    signal.alarm(0)  # Cancel timeout
'''
        
        return wrapper
    
    def _parse_execution_result(self, stdout: str) -> Dict[str, Any]:
        """Parse execution result from subprocess output"""
        
        lines = stdout.split('\n')
        
        # Find result markers
        start_idx = None
        end_idx = None
        
        for i, line in enumerate(lines):
            if line.strip() == "RESULT_START":
                start_idx = i + 1
            elif line.strip() == "RESULT_END":
                end_idx = i
                break
        
        if start_idx is None or end_idx is None:
            raise RuntimeError("Could not parse execution result")
        
        # Parse JSON result
        result_json = '\n'.join(lines[start_idx:end_idx])
        
        try:
            import json
            return json.loads(result_json)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Could not parse execution result JSON: {e}")

# Factory function for easy use
def create_secure_executor(**kwargs) -> SecureExecutor:
    """Create a SecureExecutor with reasonable defaults"""
    return SecureExecutor(**kwargs)