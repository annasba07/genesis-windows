"""
Integration utilities for adding generative capabilities to existing Genesis classes.
"""

import genesis as gs
from typing import Optional, Union, Dict, Any
from .engine import GenerativeEngine
from .llm_interface import LLMConfig

# Global generative engine instance for Scene integration
_global_engine: Optional[GenerativeEngine] = None

def get_global_engine() -> GenerativeEngine:
    """Get or create the global generative engine instance"""
    global _global_engine
    if _global_engine is None:
        _global_engine = GenerativeEngine()
    return _global_engine

def set_global_engine_config(llm_config: LLMConfig):
    """Set the configuration for the global generative engine"""
    global _global_engine
    _global_engine = GenerativeEngine(llm_config=llm_config)

# Monkey patch the Scene class to add generative methods
def add_from_description(self, description: str, **kwargs) -> Union[gs.Scene, Dict[str, Any]]:
    """
    Generate and add entities to this scene from a natural language description.
    
    This method extends the existing Genesis Scene with generative capabilities.
    Instead of creating a new scene, it adds the generated entities to the current scene.
    
    Args:
        description: Natural language description of what to add to the scene
        **kwargs: Additional arguments for generation
        
    Returns:
        The updated scene or error information
    """
    
    engine = get_global_engine()
    
    if not engine.llm_interface.is_available():
        return {
            "success": False,
            "error": "No LLM provider available. Please configure OpenAI, Anthropic, or local LLM."
        }
    
    # Modify the description to work with existing scene
    modified_description = f"""
    Add the following to an existing Genesis scene:
    {description}
    
    Important: 
    - Do not create a new scene with gs.Scene()
    - Do not call gs.init() 
    - Assume the scene object already exists and is named 'scene'
    - Only add new entities using scene.add_entity()
    - Do not call scene.build() or scene.step()
    """
    
    try:
        # Generate code for adding entities
        code = engine.generate_code_only(modified_description)
        
        # Clean up the generated code to remove scene creation
        cleaned_code = _clean_code_for_existing_scene(code)
        
        # Execute the code in context of this scene
        execution_env = {
            'scene': self,
            'gs': gs,
            'genesis': gs
        }
        
        # Add numpy and other common imports
        try:
            import numpy as np
            execution_env['np'] = np
            execution_env['numpy'] = np
        except ImportError:
            pass
        
        exec(cleaned_code, execution_env)
        
        gs.logger.info(f"Successfully added entities from description: '{description[:50]}...'")
        return self
        
    except Exception as e:
        error_msg = f"Failed to add entities from description: {e}"
        gs.logger.error(error_msg)
        return {
            "success": False,
            "error": error_msg,
            "description": description
        }

def generate_scene_from_description(description: str, **kwargs) -> Union[gs.Scene, Dict[str, Any]]:
    """
    Class method to create a complete new scene from description.
    
    This is equivalent to using GenerativeEngine directly but integrated into the Scene class.
    """
    engine = get_global_engine()
    return engine.generate_simulation(description, **kwargs)

def _clean_code_for_existing_scene(code: str) -> str:
    """Clean generated code to work with existing scene"""
    
    lines = code.split('\n')
    cleaned_lines = []
    
    skip_patterns = [
        'import genesis',
        'import gs',
        'gs.init()',
        'genesis.init()',
        'scene = gs.Scene()',
        'scene = genesis.Scene()',
        'scene.build()',
        'scene.step()',
        'for i in range',
        'viewer'  # Skip viewer-related code
    ]
    
    for line in lines:
        line_clean = line.strip()
        
        # Skip lines that shouldn't be included
        if any(pattern in line_clean for pattern in skip_patterns):
            continue
            
        # Skip empty lines and comments at the start
        if not line_clean or line_clean.startswith('#'):
            continue
            
        cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines)

# Add the methods to the Scene class
# This is a monkey patch approach - in a real implementation, you might want to 
# modify the Scene class directly or use inheritance

def _patch_scene_class():
    """Add generative methods to the Genesis Scene class"""
    
    # Only patch if Scene class exists and hasn't been patched already
    if hasattr(gs, 'Scene') and not hasattr(gs.Scene, 'add_from_description'):
        gs.Scene.add_from_description = add_from_description
        gs.Scene.generate_from_description = staticmethod(generate_scene_from_description)
        
        gs.logger.info("Genesis Scene class enhanced with generative capabilities")

# Utility functions for easy access
def configure_generative_engine(llm_config: Optional[LLMConfig] = None):
    """Configure the generative engine for Scene integration"""
    
    if llm_config:
        set_global_engine_config(llm_config)
    
    # Patch the Scene class
    _patch_scene_class()
    
    engine = get_global_engine()
    if engine.llm_interface.is_available():
        provider_info = engine.llm_interface.get_provider_info()
        gs.logger.info(f"Generative engine configured with {provider_info['provider']}")
    else:
        gs.logger.warning("Generative engine configured but no LLM provider available")

def is_generative_available() -> bool:
    """Check if generative capabilities are available"""
    try:
        engine = get_global_engine()
        return engine.llm_interface.is_available()
    except:
        return False

# Auto-configure when module is imported (optional)
def auto_configure():
    """Automatically configure generative capabilities if possible"""
    try:
        configure_generative_engine()
    except Exception as e:
        gs.logger.debug(f"Auto-configuration of generative engine failed: {e}")

# Example usage functions
def quick_scene(description: str, **kwargs) -> Union[gs.Scene, Dict[str, Any]]:
    """Quick function to generate a scene from description"""
    return generate_scene_from_description(description, **kwargs)

def enhance_scene(scene: gs.Scene, description: str) -> Union[gs.Scene, Dict[str, Any]]:
    """Quick function to enhance an existing scene"""
    return scene.add_from_description(description)

# Only auto-configure if Genesis is initialized
if hasattr(gs, '_initialized') and gs._initialized:
    auto_configure()