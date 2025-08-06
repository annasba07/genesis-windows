"""
Scene Generator - Safely executes LLM-generated code to create Genesis scenes.
"""

import ast
import sys
import traceback
from io import StringIO
from typing import Dict, List, Optional, Any, Tuple
from contextlib import redirect_stdout, redirect_stderr

import genesis as gs
from .simulation_spec import SimulationSpec
from .utils.windows_compat import is_windows, handle_long_paths, get_temp_dir

class CodeExecutionError(Exception):
    """Raised when generated code fails to execute"""
    pass

class SceneGenerator:
    """Generates Genesis scenes from LLM-generated code"""
    
    def __init__(self):
        self.last_generated_scene = None
        self.execution_log = []
    
    def generate_scene_from_code(self, code: str, description: str = "") -> Tuple[gs.Scene, Dict[str, Any]]:
        """
        Execute LLM-generated code to create a Genesis scene.
        
        Returns:
            Tuple of (scene, execution_info)
        """
        
        execution_info = {
            "success": False,
            "error": None,
            "warnings": [],
            "execution_time": 0,
            "entities_created": 0,
            "code_lines": len(code.split('\n')),
            "description": description
        }
        
        # Validate code syntax first
        try:
            ast.parse(code)
        except SyntaxError as e:
            execution_info["error"] = f"Python syntax error: {e}"
            raise CodeExecutionError(execution_info["error"])
        
        # Prepare execution environment
        execution_env = self._prepare_execution_environment()
        
        # Capture output
        stdout_capture = StringIO()
        stderr_capture = StringIO()
        
        try:
            import time
            start_time = time.time()
            
            # Windows-specific setup
            if is_windows():
                # Set encoding for Windows
                if hasattr(sys.stdout, 'reconfigure'):
                    try:
                        sys.stdout.reconfigure(encoding='utf-8')
                        sys.stderr.reconfigure(encoding='utf-8')
                    except:
                        pass
            
            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                # Execute the generated code
                exec(code, execution_env)
            
            execution_info["execution_time"] = time.time() - start_time
            
            # Extract the scene from execution environment
            scene = self._extract_scene_from_environment(execution_env)
            
            if scene is None:
                raise CodeExecutionError("No scene object found in generated code")
            
            # Count entities
            if hasattr(scene, '_entities'):
                execution_info["entities_created"] = len(scene._entities)
            
            # Capture any warnings from stdout/stderr
            stdout_content = stdout_capture.getvalue()
            stderr_content = stderr_capture.getvalue()
            
            if stdout_content:
                execution_info["warnings"].append(f"stdout: {stdout_content}")
            if stderr_content:
                execution_info["warnings"].append(f"stderr: {stderr_content}")
            
            self.last_generated_scene = scene
            execution_info["success"] = True
            
            return scene, execution_info
            
        except Exception as e:
            error_msg = f"Code execution failed: {str(e)}\n{traceback.format_exc()}"
            execution_info["error"] = error_msg
            
            # Also capture stderr content
            stderr_content = stderr_capture.getvalue()
            if stderr_content:
                execution_info["error"] += f"\nstderr: {stderr_content}"
            
            raise CodeExecutionError(execution_info["error"])
        
        finally:
            # Store execution info for debugging
            self.execution_log.append(execution_info)
    
    def _prepare_execution_environment(self) -> Dict[str, Any]:
        """Prepare a safe execution environment with Genesis imports"""
        
        # Import necessary modules
        env = {
            '__builtins__': __builtins__,
            'gs': gs,
            'genesis': gs,
            'np': None,
            'torch': None,
            'math': None,
            'time': None
        }
        
        # Safely import optional modules
        try:
            import numpy as np
            env['np'] = np
            env['numpy'] = np
        except ImportError:
            pass
        
        try:
            import torch
            env['torch'] = torch
        except ImportError:
            pass
        
        try:
            import math
            env['math'] = math
        except ImportError:
            pass
        
        try:
            import time
            env['time'] = time
        except ImportError:
            pass
        
        return env
    
    def _extract_scene_from_environment(self, env: Dict[str, Any]) -> Optional[gs.Scene]:
        """Extract the scene object from the execution environment"""
        
        # Look for scene object by common variable names
        scene_names = ['scene', 'sim', 'simulation', 'world']
        
        for name in scene_names:
            if name in env and isinstance(env[name], gs.Scene):
                return env[name]
        
        # Look through all variables for Scene instances
        for var_name, var_value in env.items():
            if isinstance(var_value, gs.Scene):
                return var_value
        
        return None
    
    def validate_generated_scene(self, scene: gs.Scene) -> List[str]:
        """Validate the generated scene and return list of issues"""
        
        issues = []
        
        try:
            # Check if scene has entities
            if not hasattr(scene, '_entities') or len(scene._entities) == 0:
                issues.append("Scene has no entities")
            
            # Check if scene can be built
            try:
                scene.build()
            except Exception as e:
                issues.append(f"Scene build failed: {e}")
            
            # Check for overlapping entities (basic check)
            # This is a simplified check - could be enhanced
            if hasattr(scene, '_entities'):
                positions = []
                for entity in scene._entities:
                    if hasattr(entity, 'pos'):
                        positions.append(entity.pos)
                
                # Check for entities at exactly the same position
                for i, pos1 in enumerate(positions):
                    for j, pos2 in enumerate(positions[i+1:], i+1):
                        if abs(pos1[0] - pos2[0]) < 1e-6 and abs(pos1[1] - pos2[1]) < 1e-6 and abs(pos1[2] - pos2[2]) < 1e-6:
                            issues.append(f"Entities at positions {i} and {j} may be overlapping")
                            
        except Exception as e:
            issues.append(f"Scene validation error: {e}")
        
        return issues
    
    def improve_code_with_feedback(self, original_code: str, error_message: str) -> str:
        """Generate improved code based on error feedback"""
        
        # Simple error-based code improvements
        improved_code = original_code
        
        # Common fixes
        if "No scene object found" in error_message:
            if "scene = gs.Scene()" not in improved_code:
                # Add scene creation if missing
                lines = improved_code.split('\n')
                import_index = -1
                for i, line in enumerate(lines):
                    if 'import genesis' in line or 'import gs' in line:
                        import_index = i
                        break
                
                if import_index >= 0:
                    lines.insert(import_index + 1, "scene = gs.Scene()")
                    improved_code = '\n'.join(lines)
        
        if "scene.build()" not in improved_code and "build" not in error_message:
            # Ensure scene.build() is called
            if "scene.step()" in improved_code:
                improved_code = improved_code.replace("scene.step()", "scene.build()\nscene.step()")
            else:
                improved_code += "\nscene.build()"
        
        # Fix common import issues
        if "gs.init" not in improved_code and "genesis.init" not in improved_code:
            improved_code = "gs.init()\n" + improved_code
        
        return improved_code
    
    def get_execution_log(self) -> List[Dict[str, Any]]:
        """Get the execution log for debugging"""
        return self.execution_log.copy()
    
    def clear_execution_log(self):
        """Clear the execution log"""
        self.execution_log.clear()
    
    def create_safe_simulation_loop(self, scene: gs.Scene, steps: int = 1000, 
                                   show_viewer: bool = False) -> str:
        """Generate safe simulation loop code"""
        
        loop_code = f"""
# Build the scene
scene.build()

# Optional: show viewer
if {show_viewer}:
    scene.visualizer.viewer.open()

# Run simulation
for step in range({steps}):
    scene.step()
    
    # Optional: render frame
    if {show_viewer} and step % 10 == 0:
        scene.visualizer.viewer.update()

print(f"Simulation completed {{step + 1}} steps")
"""
        return loop_code
    
    def add_visualization_code(self, base_code: str, camera_pos: Optional[Tuple[float, float, float]] = None) -> str:
        """Add visualization setup to existing code"""
        
        if camera_pos is None:
            camera_pos = (3.0, 3.0, 2.0)
        
        viz_code = f"""
# Setup visualization
scene.visualizer.set_camera_pose(pos={list(camera_pos)})
scene.visualizer.viewer.open()
"""
        
        # Insert before simulation loop if it exists
        if "for " in base_code and "scene.step()" in base_code:
            # Find the simulation loop
            lines = base_code.split('\n')
            for i, line in enumerate(lines):
                if "for " in line and any("step" in word for word in line.split()):
                    lines.insert(i, viz_code)
                    break
            return '\n'.join(lines)
        else:
            # Append at the end
            return base_code + "\n" + viz_code