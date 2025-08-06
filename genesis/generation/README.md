# Genesis Generative Engine

The Genesis Generative Engine enables natural language simulation generation, allowing you to describe what you want to simulate and automatically create complete Genesis physics simulations.

## 🚀 Quick Start

```python
import genesis as gs

# Initialize Genesis
gs.init()

# Method 1: Quick generation
scene = gs.generate("A robotic arm picking up a red cube from a table")

# Method 2: Full engine control
from genesis.generation import GenerativeEngine

engine = GenerativeEngine()
scene = engine.generate_simulation(
    "Water pouring from a pitcher into a glass with splash effects",
    show_viewer=True
)
```

## 🎯 Features

- **Natural Language Processing**: Describe simulations in plain English
- **Multi-Physics Support**: Automatically selects appropriate solvers (Rigid, SPH, FEM, MPM, PBD, SF)
- **Smart Entity Recognition**: Understands robots, liquids, soft bodies, cloth, granular materials
- **Multiple LLM Providers**: OpenAI, Anthropic, and local models (Ollama)
- **Template Library**: Extensive collection of pre-built entity templates
- **Safe Code Execution**: Sandboxed execution with error handling and retry logic
- **Scene Enhancement**: Add elements to existing scenes

## 📦 Installation

### Windows Users
For comprehensive Windows setup, see [WINDOWS_SETUP.md](../../WINDOWS_SETUP.md) or run:
```cmd
scripts\setup_genesis_windows.bat
```

### General Installation
The generative engine requires additional dependencies for LLM integration:

```bash
# For OpenAI
pip install openai

# For Anthropic Claude
pip install anthropic

# For local models (Ollama)
# Install Ollama separately, then use any supported model
```

## 🛠️ Configuration

### LLM Provider Setup

**OpenAI:**
```python
import os
os.environ["OPENAI_API_KEY"] = "your-api-key"

# Or configure directly
from genesis.generation import LLMConfig, LLMProvider, GenerativeEngine

config = LLMConfig(
    provider=LLMProvider.OPENAI,
    model="gpt-4-turbo-preview",
    api_key="your-api-key"
)
engine = GenerativeEngine(llm_config=config)
```

**Anthropic Claude:**
```python
os.environ["ANTHROPIC_API_KEY"] = "your-api-key"

config = LLMConfig(
    provider=LLMProvider.ANTHROPIC,
    model="claude-3-haiku-20240307"
)
```

**Local Models (Ollama):**
```bash
# Install and run Ollama
ollama pull codellama:7b
ollama serve
```

```python
config = LLMConfig(
    provider=LLMProvider.LOCAL,
    model="codellama:7b",
    base_url="http://localhost:11434"
)
```

## 📚 Usage Examples

### Basic Simulations

```python
import genesis as gs
gs.init()

# Rigid body physics
scene = gs.generate("A ball bouncing on a table")

# Robotics
scene = gs.generate("Franka arm grasping a soft cube")

# Fluid dynamics
scene = gs.generate("Water filling a container from above")

# Cloth simulation
scene = gs.generate("Cloth falling and draping over a sphere")

# Granular materials
scene = gs.generate("Sand pouring from a funnel into a box")
```

### Advanced Multi-Physics

```python
description = """
A complex scene with multiple physics types:
- A robotic arm (rigid body)
- Pouring water (SPH fluid) 
- Into a container with sand (MPM granular)
- While a cloth (PBD) covers part of the setup
- On a table with realistic lighting
"""

scene = gs.generate(description, simulation_steps=2000)
```

### Scene Enhancement

```python
# Start with an existing scene
scene = gs.Scene()
ground = scene.add_entity(gs.morphs.Plane())

# Add elements using natural language
scene.add_from_description("A red bouncy ball falling from height")
scene.add_from_description("A robot arm positioned to catch the ball")

scene.build()
```

### Code Generation Only

```python
from genesis.generation import GenerativeEngine

engine = GenerativeEngine()
code = engine.generate_code_only("Two robots playing catch with a ball")
print(code)
```

## 🧩 Entity Templates

The engine includes templates for common entities:

### Robots
- `franka_arm`: Franka Emika Panda robotic arm
- `go2_robot`: Unitree Go2 quadruped robot

### Objects  
- `box`, `sphere`, `cylinder`: Basic rigid shapes
- `soft_cube`: Deformable FEM cube
- `cloth`: PBD cloth simulation

### Materials
- `water`: SPH liquid simulation
- `sand`: MPM granular material
- `container`: Multi-wall rigid container

### Environments
- `ground`: Basic ground plane
- `table`: Table surface for manipulation tasks

## 🎛️ API Reference

### GenerativeEngine

```python
class GenerativeEngine:
    def __init__(self, llm_config=None, max_retries=3)
    
    def generate_simulation(self, description: str, 
                          show_viewer: bool = True,
                          simulation_steps: int = 1000,
                          auto_run: bool = True,
                          return_code: bool = False) -> Union[gs.Scene, Dict]
    
    def generate_code_only(self, description: str) -> str
    
    def get_available_templates(self) -> List[str]
    
    def get_engine_status(self) -> Dict[str, Any]
```

### Convenience Functions

```python
# Quick generation
gs.generate(description, **kwargs) -> gs.Scene

# Scene enhancement  
gs.quick_scene(description) -> gs.Scene
gs.enhance_scene(scene, description) -> gs.Scene
```

### Scene Class Extensions

```python
# These methods are automatically added to gs.Scene
scene.add_from_description(description) -> gs.Scene
gs.Scene.generate_from_description(description) -> gs.Scene
```

## 🏃‍♂️ Running Examples

### Predefined Examples

```python
from genesis.generation import run_example, get_example_descriptions

# List available examples
examples = get_example_descriptions()
for key, info in examples.items():
    print(f"{key}: {info['title']} ({info['complexity']})")

# Run specific example
scene = run_example("basic_robotics")
scene = run_example("liquid_dynamics") 
scene = run_example("multi_physics")
```

### Interactive Demo

```python
# Run interactive demo
python -m genesis.generation.examples

# Or run the standalone demo
python examples/generative_engine_demo.py
```

## 🐛 Troubleshooting

### Common Issues

**No LLM provider available:**
```python
# Check available providers
from genesis.generation import GenerativeEngine
engine = GenerativeEngine()
print(engine.get_engine_status())
```

**Generation failures:**
- Check your API keys are set correctly
- Verify network connectivity for API providers
- Try simpler descriptions first
- Check the generation history for error details

**Physics simulation issues:**
- Ensure Genesis is properly initialized with `gs.init()`
- Check that appropriate backends are available (GPU/CPU)
- Review generated code for physics parameter issues

### Error Handling

```python
result = gs.generate("complex simulation")

if isinstance(result, dict) and not result.get("success", True):
    print(f"Generation failed: {result['error']}")
    if "last_code" in result:
        print("Generated code:")
        print(result["last_code"])
else:
    print("Success!")
    result.build()
```

### Debugging

```python
engine = GenerativeEngine()

# Generate with detailed output
scene, code = engine.generate_simulation(
    "your description",
    return_code=True
)

# Check generation history
history = engine.get_generation_history()
for record in history:
    print(f"Success: {record['success']}")
    if not record['success']:
        print(f"Error: {record.get('error', 'Unknown')}")
```

## 🎨 Customization

### Custom Entity Templates

```python
from genesis.generation import EntityLibrary, EntityTemplate, EntityType, PhysicsType

library = EntityLibrary()

# Create custom template
custom_template = EntityTemplate(
    name="my_robot",
    description="Custom robot description",
    entity_type=EntityType.ROBOT,
    physics_type=PhysicsType.RIGID,
    asset_path="path/to/robot.urdf",
    code_template="scene.add_entity(gs.morphs.URDF(file='{asset_path}'))"
)

# Add to library
library.templates["my_robot"] = custom_template
```

### Custom Prompts

```python
from genesis.generation import PromptTemplates

prompts = PromptTemplates(entity_library)

# Create specialized prompt
system_prompt = prompts.create_full_prompt(
    description="your description",
    entity_types=["robot", "liquid"],
    interactions=["grasp", "pour"],
    environment="table setup"
)
```

## 🤝 Contributing

The generative engine is designed to be extensible:

1. **Add Entity Templates**: Extend the EntityLibrary with new templates
2. **Support New LLM Providers**: Implement BaseLLMProvider interface
3. **Improve Prompts**: Enhance PromptTemplates for better generation
4. **Add Physics Solvers**: Support new Genesis physics solvers

## 📄 License

This generative engine extension follows the same Apache 2.0 license as Genesis.

## 🙏 Acknowledgments

Built on top of the excellent Genesis physics engine by the Genesis team.
Leverages state-of-the-art language models for natural language understanding.

---

**Get Started:** Try `gs.generate("your first simulation idea")` and see the magic! 🪄