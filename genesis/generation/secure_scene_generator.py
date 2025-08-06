"""
Secure Scene Generator - Replaces the unsafe scene_generator.py

This module provides a hardened scene generator that uses secure code execution
with comprehensive safety checks and resource limits.
"""

import ast
import sys
import traceback
import tempfile
import logging
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

import genesis as gs
from .simulation_spec import SimulationSpec
from .secure_executor import SecureExecutor, SecurityError, ResourceLimitError
from .utils.windows_compat import is_windows, handle_long_paths, get_temp_dir

# Set up logging
logger = logging.getLogger(__name__)

class SecureCodeExecutionError(Exception):
    """Raised when secure code execution fails"""
    pass

class InputValidationError(Exception):
    """Raised when input validation fails"""
    pass

class SecureSceneGenerator:
    """Secure scene generator with comprehensive safety controls"""
    
    def __init__(self,
                 max_memory_mb: int = 512,
                 max_cpu_time: int = 30,
                 max_wall_time: int = 60,
                 max_code_length: int = 50000,
                 enable_logging: bool = True):
        
        self.max_memory_mb = max_memory_mb
        self.max_cpu_time = max_cpu_time
        self.max_wall_time = max_wall_time
        self.max_code_length = max_code_length
        self.enable_logging = enable_logging
        
        # Create secure executor
        self.executor = SecureExecutor(
            max_memory_mb=max_memory_mb,
            max_cpu_time=max_cpu_time,
            max_wall_time=max_wall_time,
            temp_dir=get_temp_dir()
        )
        
        self.last_generated_scene = None
        self.execution_log = []
        
        if enable_logging:
            self._setup_logging()
    
    def _setup_logging(self):
        """Set up secure logging"""
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
    
    def validate_input(self, code: str, description: str = "") -> Tuple[bool, List[str]]:
        """Validate input code and description for safety"""
        
        issues = []
        
        # Basic input validation
        if not isinstance(code, str):
            issues.append("Code must be a string")
        
        if not isinstance(description, str):
            issues.append("Description must be a string")
        
        if len(code) > self.max_code_length:
            issues.append(f"Code too long: {len(code)} > {self.max_code_length}")
        
        if len(description) > 10000:  # Reasonable description limit
            issues.append(f"Description too long: {len(description)} characters")
        
        # Check for suspicious patterns in description
        suspicious_patterns = [
            'exec', 'eval', '__import__', 'subprocess', 'os.system',
            'file://', 'http://', 'https://', '\\x', '\\u',
            'import os', 'import sys', 'import subprocess'
        ]
        
        description_lower = description.lower()
        for pattern in suspicious_patterns:
            if pattern in description_lower:
                issues.append(f"Suspicious pattern in description: {pattern}")
        
        # Syntax validation
        try:
            ast.parse(code)
        except SyntaxError as e:
            issues.append(f"Syntax error: {e}")
        
        return len(issues) == 0, issues
    
    def generate_scene_from_code(self, 
                                code: str, 
                                description: str = "",
                                timeout_override: Optional[int] = None) -> Tuple[Optional[gs.Scene], Dict[str, Any]]:
        """
        Securely execute LLM-generated code to create a Genesis scene.
        
        Args:
            code: The generated Python code
            description: Natural language description for logging
            timeout_override: Override default timeout
            
        Returns:
            Tuple of (scene, execution_info)
        """
        
        execution_info = {
            "success": False,
            "error": None,
            "warnings": [],
            "execution_time": 0,
            "memory_used": 0,
            "entities_created": 0,
            "code_lines": len(code.split('\\n')),
            "description": self._sanitize_description(description),
            "security_violations": [],
            "validation_issues": []
        }
        
        try:
            # Step 1: Input validation
            is_valid, validation_issues = self.validate_input(code, description)
            execution_info["validation_issues"] = validation_issues
            
            if not is_valid:
                error_msg = f"Input validation failed: {validation_issues}"
                execution_info["error"] = error_msg
                logger.warning(error_msg)
                raise InputValidationError(error_msg)
            
            # Step 2: Pre-process code
            processed_code = self._preprocess_code(code)
            
            # Step 3: Override timeout if specified
            if timeout_override:
                original_timeout = self.executor.max_wall_time
                self.executor.max_wall_time = timeout_override
            
            try:
                # Step 4: Secure execution
                logger.info(f"Executing code for: {description[:50]}...")
                
                exec_result, exec_info = self.executor.execute_code(
                    processed_code, 
                    description
                )
                
                execution_info.update(exec_info)
                
                # Step 5: Extract scene if execution succeeded
                if exec_result.get("success", False):
                    scene = self._extract_scene_from_result(exec_result)
                    
                    if scene is not None:
                        execution_info["success"] = True
                        execution_info["entities_created"] = self._count_scene_entities(scene)
                        self.last_generated_scene = scene
                        
                        logger.info(f"Scene generated successfully with {execution_info['entities_created']} entities")
                        return scene, execution_info
                    else:
                        error_msg = "No scene object found in generated code"
                        execution_info["error"] = error_msg
                        logger.warning(error_msg)
                        raise SecureCodeExecutionError(error_msg)
                else:
                    error_msg = exec_result.get("error", "Unknown execution error")
                    execution_info["error"] = error_msg
                    logger.error(f"Code execution failed: {error_msg}")
                    raise SecureCodeExecutionError(error_msg)
                    
            finally:
                # Restore original timeout if it was overridden
                if timeout_override:
                    self.executor.max_wall_time = original_timeout
        
        except (SecurityError, InputValidationError, ResourceLimitError) as e:
            # These are expected security/validation errors
            execution_info["error"] = str(e)
            logger.warning(f"Security/validation error: {e}")
            raise SecureCodeExecutionError(str(e))
        
        except Exception as e:
            # Unexpected errors
            error_msg = f"Unexpected error during scene generation: {str(e)}"
            execution_info["error"] = error_msg
            logger.error(f"{error_msg}\\n{traceback.format_exc()}")
            raise SecureCodeExecutionError(error_msg)
        
        finally:
            # Always log execution attempt
            self.execution_log.append(execution_info.copy())
    
    def _sanitize_description(self, description: str) -> str:
        """Sanitize description for safe logging"""
        # Remove potential sensitive information
        sanitized = description[:500]  # Truncate long descriptions
        
        # Remove potential code injection attempts
        dangerous_patterns = ['exec(', 'eval(', '__import__', 'subprocess']
        for pattern in dangerous_patterns:
            sanitized = sanitized.replace(pattern, '[FILTERED]')
        
        return sanitized
    
    def _preprocess_code(self, code: str) -> str:
        """Preprocess code to add safety checks and improvements"""
        
        lines = code.split('\\n')
        processed_lines = []
        
        # Add safety imports at the top
        safety_header = '''
# Auto-added safety imports
import warnings
warnings.filterwarnings('ignore')  # Suppress non-critical warnings

'''
        processed_lines.append(safety_header)
        
        # Process each line
        for line in lines:
            stripped = line.strip()
            
            # Skip empty lines and comments
            if not stripped or stripped.startswith('#'):
                processed_lines.append(line)
                continue
            
            # Add error handling for scene.build() calls
            if 'scene.build()' in line:
                indent = len(line) - len(line.lstrip())
                processed_lines.append(line)
                processed_lines.append(' ' * indent + '# Auto-added error handling')
                processed_lines.append(' ' * indent + 'if not hasattr(scene, "_built") or not scene._built:')
                processed_lines.append(' ' * indent + '    print("Warning: Scene build may have failed")')
            else:
                processed_lines.append(line)
        
        return '\\n'.join(processed_lines)
    
    def _extract_scene_from_result(self, exec_result: Dict[str, Any]) -> Optional[gs.Scene]:
        """Extract scene object from execution result"""
        
        # This is a simplified version - in the secure executor,
        # we would need to modify the wrapper to serialize/deserialize 
        # the scene object or use inter-process communication
        
        # For now, we'll note that this would need additional implementation
        # to safely transfer the scene object from the subprocess
        
        if exec_result.get("scene_found", False):
            # In a real implementation, we would need to:
            # 1. Serialize the scene object in the subprocess
            # 2. Transfer it back safely
            # 3. Deserialize it here
            logger.warning("Scene extraction from subprocess not fully implemented")
            return None
        
        return None
    
    def _count_scene_entities(self, scene: gs.Scene) -> int:
        """Count entities in a scene"""
        try:
            if hasattr(scene, '_entities'):
                return len(scene._entities)
            return 0
        except:
            return 0
    
    def validate_generated_scene(self, scene: gs.Scene) -> List[str]:
        """Validate the generated scene for common issues"""
        
        issues = []
        
        if scene is None:
            issues.append("Scene is None")
            return issues
        
        try:
            # Check if scene has entities
            if not hasattr(scene, '_entities') or len(scene._entities) == 0:
                issues.append("Scene has no entities")
            
            # Check if scene can be built (with timeout)
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("Scene build timeout")
            
            old_handler = signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(10)  # 10 second timeout
            
            try:
                scene.build()
            except TimeoutError:
                issues.append("Scene build timed out")
            except Exception as e:
                issues.append(f"Scene build failed: {e}")
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old_handler)
                
        except Exception as e:
            issues.append(f"Scene validation error: {e}")
        
        return issues
    
    def get_execution_log(self) -> List[Dict[str, Any]]:
        """Get sanitized execution log"""
        
        # Return sanitized version to prevent information leakage
        sanitized_log = []
        
        for entry in self.execution_log:
            sanitized_entry = {
                "success": entry.get("success", False),
                "execution_time": entry.get("execution_time", 0),
                "code_lines": entry.get("code_lines", 0),
                "entities_created": entry.get("entities_created", 0),
                "has_error": bool(entry.get("error")),
                "has_warnings": bool(entry.get("warnings")),
                "validation_issues_count": len(entry.get("validation_issues", [])),
                "security_violations_count": len(entry.get("security_violations", []))
            }
            sanitized_log.append(sanitized_entry)
        
        return sanitized_log
    
    def clear_execution_log(self):
        """Clear the execution log"""
        self.execution_log.clear()
    
    def get_security_report(self) -> Dict[str, Any]:
        """Get a security report of recent executions"""
        
        if not self.execution_log:
            return {"status": "no_executions"}
        
        total_executions = len(self.execution_log)
        successful_executions = sum(1 for entry in self.execution_log if entry.get("success", False))
        
        security_violations = []
        validation_failures = []
        
        for entry in self.execution_log:
            security_violations.extend(entry.get("security_violations", []))
            validation_failures.extend(entry.get("validation_issues", []))
        
        return {
            "status": "ok",
            "total_executions": total_executions,
            "successful_executions": successful_executions,
            "success_rate": successful_executions / total_executions if total_executions > 0 else 0,
            "security_violations_count": len(security_violations),
            "validation_failures_count": len(validation_failures),
            "unique_security_violations": list(set(security_violations)),
            "unique_validation_failures": list(set(validation_failures))
        }

# Factory function for backward compatibility
def create_secure_scene_generator(**kwargs) -> SecureSceneGenerator:
    """Create a SecureSceneGenerator with reasonable defaults"""
    return SecureSceneGenerator(**kwargs)