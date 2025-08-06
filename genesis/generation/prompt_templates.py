"""
Prompt templates for guiding LLM generation of Genesis simulations.
"""

from typing import Dict, List, Any
from .entity_library import EntityLibrary

class PromptTemplates:
    """Collection of optimized prompts for different simulation generation tasks"""
    
    def __init__(self, entity_library: EntityLibrary):
        self.entity_library = entity_library
    
    def get_system_prompt(self) -> str:
        """Get the main system prompt for Genesis simulation generation"""
        
        library_info = self.entity_library.get_library_info()
        available_templates = ", ".join(self.entity_library.list_templates())
        
        return f"""You are an expert Genesis physics simulation developer. Your task is to generate complete, executable Python code that creates realistic physics simulations based on natural language descriptions.

## Genesis Framework Knowledge

### Core Components:
- `gs.Scene()`: Main simulation container
- `scene.add_entity()`: Add objects to simulation
- `gs.morphs.*`: Geometry definitions (Box, Sphere, Cylinder, Plane, URDF, etc.)
- `gs.materials.*`: Physics materials (Rigid, FEM.Elastic, SPH.Liquid, MPM.Sand, PBD.Cloth, etc.)

### Physics Solvers Available:
- **Rigid**: For solid objects, robots, containers
- **FEM**: For deformable solids, soft bodies
- **SPH**: For liquids, water, viscous fluids
- **MPM**: For granular materials, sand, snow
- **PBD**: For cloth, ropes, soft constraints
- **SF**: For smoke, gases, fluid dynamics
- **Avatar**: For character animation
- **Tool**: For mesh-based interactions

### Entity Library Available ({library_info['total_templates']} templates):
{available_templates}

### Material Properties:
- `density`: Mass per unit volume (kg/m³)
- `friction`: Surface friction coefficient (0-1+)
- `restitution`: Bounciness (0-1, where 1 = perfectly elastic)
- `E` (Young's modulus): Stiffness for deformable materials
- `nu` (Poisson ratio): Volume conservation (typically 0.2-0.4)
- `viscosity`: Fluid thickness resistance

### Common Patterns:

1. **Basic Setup**:
```python
import genesis as gs
gs.init()
scene = gs.Scene()
```

2. **Add Ground**:
```python
ground = scene.add_entity(gs.morphs.Plane(), material=gs.materials.Rigid(friction=1.0))
```

3. **Add Robot**:
```python
robot = scene.add_entity(
    gs.morphs.URDF(file="assets/urdf/panda_bullet/panda.urdf"),
    material=gs.materials.Rigid(density=1000.0)
)
```

4. **Simulation Loop**:
```python
scene.build()
for i in range(1000):
    scene.step()
```

### Generation Guidelines:
1. **Always include complete executable code** with imports and simulation loop
2. **Use appropriate physics solvers** for each entity type
3. **Set realistic material properties** based on real-world values
4. **Position objects logically** to create interesting interactions
5. **Include visualization setup** for better user experience
6. **Add comments** explaining key simulation aspects
7. **Handle edge cases** like collision avoidance in initial positioning

Generate clean, well-structured Python code that demonstrates the described simulation scenario."""

    def get_entity_specific_prompt(self, entity_types: List[str]) -> str:
        """Get additional context for specific entity types"""
        
        context = "### Specific Entity Guidance:\n\n"
        
        for entity_type in entity_types:
            if "robot" in entity_type.lower():
                context += """
**Robots**:
- Use URDF files from assets/urdf/ directory
- Set appropriate density (800-1200 kg/m³)
- Enable merge_fixed_links=True for performance
- Consider joint limits and control modes
"""
            
            if "liquid" in entity_type.lower() or "water" in entity_type.lower():
                context += """
**Liquids**:
- Use SPH solver with gs.materials.SPH.Liquid()
- Typical water density: 1000 kg/m³
- Viscosity: water=0.001, honey=10.0, oil=0.1
- Start with container or above ground
"""
            
            if "soft" in entity_type.lower() or "deform" in entity_type.lower():
                context += """
**Soft Bodies**:
- Use FEM solver with gs.materials.FEM.Elastic()
- Young's modulus: rubber=1e6, steel=200e9, biological=1e4-1e7
- Poisson ratio: rubber=0.5, metal=0.3, biological=0.4
"""
            
            if "cloth" in entity_type.lower():
                context += """
**Cloth**:
- Use PBD solver with gs.materials.PBD.Cloth()
- Low density: 200-500 kg/m³
- High resolution for realistic behavior
- Consider attachment points
"""
            
            if "granular" in entity_type.lower() or "sand" in entity_type.lower():
                context += """
**Granular Materials**:
- Use MPM solver with gs.materials.MPM.Sand()
- Sand density: ~1500 kg/m³
- High friction: 0.8-1.2
- Consider angle of repose
"""
        
        return context
    
    def get_interaction_prompt(self, interactions: List[str]) -> str:
        """Get guidance for specific interactions"""
        
        context = "### Interaction Guidelines:\n\n"
        
        for interaction in interactions:
            if "grasp" in interaction.lower() or "pick" in interaction.lower():
                context += """
**Grasping/Picking**:
- Position robot arm near object
- Use inverse kinematics if available
- Set appropriate friction on gripper
- Consider object weight and gripper strength
"""
            
            if "pour" in interaction.lower():
                context += """
**Pouring**:
- Tilt container at appropriate angle
- Use liquid physics (SPH)
- Ensure receiving container is positioned correctly
- Consider splash effects
"""
            
            if "collision" in interaction.lower() or "impact" in interaction.lower():
                context += """
**Collisions**:
- Set appropriate restitution values
- Consider mass ratios for realistic impacts
- Ensure objects start separated
- Use rigid body physics for hard impacts
"""
            
            if "deform" in interaction.lower() or "squash" in interaction.lower():
                context += """
**Deformation**:
- Use FEM or MPM solvers
- Set appropriate stiffness values
- Consider contact forces
- Balance realism with stability
"""
        
        return context
    
    def get_environment_prompt(self, environment_description: str) -> str:
        """Get guidance for environment setup"""
        
        context = "### Environment Setup:\n\n"
        
        if "table" in environment_description.lower():
            context += """
**Table Environment**:
```python
table = scene.add_entity(
    gs.morphs.Box(size=[1.0, 0.6, 0.05]),
    material=gs.materials.Rigid(friction=0.8),
    pos=[0, 0, 0.4]
)
```
"""
        
        if "slope" in environment_description.lower() or "ramp" in environment_description.lower():
            context += """
**Sloped Terrain**:
```python
ramp = scene.add_entity(
    gs.morphs.Box(size=[2.0, 1.0, 0.1]),
    material=gs.materials.Rigid(friction=0.6),
    pos=[0, 0, 0],
    quat=gs.utils.quat_from_euler([0.2, 0, 0])  # 0.2 radian tilt
)
```
"""
        
        if "container" in environment_description.lower() or "bowl" in environment_description.lower():
            context += """
**Container Environment**:
- Create walls using multiple box entities
- Leave top open for filling
- Set high friction on interior surfaces
- Position appropriately for pouring/filling
"""
        
        return context
    
    def get_debugging_prompt(self) -> str:
        """Get prompt for common debugging and troubleshooting"""
        
        return """
### Common Issues and Solutions:

1. **Objects falling through ground**: Ensure ground is added before other entities
2. **Unrealistic physics**: Check material properties (density, friction, stiffness)
3. **Simulation instability**: Reduce time step or increase solver iterations
4. **Collision issues**: Verify object positions don't overlap initially
5. **Performance issues**: Use appropriate solver for each entity type
6. **Visualization problems**: Ensure scene.build() is called before stepping

### Performance Tips:
- Use rigid solver for static/kinematic objects
- Minimize particle count for SPH/MPM
- Use appropriate mesh resolution
- Consider solver coupling when mixing physics types
"""
    
    def create_full_prompt(self, description: str, entity_types: List[str] = None, 
                          interactions: List[str] = None, 
                          environment: str = None) -> str:
        """Create a complete, context-aware prompt"""
        
        prompt_parts = [
            self.get_system_prompt(),
            ""
        ]
        
        if entity_types:
            prompt_parts.extend([
                self.get_entity_specific_prompt(entity_types),
                ""
            ])
        
        if interactions:
            prompt_parts.extend([
                self.get_interaction_prompt(interactions),
                ""
            ])
        
        if environment:
            prompt_parts.extend([
                self.get_environment_prompt(environment),
                ""
            ])
        
        prompt_parts.extend([
            self.get_debugging_prompt(),
            "",
            f"### Task Description:\n{description}",
            "",
            "Generate complete, executable Python code for this simulation:"
        ])
        
        return "\n".join(prompt_parts)