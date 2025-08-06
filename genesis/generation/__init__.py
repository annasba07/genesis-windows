"""
Genesis Generative Engine

A natural language to simulation generation system that allows users to describe
what they want to simulate and automatically creates the appropriate Genesis scene.

SECURITY UPDATE: Now uses secure, sandboxed components to prevent code injection
and ensure safe execution of LLM-generated simulation code.

Main Components:
- GenerativeEngine: Main interface for natural language simulation generation (SECURE)
- LLMInterface: Handles communication with various LLM providers (SECURE)
- EntityLibrary: Template library for common simulation entities
- SceneGenerator: Converts specifications into Genesis scenes (SECURE)
- PromptTemplates: Optimized prompts for simulation generation
"""

from .engine import GenerativeEngine, LLMConfig, LLMInterface, CodeExecutionError
from .secure_llm_interface import LLMProvider, SecureLLMInterface, SecureLLMConfig
from .entity_library import EntityLibrary, EntityTemplate, EntityValidationError
from .secure_scene_generator import SecureSceneGenerator
from .prompt_templates import PromptTemplates
from .simulation_spec import SimulationSpec, EntitySpec, EnvironmentSpec
from .examples import get_example_descriptions, run_example

# Backward compatibility aliases
SceneGenerator = SecureSceneGenerator

__all__ = [
    'GenerativeEngine',
    'LLMInterface', 
    'LLMConfig',
    'LLMProvider',
    'SecureLLMInterface',
    'SecureLLMConfig',
    'EntityLibrary',
    'EntityTemplate',
    'EntityValidationError',
    'SceneGenerator',
    'SecureSceneGenerator',
    'PromptTemplates',
    'SimulationSpec',
    'EntitySpec',
    'EnvironmentSpec',
    'CodeExecutionError',
    'get_example_descriptions',
    'run_example'
]

__version__ = "0.1.0"