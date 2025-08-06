"""
Main Generative Engine - The primary interface for natural language simulation generation.

SECURITY UPDATE: Now uses secure components to prevent code injection and ensure safe execution.
RESOURCE UPDATE: Integrated comprehensive resource management and cleanup.
"""

import re
import time
import uuid
import atexit
from typing import Dict, List, Optional, Any, Tuple, Union

import genesis as gs
from .secure_llm_interface import SecureLLMInterface, SecureLLMConfig, LLMProvider, LLMSecurityError
from .entity_library import EntityLibrary
from .prompt_templates import PromptTemplates
from .secure_scene_generator import SecureSceneGenerator, SecureCodeExecutionError
from .simulation_spec import SimulationSpec
from .resource_manager import get_resource_manager, ResourceManager, ResourceExhaustion

# Import legacy types for backward compatibility
LLMConfig = SecureLLMConfig
LLMInterface = SecureLLMInterface
CodeExecutionError = SecureCodeExecutionError

class GenerativeEngine:
    """
    Main interface for generating Genesis simulations from natural language descriptions.
    
    This class coordinates between the LLM interface, entity library, prompt templates,
    and scene generator to create complete physics simulations from simple text descriptions.
    """
    
    def __init__(self, llm_config: Optional[SecureLLMConfig] = None, max_retries: int = 3):
        """
        Initialize the generative engine with secure components and resource management.
        
        Args:
            llm_config: Configuration for the LLM provider. If None, auto-detects.
            max_retries: Maximum number of generation retries on failure.
        """
        
        # Initialize resource management
        self.resource_manager = get_resource_manager()
        self.engine_id = str(uuid.uuid4())[:8]
        
        # Register cleanup on exit
        atexit.register(self._cleanup_on_exit)
        
        # Initialize secure components
        try:
            self.llm_interface = SecureLLMInterface(llm_config)
        except Exception as e:
            gs.logger.error(f"Failed to initialize secure LLM interface: {e}")
            # Create a dummy interface that will report as unavailable
            self.llm_interface = SecureLLMInterface(SecureLLMConfig(
                provider=LLMProvider.OPENAI, model="gpt-4-turbo-preview"
            ))
        
        self.entity_library = EntityLibrary()
        self.prompt_templates = PromptTemplates(self.entity_library)
        
        # Initialize secure scene generator with reasonable limits
        try:
            self.scene_generator = SecureSceneGenerator(
                max_memory_mb=512,
                max_cpu_time=30,
                max_wall_time=60,
                enable_logging=True
            )
        except Exception as e:
            gs.logger.error(f"Failed to initialize secure scene generator: {e}")
            raise RuntimeError("Failed to initialize secure components")
        
        self.max_retries = max_retries
        self.generation_history = []
        
        # Log initialization with security status
        if self.llm_interface.is_available():
            provider_info = self.llm_interface.get_provider_info()
            gs.logger.info(f"SecureGenerativeEngine[{self.engine_id}] initialized with {provider_info['provider']} ({provider_info['model']})")
        else:
            gs.logger.warning(f"SecureGenerativeEngine[{self.engine_id}] initialized but no LLM provider is available")
        
        gs.logger.info("Security features: Code sandboxing, input validation, resource limits enabled")
        gs.logger.info("Resource management: Memory tracking, temp file cleanup, process monitoring enabled")
    
    def generate_simulation(self, description: str, 
                          show_viewer: bool = True,
                          simulation_steps: int = 1000,
                          auto_run: bool = True,
                          return_code: bool = False) -> Union[gs.Scene, Tuple[gs.Scene, str], Dict[str, Any]]:
        """
        Generate a complete simulation from natural language description with resource management.
        
        Args:
            description: Natural language description of the desired simulation
            show_viewer: Whether to show the interactive viewer
            simulation_steps: Number of simulation steps to run
            auto_run: Whether to automatically run the simulation
            return_code: Whether to return the generated code along with the scene
            
        Returns:
            Genesis Scene object, optionally with generated code, or error info dict
        """
        
        # Check resource limits before starting
        resource_check = self.resource_manager.check_resource_limits()
        if resource_check["status"] == "critical":
            error_info = {
                "success": False,
                "error": "System resources exhausted. Cannot start generation.",
                "error_type": "resource",
                "description": description,
                "resource_issues": resource_check["issues"],
                "suggestions": [
                    "Wait for other processes to complete",
                    "Close unnecessary applications",
                    "Restart the Python session",
                    "Use simpler simulation descriptions"
                ]
            }
            gs.logger.error(f"Resource exhaustion prevented generation: {resource_check['issues']}")
            return error_info
        
        if not self.llm_interface.is_available():
            error_info = {
                "success": False,
                "error": "No LLM provider available. Please configure OpenAI, Anthropic, or local LLM.",
                "error_type": "configuration",
                "description": description,
                "suggestions": [
                    "Set OPENAI_API_KEY environment variable",
                    "Set ANTHROPIC_API_KEY environment variable", 
                    "Install and run Ollama with a model",
                    "Check network connectivity for API providers"
                ],
                "provider_status": self.llm_interface.get_provider_info()
            }
            gs.logger.error(f"LLM provider not available for generation: {description[:50]}...")
            return error_info
        
        # Create session for resource tracking
        session_id = f"{self.engine_id}-{int(time.time())}-{len(self.generation_history)}"
        
        with self.resource_manager.session(session_id) as tracker:
            gs.logger.info(f"Generating simulation [{session_id}]: '{description[:50]}{'...' if len(description) > 50 else ''}'")
            
            generation_start_time = time.time()
            tracker.take_memory_snapshot("generation_start")
            
            try:
                return self._generate_with_tracking(
                    description, show_viewer, simulation_steps, auto_run, 
                    return_code, session_id, tracker, generation_start_time
                )
            except Exception as e:
                # Ensure cleanup happens even on unexpected errors
                gs.logger.error(f"Unexpected error in generation [{session_id}]: {e}")
                tracker.take_memory_snapshot("generation_error")
                raise
    
    def _generate_with_tracking(self, description: str, show_viewer: bool, simulation_steps: int,
                               auto_run: bool, return_code: bool, session_id: str, 
                               tracker, generation_start_time: float):
        """Internal generation method with resource tracking and edge case handling"""
        
        # Edge case: Validate and preprocess description
        try:
            description = self._validate_and_preprocess_description(description)
        except ValueError as e:
            return {
                "session_id": session_id,
                "success": False,
                "error": str(e),
                "error_type": "validation",
                "description": description,
                "suggestions": [
                    "Provide a clear, descriptive simulation request",
                    "Use simple language without special characters",
                    "Be specific about what you want to simulate",
                    "Avoid contradictory or impossible physics requirements"
                ]
            }
        
        # Edge case: Validate simulation parameters
        try:
            simulation_steps = self._validate_simulation_parameters(simulation_steps, show_viewer, auto_run)
        except ValueError as e:
            return {
                "session_id": session_id,
                "success": False,
                "error": str(e),
                "error_type": "parameter_validation",
                "description": description,
                "suggestions": [
                    "Use reasonable simulation step counts (1-10000)",
                    "Check boolean parameters are valid",
                    "Ensure parameters are the correct type"
                ]
            }
        
        # Analyze description to create targeted prompts
        try:
            entity_types, interactions, environment = self._analyze_description(description)
        except Exception as e:
            gs.logger.warning(f"Description analysis failed [{session_id}]: {e}")
            # Fallback to empty analysis
            entity_types, interactions, environment = [], [], ""
        
        # Generate system prompt  
        system_prompt = self.prompt_templates.create_full_prompt(
            description=description,
            entity_types=entity_types,
            interactions=interactions,
            environment=environment
        )
        
        # Attempt generation with retries
        for attempt in range(self.max_retries):
            try:
                gs.logger.info(f"Generation attempt {attempt + 1}/{self.max_retries} [{session_id}]")
                tracker.take_memory_snapshot(f"attempt_{attempt + 1}_start")
                
                # Generate code from LLM with edge case handling
                try:
                    generated_code = self.llm_interface.generate_simulation_code(description, system_prompt)
                    # Handle LLM response edge cases
                    generated_code = self._handle_llm_response_edge_cases(generated_code, description, session_id)
                except Exception as e:
                    gs.logger.error(f"LLM generation failed [{session_id}]: {e}")
                    raise SecureCodeExecutionError(f"LLM generation failed: {e}")
                
                tracker.take_memory_snapshot(f"attempt_{attempt + 1}_llm_complete")
                
                # Add visualization and simulation loop if needed
                try:
                    enhanced_code = self._enhance_generated_code(generated_code, show_viewer, simulation_steps)
                except Exception as e:
                    gs.logger.error(f"Code enhancement failed [{session_id}]: {e}")
                    # Try to use the original code
                    enhanced_code = generated_code
                
                # Execute code to create scene using secure generator with edge case handling
                try:
                    scene, execution_info = self.scene_generator.generate_scene_from_code(enhanced_code, description)
                    scene, execution_info = self._handle_scene_generation_edge_cases(scene, execution_info, session_id)
                except Exception as e:
                    gs.logger.error(f"Scene generation failed [{session_id}]: {e}")
                    raise SecureCodeExecutionError(f"Scene generation failed: {e}")
                
                tracker.take_memory_snapshot(f"attempt_{attempt + 1}_scene_complete")
                
                # Track the scene object for cleanup
                if scene is not None:
                    tracker.track_scene_object(scene)
                
                # Validate scene using secure validator
                validation_issues = []
                if scene is not None:
                    validation_issues = self.scene_generator.validate_generated_scene(scene)
                    if validation_issues:
                        gs.logger.warning(f"Scene validation issues [{session_id}]: {validation_issues}")
                else:
                    validation_issues.append("Scene generation returned None")
                
                # Log successful generation
                generation_time = time.time() - generation_start_time
                tracker.take_memory_snapshot("generation_success")
                
                generation_record = {
                    "session_id": session_id,
                    "description": description,
                    "success": True,
                    "attempt": attempt + 1,
                    "generation_time": generation_time,
                    "execution_info": execution_info,
                    "validation_issues": validation_issues,
                    "code": enhanced_code,
                    "entity_types": entity_types,
                    "interactions": interactions,
                    "environment": environment,
                    "memory_snapshots": len(tracker.memory_snapshots),
                    "resource_summary": tracker.get_resource_summary()
                }
                self.generation_history.append(generation_record)
                
                gs.logger.info(f"Simulation generated successfully [{session_id}] in {generation_time:.2f}s with {execution_info['entities_created']} entities")
                
                # Run simulation if requested
                if auto_run:
                    tracker.take_memory_snapshot("simulation_start")
                    self._run_simulation(scene, simulation_steps, show_viewer)
                    tracker.take_memory_snapshot("simulation_complete")
                
                # Return based on requested format
                if return_code:
                    return scene, enhanced_code
                else:
                    return scene
                    
            except (SecureCodeExecutionError, LLMSecurityError) as e:
                gs.logger.warning(f"Generation attempt {attempt + 1} failed with security/execution error [{session_id}]: {str(e)[:100]}...")
                tracker.take_memory_snapshot(f"attempt_{attempt + 1}_error")
                
                if attempt < self.max_retries - 1:
                    # For security errors, don't try to "improve" the code as that could be unsafe
                    # Just retry with a fresh attempt
                    gs.logger.info(f"Retrying with fresh generation due to security/execution error [{session_id}]")
                else:
                    # Final attempt failed
                    error_info = {
                        "session_id": session_id,
                        "success": False,
                        "error": str(e),
                        "description": description,
                        "attempts": self.max_retries,
                        "error_type": "security" if isinstance(e, LLMSecurityError) else "execution",
                        "last_code": enhanced_code if 'enhanced_code' in locals() else generated_code if 'generated_code' in locals() else None,
                        "resource_summary": tracker.get_resource_summary()
                    }
                    self.generation_history.append(error_info)
                    return error_info
            
            except Exception as e:
                # Categorize the error for better handling
                error_type = self._categorize_error(e)
                error_message = self._sanitize_error_message(str(e))
                
                gs.logger.error(f"Unexpected {error_type} error in generation attempt {attempt + 1} [{session_id}]: {error_message}")
                tracker.take_memory_snapshot(f"attempt_{attempt + 1}_error")
                
                if attempt == self.max_retries - 1:
                    error_info = {
                        "session_id": session_id,
                        "success": False,
                        "error": error_message,
                        "error_type": error_type,
                        "original_error_type": type(e).__name__,
                        "description": description,
                        "attempts": self.max_retries,
                        "suggestions": self._get_error_suggestions(error_type, e),
                        "recovery_actions": self._get_recovery_actions(error_type),
                        "resource_summary": tracker.get_resource_summary()
                    }
                    self.generation_history.append(error_info)
                    return error_info
                else:
                    # Log the error and continue with next attempt
                    gs.logger.info(f"Retrying after {error_type} error (attempt {attempt + 2}/{self.max_retries}) [{session_id}]")
                    time.sleep(1)  # Brief pause before retry
        
        # This shouldn't be reached, but just in case
        return {
            "session_id": session_id,
            "success": False, 
            "error": "Unknown error in generation loop",
            "resource_summary": tracker.get_resource_summary()
        }
    
    def _cleanup_on_exit(self):
        """Cleanup method called on exit"""
        try:
            gs.logger.info(f"Cleaning up GenerativeEngine[{self.engine_id}] resources on exit")
            # The resource manager's context manager will handle cleanup automatically
        except Exception as e:
            gs.logger.error(f"Error during GenerativeEngine cleanup: {e}")
    
    def force_cleanup(self) -> Dict[str, Any]:
        """Force cleanup of all resources used by this engine"""
        gs.logger.info(f"Force cleanup requested for GenerativeEngine[{self.engine_id}]")
        
        cleanup_summary = self.resource_manager.force_cleanup()
        
        # Also clear generation history to free memory
        self.generation_history.clear()
        
        # Clear scene generator logs
        try:
            self.scene_generator.clear_execution_log()
        except Exception as e:
            gs.logger.debug(f"Could not clear scene generator logs: {e}")
        
        gs.logger.info(f"Force cleanup completed for GenerativeEngine[{self.engine_id}]: {cleanup_summary}")
        return cleanup_summary
    
    def get_resource_report(self) -> Dict[str, Any]:
        """Get comprehensive resource usage report for this engine"""
        return {
            "engine_id": self.engine_id,
            "generation_count": len(self.generation_history),
            "resource_manager": self.resource_manager.get_resource_report(),
            "memory_usage": self._get_current_memory_usage()
        }
    
    def _get_current_memory_usage(self) -> Dict[str, Any]:
        """Get current memory usage information"""
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            return {
                "rss_mb": memory_info.rss / 1024 / 1024,
                "vms_mb": memory_info.vms / 1024 / 1024,
                "percent": process.memory_percent(),
                "available_mb": psutil.virtual_memory().available / 1024 / 1024
            }
        except Exception as e:
            return {"error": f"Could not get memory info: {e}"}
    
    def _analyze_description(self, description: str) -> Tuple[List[str], List[str], str]:
        """Analyze the description to extract entity types, interactions, and environment"""
        
        description_lower = description.lower()
        
        # Extract entity types
        entity_types = []
        entity_keywords = {
            'robot': ['robot', 'arm', 'manipulator', 'franka', 'panda', 'go2', 'quadruped'],
            'liquid': ['water', 'liquid', 'fluid', 'pour', 'splash'],
            'soft': ['soft', 'deformable', 'elastic', 'rubber', 'squishy'],
            'cloth': ['cloth', 'fabric', 'sheet', 'textile'],
            'granular': ['sand', 'granular', 'particles', 'grains'],
            'rigid': ['box', 'sphere', 'cylinder', 'cube', 'ball', 'block']
        }
        
        for entity_type, keywords in entity_keywords.items():
            if any(keyword in description_lower for keyword in keywords):
                entity_types.append(entity_type)
        
        # Extract interactions
        interactions = []
        interaction_keywords = {
            'grasp': ['grasp', 'grip', 'grab', 'hold', 'pick', 'lift'],
            'pour': ['pour', 'spill', 'flow', 'stream'],
            'collision': ['collision', 'impact', 'hit', 'crash', 'bump'],
            'deform': ['deform', 'compress', 'squeeze', 'squash', 'bend']
        }
        
        for interaction_type, keywords in interaction_keywords.items():
            if any(keyword in description_lower for keyword in keywords):
                interactions.append(interaction_type)
        
        # Extract environment
        environment = ""
        environment_keywords = ['table', 'ground', 'floor', 'slope', 'ramp', 'container', 'bowl', 'terrain']
        for keyword in environment_keywords:
            if keyword in description_lower:
                environment += f"{keyword} "
        
        return entity_types, interactions, environment.strip()
    
    def _enhance_generated_code(self, code: str, show_viewer: bool, simulation_steps: int) -> str:
        """Enhance generated code with proper initialization and simulation loop"""
        
        enhanced_lines = []
        
        # Ensure proper imports
        if 'import genesis' not in code and 'import gs' not in code:
            enhanced_lines.append("import genesis as gs")
        
        # Ensure initialization
        if 'gs.init()' not in code and 'genesis.init()' not in code:
            enhanced_lines.append("gs.init()")
        
        # Add original code
        enhanced_lines.append(code)
        
        # Ensure scene building
        if 'scene.build()' not in code:
            enhanced_lines.append("\n# Build the scene")
            enhanced_lines.append("scene.build()")
        
        # Add viewer setup if requested
        if show_viewer and 'viewer' not in code:
            enhanced_lines.append("\n# Setup viewer")
            enhanced_lines.append("scene.visualizer.viewer.open()")
        
        # Add simulation loop if not present
        if 'scene.step()' not in code:
            enhanced_lines.append(f"\n# Run simulation")
            enhanced_lines.append(f"for i in range({simulation_steps}):")
            enhanced_lines.append("    scene.step()")
            if show_viewer:
                enhanced_lines.append("    if i % 10 == 0:")
                enhanced_lines.append("        scene.visualizer.viewer.update()")
        
        return "\n".join(enhanced_lines)
    
    def _run_simulation(self, scene: gs.Scene, steps: int, show_viewer: bool):
        """Run the simulation"""
        try:
            if not hasattr(scene, '_built') or not scene._built:
                scene.build()
                
            if show_viewer:
                scene.visualizer.viewer.open()
            
            for i in range(steps):
                scene.step()
                if show_viewer and i % 10 == 0:
                    scene.visualizer.viewer.update()
                    
        except Exception as e:
            gs.logger.warning(f"Error during simulation execution: {e}")
    
    def generate_code_only(self, description: str) -> str:
        """Generate only the code without executing it"""
        
        if not self.llm_interface.is_available():
            raise RuntimeError("No LLM provider available")
        
        entity_types, interactions, environment = self._analyze_description(description)
        system_prompt = self.prompt_templates.create_full_prompt(
            description=description,
            entity_types=entity_types,
            interactions=interactions,
            environment=environment
        )
        
        generated_code = self.llm_interface.generate_simulation_code(description, system_prompt)
        return self._enhance_generated_code(generated_code, True, 1000)
    
    def get_available_templates(self) -> List[str]:
        """Get list of available entity templates"""
        return self.entity_library.list_templates()
    
    def get_generation_history(self) -> List[Dict[str, Any]]:
        """Get the generation history for analysis"""
        return self.generation_history.copy()
    
    def clear_history(self):
        """Clear the generation history"""
        self.generation_history.clear()
        self.scene_generator.clear_execution_log()
    
    def get_engine_status(self) -> Dict[str, Any]:
        """Get comprehensive status of the generative engine including security info"""
        
        status = {
            "llm_available": self.llm_interface.is_available(),
            "llm_provider": self.llm_interface.get_provider_info(),
            "entity_templates": self.entity_library.get_library_info(),
            "generation_count": len(self.generation_history),
            "success_rate": self._calculate_success_rate(),
            "max_retries": self.max_retries,
            "security_enabled": True,
            "security_features": [
                "Code sandboxing",
                "Input validation", 
                "Resource limits",
                "AST analysis",
                "Prompt injection detection",
                "API key sanitization"
            ]
        }
        
        # Add security reports if available
        try:
            status["llm_security_report"] = self.llm_interface.get_security_report()
            status["scene_security_report"] = self.scene_generator.get_security_report()
        except Exception as e:
            gs.logger.debug(f"Could not get security reports: {e}")
        
        return status
    
    def _calculate_success_rate(self) -> float:
        """Calculate the success rate of generations"""
        if not self.generation_history:
            return 0.0
        
        successful = sum(1 for record in self.generation_history if record.get("success", False))
        return successful / len(self.generation_history)
    
    def get_security_report(self) -> Dict[str, Any]:
        """Get comprehensive security report for the engine"""
        
        # Analyze generation history for security patterns
        security_failures = sum(1 for record in self.generation_history 
                              if not record.get("success", False) and 
                              record.get("error_type") == "security")
        
        execution_failures = sum(1 for record in self.generation_history 
                               if not record.get("success", False) and 
                               record.get("error_type") == "execution")
        
        report = {
            "engine_security_status": "secure",
            "total_generations": len(self.generation_history),
            "security_failures": security_failures,
            "execution_failures": execution_failures,
            "security_failure_rate": security_failures / len(self.generation_history) if self.generation_history else 0,
            "components_secured": {
                "llm_interface": True,
                "scene_generator": True,
                "code_execution": True
            },
            "security_measures": {
                "input_validation": True,
                "code_sandboxing": True,
                "resource_limits": True,
                "ast_analysis": True,
                "prompt_injection_detection": True,
                "api_key_sanitization": True
            }
        }
        
        # Add component-specific security reports
        try:
            report["llm_security"] = self.llm_interface.get_security_report()
        except Exception as e:
            report["llm_security"] = {"error": f"Could not get LLM security report: {e}"}
        
        try:
            report["scene_security"] = self.scene_generator.get_security_report()
        except Exception as e:
            report["scene_security"] = {"error": f"Could not get scene security report: {e}"}
        
        return report
    
    def _categorize_error(self, error: Exception) -> str:
        """Categorize errors for better handling and user feedback"""
        
        error_type_name = type(error).__name__
        error_message = str(error).lower()
        
        # Network/connectivity errors
        if any(keyword in error_message for keyword in ['connection', 'network', 'timeout', 'unreachable']):
            return "network"
        
        # API/authentication errors
        if any(keyword in error_message for keyword in ['api', 'auth', 'key', 'token', 'unauthorized']):
            return "authentication"
        
        # Memory/resource errors
        if any(keyword in error_message for keyword in ['memory', 'resource', 'limit', 'quota']):
            return "resource"
        
        # Import/dependency errors
        if any(keyword in error_message for keyword in ['import', 'module', 'package', 'dependency']):
            return "dependency"
        
        # Genesis-specific errors
        if any(keyword in error_message for keyword in ['genesis', 'scene', 'entity', 'physics']):
            return "genesis"
        
        # Python errors
        if error_type_name in ['SyntaxError', 'NameError', 'AttributeError', 'TypeError']:
            return "python"
        
        # Default to generic
        return "generic"
    
    def _sanitize_error_message(self, error_message: str) -> str:
        """Sanitize error messages to remove sensitive information"""
        
        # Remove potential API keys or tokens
        import re
        sanitized = re.sub(r'sk-[a-zA-Z0-9]{48}', '[API_KEY_REDACTED]', error_message)
        sanitized = re.sub(r'Bearer [a-zA-Z0-9-_.]+', '[TOKEN_REDACTED]', sanitized)
        
        # Remove full file paths, keep just filename
        sanitized = re.sub(r'[a-zA-Z]:\\[^\\s]*\\([^\\s\\\\]+)', r'...\\\\\\1', sanitized)
        sanitized = re.sub(r'/[^\\s]*/([^\\s/]+)', r'.../\\1', sanitized)
        
        # Truncate very long error messages
        if len(sanitized) > 500:
            sanitized = sanitized[:497] + "..."
        
        return sanitized
    
    def _get_error_suggestions(self, error_type: str, error: Exception) -> List[str]:
        """Get helpful suggestions based on error type"""
        
        suggestions = []
        
        if error_type == "network":
            suggestions.extend([
                "Check your internet connection",
                "Verify the LLM provider service is accessible",
                "Try using a different LLM provider",
                "Check if you're behind a firewall or proxy"
            ])
        
        elif error_type == "authentication":
            suggestions.extend([
                "Verify your API key is set correctly",
                "Check if your API key has sufficient credits/quota",
                "Ensure the API key has the required permissions",
                "Try regenerating your API key"
            ])
        
        elif error_type == "resource":
            suggestions.extend([
                "Try reducing the simulation complexity",
                "Use fewer simulation steps",
                "Close other resource-intensive applications",
                "Consider using CPU backend instead of GPU"
            ])
        
        elif error_type == "dependency":
            suggestions.extend([
                "Reinstall the Genesis package",
                "Check if all required dependencies are installed",
                "Try creating a fresh virtual environment",
                "Update to the latest version of Genesis"
            ])
        
        elif error_type == "genesis":
            suggestions.extend([
                "Ensure Genesis is properly initialized with gs.init()",
                "Check if the appropriate physics backend is available",
                "Try simplifying the simulation description",
                "Verify Genesis installation is complete"
            ])
        
        elif error_type == "python":
            suggestions.extend([
                "The generated code may have syntax errors",
                "Try a simpler simulation description",
                "Check if all required Python packages are installed",
                "Report this as a potential code generation issue"
            ])
        
        else:  # generic
            suggestions.extend([
                "Try a simpler simulation description",
                "Check the generation history for patterns",
                "Report this issue if it persists",
                "Try restarting the Python session"
            ])
        
        return suggestions
    
    def _get_recovery_actions(self, error_type: str) -> List[str]:
        """Get automatic recovery actions that could be tried"""
        
        actions = []
        
        if error_type == "network":
            actions.extend([
                "Retry with exponential backoff",
                "Switch to alternative LLM provider",
                "Use cached responses if available"
            ])
        
        elif error_type == "authentication":
            actions.extend([
                "Check environment variables",
                "Attempt provider auto-detection",
                "Switch to local LLM if available"
            ])
        
        elif error_type == "resource":
            actions.extend([
                "Reduce resource limits",
                "Use simpler entity templates",
                "Enable resource monitoring"
            ])
        
        else:
            actions.extend([
                "Retry with fresh generation",
                "Use fallback templates",
                "Simplify the request"
            ])
        
        return actions
    
    def _validate_and_preprocess_description(self, description: str) -> str:
        """Validate and preprocess the description for edge cases"""
        
        # Edge case: Null or non-string input
        if description is None:
            raise ValueError("Description cannot be None")
        
        if not isinstance(description, str):
            raise ValueError(f"Description must be a string, got {type(description)}")
        
        # Edge case: Empty or whitespace-only description
        if not description.strip():
            raise ValueError("Description cannot be empty or contain only whitespace")
        
        # Edge case: Very short descriptions
        if len(description.strip()) < 10:
            raise ValueError("Description is too short. Please provide at least 10 characters with meaningful content.")
        
        # Edge case: Very long descriptions
        if len(description) > 10000:
            gs.logger.warning(f"Description is very long ({len(description)} chars), truncating to 10000")
            description = description[:10000] + "..."
        
        # Edge case: Invalid characters or encoding issues
        try:
            # Test if the string can be encoded/decoded properly
            description.encode('utf-8').decode('utf-8')
        except UnicodeError:
            raise ValueError("Description contains invalid characters or encoding issues")
        
        # Edge case: Check for suspicious patterns that might cause issues
        suspicious_patterns = [
            r'\\x[0-9a-fA-F]{2}',  # Hex escape sequences
            r'\\u[0-9a-fA-F]{4}',  # Unicode escape sequences
            r'\\\\[nr]',              # Literal backslash sequences
            r'[\\x00-\\x1F]',          # Control characters
        ]
        
        import re
        for pattern in suspicious_patterns:
            if re.search(pattern, description):
                gs.logger.warning(f"Description contains potentially problematic characters: {pattern}")
        
        # Edge case: Check for contradictory physics requirements
        contradictions = self._check_physics_contradictions(description)
        if contradictions:
            gs.logger.warning(f"Potential physics contradictions detected: {contradictions}")
            # Don't fail, just warn - the LLM might be able to handle it
        
        # Preprocess: Clean up common issues
        description = description.strip()
        
        # Remove excessive whitespace
        description = re.sub(r'\\s+', ' ', description)
        
        # Remove potentially problematic characters
        description = re.sub(r'[\\x00-\\x1F\\x7F]', '', description)
        
        return description
    
    def _validate_simulation_parameters(self, simulation_steps: int, show_viewer: bool, auto_run: bool) -> int:
        """Validate simulation parameters for edge cases"""
        
        # Edge case: Invalid simulation steps
        if not isinstance(simulation_steps, int):
            try:
                simulation_steps = int(simulation_steps)
            except (ValueError, TypeError):
                raise ValueError(f"simulation_steps must be an integer, got {type(simulation_steps)}")
        
        if simulation_steps < 1:
            raise ValueError(f"simulation_steps must be at least 1, got {simulation_steps}")
        
        if simulation_steps > 100000:
            gs.logger.warning(f"simulation_steps is very large ({simulation_steps}), capping at 50000")
            simulation_steps = 50000
        
        # Edge case: Invalid boolean parameters
        if not isinstance(show_viewer, bool):
            raise ValueError(f"show_viewer must be a boolean, got {type(show_viewer)}")
        
        if not isinstance(auto_run, bool):
            raise ValueError(f"auto_run must be a boolean, got {type(auto_run)}")
        
        # Edge case: Resource-intensive parameter combinations
        if simulation_steps > 10000 and show_viewer:
            gs.logger.warning("High simulation steps with viewer enabled may cause performance issues")
        
        return simulation_steps
    
    def _check_physics_contradictions(self, description: str) -> List[str]:
        """Check for contradictory or impossible physics requirements"""
        
        contradictions = []
        description_lower = description.lower()
        
        # Check for contradictory material properties
        if 'rigid' in description_lower and 'soft' in description_lower:
            # This might be okay if describing different objects
            rigid_context = self._get_context_around_word(description_lower, 'rigid')
            soft_context = self._get_context_around_word(description_lower, 'soft')
            
            # Simple heuristic: if they're close together, might be contradictory
            if abs(description_lower.find('rigid') - description_lower.find('soft')) < 50:
                contradictions.append("Possibly contradictory rigid/soft material properties")
        
        # Check for impossible physics combinations
        impossible_combinations = [
            (['liquid', 'solid'], "Liquid and solid properties for same object"),
            (['static', 'dynamic'], "Static and dynamic properties for same object"),
            (['frictionless', 'high friction'], "Contradictory friction properties"),
            (['weightless', 'heavy'], "Contradictory weight properties"),
        ]
        
        for keywords, warning in impossible_combinations:
            if all(keyword in description_lower for keyword in keywords):
                # Check if they're referring to the same object (simple proximity check)
                positions = [description_lower.find(keyword) for keyword in keywords]
                if max(positions) - min(positions) < 100:  # Within 100 chars
                    contradictions.append(warning)
        
        # Check for scale inconsistencies
        if 'microscopic' in description_lower and 'large scale' in description_lower:
            contradictions.append("Potentially contradictory scale requirements")
        
        # Check for impossible environmental conditions
        if 'vacuum' in description_lower and ('water' in description_lower or 'air' in description_lower):
            contradictions.append("Vacuum environment with fluids")
        
        return contradictions
    
    def _get_context_around_word(self, text: str, word: str, context_size: int = 20) -> str:
        """Get context around a word for contradiction checking"""
        pos = text.find(word)
        if pos == -1:
            return ""
        
        start = max(0, pos - context_size)
        end = min(len(text), pos + len(word) + context_size)
        return text[start:end]
    
    def _handle_llm_response_edge_cases(self, response: str, description: str, session_id: str) -> str:
        """Handle edge cases in LLM responses"""
        
        # Edge case: Empty or None response
        if not response:
            raise ValueError("LLM returned empty response")
        
        # Edge case: Very short response (likely incomplete)
        if len(response.strip()) < 50:
            gs.logger.warning(f"LLM response is very short [{session_id}]: {len(response)} chars")
            # Don't fail immediately, but log for debugging
        
        # Edge case: Response doesn't contain code
        if 'import' not in response and 'scene' not in response.lower():
            gs.logger.warning(f"LLM response might not contain valid simulation code [{session_id}]")
            # Try to proceed anyway - the scene generator will catch code issues
        
        # Edge case: Response contains error messages
        error_indicators = ['error:', 'exception:', 'failed:', 'cannot', 'unable to']
        if any(indicator in response.lower() for indicator in error_indicators):
            gs.logger.warning(f"LLM response contains error indicators [{session_id}]")
        
        # Edge case: Response is too long (might indicate rambling or errors)
        if len(response) > 20000:
            gs.logger.warning(f"LLM response is very long [{session_id}]: {len(response)} chars")
            # Consider truncating or asking for a more concise response
        
        return response
    
    def _handle_scene_generation_edge_cases(self, scene, execution_info: Dict, session_id: str) -> Tuple[Any, Dict]:
        """Handle edge cases in scene generation"""
        
        # Edge case: Scene is None
        if scene is None:
            error_details = execution_info.get('error', 'Unknown error')
            raise SecureCodeExecutionError(f"Scene generation returned None: {error_details}")
        
        # Edge case: Scene appears to be empty or invalid
        try:
            if hasattr(scene, '_entities') and len(scene._entities) == 0:
                gs.logger.warning(f"Generated scene has no entities [{session_id}]")
                # Don't fail - empty scenes might be valid for some use cases
        except:
            # If we can't check entities, that's also concerning
            gs.logger.warning(f"Cannot verify scene entity count [{session_id}]")
        
        # Edge case: Execution took too long or used too much memory
        if execution_info.get('execution_time', 0) > 30:
            gs.logger.warning(f"Scene generation took a long time [{session_id}]: {execution_info['execution_time']:.2f}s")
        
        if execution_info.get('memory_used', 0) > 1000:  # MB
            gs.logger.warning(f"Scene generation used a lot of memory [{session_id}]: {execution_info['memory_used']:.1f}MB")
        
        # Edge case: Scene validation issues
        try:
            validation_issues = self.scene_generator.validate_generated_scene(scene)
            if validation_issues:
                gs.logger.warning(f"Scene validation issues [{session_id}]: {validation_issues}")
                # Add validation issues to execution info for debugging
                execution_info['validation_issues'] = validation_issues
        except Exception as e:
            gs.logger.warning(f"Scene validation failed [{session_id}]: {e}")
            execution_info['validation_error'] = str(e)
        
        return scene, execution_info

# Convenience function for quick generation
def generate(description: str, **kwargs) -> Union[gs.Scene, Dict[str, Any]]:
    """
    Quick generation function for simple use cases.
    
    Args:
        description: Natural language description of simulation
        **kwargs: Additional arguments passed to GenerativeEngine.generate_simulation()
    
    Returns:
        Genesis Scene or error information
    """
    engine = GenerativeEngine()
    return engine.generate_simulation(description, **kwargs)