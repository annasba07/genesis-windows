"""
Entity Library - Templates and utilities for common simulation entities.

SECURITY UPDATE: Enhanced with input validation and sanitization.
"""

import os
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from pathlib import Path

import genesis as gs
from .simulation_spec import EntitySpec, EntityType, PhysicsType, MaterialProperties, Transform
from .utils.windows_compat import get_safe_path, fix_urdf_path, get_genesis_assets_path

class EntityValidationError(Exception):
    """Raised when entity parameters fail validation"""
    pass

@dataclass
class EntityTemplate:
    """Template for creating common simulation entities"""
    name: str
    description: str
    entity_type: EntityType
    physics_type: PhysicsType
    default_material: MaterialProperties
    geometry_params: Dict[str, Any]
    asset_path: Optional[str] = None
    code_template: Optional[str] = None

class EntityLibrary:
    """Library of common simulation entities with templates for generation"""
    
    def __init__(self):
        self.templates: Dict[str, EntityTemplate] = {}
        self._initialize_templates()
    
    def _validate_template_name(self, template_name: str) -> str:
        """Validate and sanitize template name"""
        if not isinstance(template_name, str):
            raise EntityValidationError("Template name must be a string")
        
        if not template_name.strip():
            raise EntityValidationError("Template name cannot be empty")
        
        # Sanitize the name
        sanitized = template_name.strip().lower()
        
        # Only allow alphanumeric characters and underscores
        if not re.match(r'^[a-z0-9_]+$', sanitized):
            raise EntityValidationError("Template name can only contain letters, numbers, and underscores")
        
        if len(sanitized) > 50:
            raise EntityValidationError("Template name too long (max 50 characters)")
        
        return sanitized
    
    def _validate_position(self, position: Tuple[float, float, float]) -> Tuple[float, float, float]:
        """Validate and sanitize position parameters"""
        if not isinstance(position, (tuple, list)):
            raise EntityValidationError("Position must be a tuple or list")
        
        if len(position) != 3:
            raise EntityValidationError("Position must have exactly 3 coordinates (x, y, z)")
        
        try:
            validated_pos = tuple(float(x) for x in position)
        except (ValueError, TypeError):
            raise EntityValidationError("Position coordinates must be numeric")
        
        # Check for reasonable bounds
        for i, coord in enumerate(validated_pos):
            if abs(coord) > 1000:  # 1km limit
                raise EntityValidationError(f"Position coordinate {i} is too large (max ±1000)")
            
            if not (-1000 <= coord <= 1000):
                raise EntityValidationError(f"Position coordinate {i} is out of reasonable bounds")
            
            # Check for NaN or infinity
            if not (coord == coord and abs(coord) != float('inf')):
                raise EntityValidationError(f"Position coordinate {i} is not a valid number")
        
        return validated_pos
    
    def _validate_kwargs(self, template: EntityTemplate, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and sanitize keyword arguments"""
        validated_kwargs = {}
        
        for key, value in kwargs.items():
            # Validate key
            if not isinstance(key, str):
                raise EntityValidationError("Parameter keys must be strings")
            
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', key):
                raise EntityValidationError(f"Invalid parameter name: {key}")
            
            if len(key) > 50:
                raise EntityValidationError(f"Parameter name too long: {key}")
            
            # Validate value based on type and bounds
            validated_value = self._validate_parameter_value(key, value)
            validated_kwargs[key] = validated_value
        
        return validated_kwargs
    
    def _validate_parameter_value(self, key: str, value: Any) -> Any:
        """Validate individual parameter values"""
        
        # String validation
        if isinstance(value, str):
            if len(value) > 1000:
                raise EntityValidationError(f"String parameter {key} too long (max 1000 chars)")
            
            # Check for dangerous patterns
            dangerous_patterns = ['exec', 'eval', '__import__', 'subprocess', 'os.system']
            if any(pattern in value.lower() for pattern in dangerous_patterns):
                raise EntityValidationError(f"Parameter {key} contains dangerous content")
            
            return value
        
        # Numeric validation
        elif isinstance(value, (int, float)):
            if not (-1e6 <= value <= 1e6):
                raise EntityValidationError(f"Numeric parameter {key} out of reasonable bounds")
            
            # Check for NaN or infinity
            if isinstance(value, float) and (value != value or abs(value) == float('inf')):
                raise EntityValidationError(f"Parameter {key} is not a valid number")
            
            return value
        
        # Boolean validation
        elif isinstance(value, bool):
            return value
        
        # List/tuple validation
        elif isinstance(value, (list, tuple)):
            if len(value) > 100:
                raise EntityValidationError(f"Parameter {key} list too long (max 100 items)")
            
            # Recursively validate list items
            validated_items = [self._validate_parameter_value(f"{key}[{i}]", item) 
                             for i, item in enumerate(value)]
            
            return type(value)(validated_items)
        
        # Dictionary validation
        elif isinstance(value, dict):
            if len(value) > 50:
                raise EntityValidationError(f"Parameter {key} dict too large (max 50 items)")
            
            validated_dict = {}
            for sub_key, sub_value in value.items():
                if not isinstance(sub_key, str):
                    raise EntityValidationError(f"Dict keys in parameter {key} must be strings")
                
                validated_dict[sub_key] = self._validate_parameter_value(f"{key}.{sub_key}", sub_value)
            
            return validated_dict
        
        # Reject other types
        else:
            raise EntityValidationError(f"Parameter {key} has unsupported type: {type(value)}")
    
    def _sanitize_code_template(self, template: EntityTemplate, params: Dict[str, Any]) -> str:
        """Sanitize code template to prevent injection"""
        
        if not template.code_template:
            raise EntityValidationError("Template has no code template")
        
        code = template.code_template
        
        # Check for dangerous patterns in the template itself
        dangerous_patterns = ['exec(', 'eval(', '__import__', 'subprocess', 'os.system']
        for pattern in dangerous_patterns:
            if pattern in code:
                raise EntityValidationError(f"Template contains dangerous code: {pattern}")
        
        # Validate all format parameters exist and are safe
        try:
            # Find all format placeholders
            import string
            formatter = string.Formatter()
            field_names = [field_name for _, field_name, _, _ in formatter.parse(code) if field_name]
            
            # Check all required fields are provided
            for field_name in field_names:
                if field_name not in params:
                    raise EntityValidationError(f"Missing required parameter: {field_name}")
            
            # Format with validated parameters
            formatted_code = code.format(**params)
            
            return formatted_code
            
        except KeyError as e:
            raise EntityValidationError(f"Missing parameter for template: {e}")
        except ValueError as e:
            raise EntityValidationError(f"Invalid template format: {e}")
    
    def _initialize_templates(self):
        """Initialize the library with common entity templates"""
        
        # Robots
        self.templates["franka_arm"] = EntityTemplate(
            name="franka_arm",
            description="Franka Emika Panda robotic arm",
            entity_type=EntityType.ROBOT,
            physics_type=PhysicsType.RIGID,
            default_material=MaterialProperties(density=1000.0, friction=0.8),
            geometry_params={},
            asset_path="assets/urdf/panda_bullet/panda.urdf",
            code_template="""
robot = scene.add_entity(
    gs.morphs.URDF(file="{asset_path}", merge_fixed_links=True),
    material=gs.materials.Rigid(density={density}, friction={friction})
)
"""
        )
        
        self.templates["go2_robot"] = EntityTemplate(
            name="go2_robot", 
            description="Unitree Go2 quadruped robot",
            entity_type=EntityType.ROBOT,
            physics_type=PhysicsType.RIGID,
            default_material=MaterialProperties(density=800.0, friction=0.9),
            geometry_params={},
            asset_path="assets/urdf/go2/urdf/go2.urdf",
            code_template="""
robot = scene.add_entity(
    gs.morphs.URDF(file="{asset_path}"),
    material=gs.materials.Rigid(density={density}, friction={friction})
)
"""
        )
        
        # Basic objects
        self.templates["box"] = EntityTemplate(
            name="box",
            description="Rigid box object",
            entity_type=EntityType.OBJECT,
            physics_type=PhysicsType.RIGID,
            default_material=MaterialProperties(density=1000.0, friction=0.7, restitution=0.3),
            geometry_params={"size": [0.1, 0.1, 0.1]},
            code_template="""
box = scene.add_entity(
    gs.morphs.Box(size={size}),
    material=gs.materials.Rigid(density={density}, friction={friction}, restitution={restitution}),
    pos={pos}
)
"""
        )
        
        self.templates["sphere"] = EntityTemplate(
            name="sphere",
            description="Rigid sphere object",
            entity_type=EntityType.OBJECT,
            physics_type=PhysicsType.RIGID,
            default_material=MaterialProperties(density=1000.0, friction=0.6, restitution=0.8),
            geometry_params={"radius": 0.05},
            code_template="""
sphere = scene.add_entity(
    gs.morphs.Sphere(radius={radius}),
    material=gs.materials.Rigid(density={density}, friction={friction}, restitution={restitution}),
    pos={pos}
)
"""
        )
        
        self.templates["cylinder"] = EntityTemplate(
            name="cylinder",
            description="Rigid cylinder object",
            entity_type=EntityType.OBJECT,
            physics_type=PhysicsType.RIGID,
            default_material=MaterialProperties(density=1000.0, friction=0.7, restitution=0.4),
            geometry_params={"radius": 0.05, "height": 0.1},
            code_template="""
cylinder = scene.add_entity(
    gs.morphs.Cylinder(radius={radius}, height={height}),
    material=gs.materials.Rigid(density={density}, friction={friction}, restitution={restitution}),
    pos={pos}
)
"""
        )
        
        # Soft bodies
        self.templates["soft_cube"] = EntityTemplate(
            name="soft_cube",
            description="Deformable soft cube using FEM",
            entity_type=EntityType.SOFT_BODY,
            physics_type=PhysicsType.FEM,
            default_material=MaterialProperties(density=1000.0, young_modulus=1e6, poisson_ratio=0.3),
            geometry_params={"size": [0.1, 0.1, 0.1]},
            code_template="""
soft_cube = scene.add_entity(
    gs.morphs.Box(size={size}),
    material=gs.materials.FEM.Elastic(
        density={density}, 
        E={young_modulus}, 
        nu={poisson_ratio}
    ),
    pos={pos}
)
"""
        )
        
        self.templates["cloth"] = EntityTemplate(
            name="cloth",
            description="Cloth simulation using PBD",
            entity_type=EntityType.CLOTH,
            physics_type=PhysicsType.PBD,
            default_material=MaterialProperties(density=300.0),
            geometry_params={"size": [1.0, 1.0], "resolution": [20, 20]},
            code_template="""
cloth = scene.add_entity(
    gs.morphs.Plane(size={size}, resolution={resolution}),
    material=gs.materials.PBD.Cloth(density={density}),
    pos={pos}
)
"""
        )
        
        # Liquids
        self.templates["water"] = EntityTemplate(
            name="water",
            description="Liquid water simulation using SPH",
            entity_type=EntityType.LIQUID,
            physics_type=PhysicsType.SPH,
            default_material=MaterialProperties(density=1000.0, viscosity=0.001),
            geometry_params={"volume": [0.2, 0.2, 0.2], "particle_size": 0.01},
            code_template="""
water = scene.add_entity(
    gs.morphs.Box(size={volume}),
    material=gs.materials.SPH.Liquid(density={density}, viscosity={viscosity}),
    pos={pos}
)
"""
        )
        
        # Granular materials
        self.templates["sand"] = EntityTemplate(
            name="sand",
            description="Granular sand simulation using MPM",
            entity_type=EntityType.PARTICLE_SYSTEM,
            physics_type=PhysicsType.MPM,
            default_material=MaterialProperties(density=1500.0, friction=0.9),
            geometry_params={"volume": [0.2, 0.2, 0.1]},
            code_template="""
sand = scene.add_entity(
    gs.morphs.Box(size={volume}),
    material=gs.materials.MPM.Sand(density={density}, friction={friction}),
    pos={pos}
)
"""
        )
        
        # Containers
        self.templates["container"] = EntityTemplate(
            name="container",
            description="Rigid container for holding liquids/particles",
            entity_type=EntityType.CONTAINER,
            physics_type=PhysicsType.RIGID,
            default_material=MaterialProperties(density=2000.0, friction=0.8),
            geometry_params={"size": [0.3, 0.3, 0.2], "thickness": 0.01},
            code_template="""
# Container walls
container_base = scene.add_entity(
    gs.morphs.Box(size=[{size[0]}, {size[1]}, {thickness}]),
    material=gs.materials.Rigid(density={density}, friction={friction}),
    pos=[{pos[0]}, {pos[1]}, {pos[2]}]
)

container_wall1 = scene.add_entity(
    gs.morphs.Box(size=[{thickness}, {size[1]}, {size[2]}]),
    material=gs.materials.Rigid(density={density}, friction={friction}),
    pos=[{pos[0]} - {size[0]}/2, {pos[1]}, {pos[2]} + {size[2]}/2]
)

container_wall2 = scene.add_entity(
    gs.morphs.Box(size=[{thickness}, {size[1]}, {size[2]}]),
    material=gs.materials.Rigid(density={density}, friction={friction}),
    pos=[{pos[0]} + {size[0]}/2, {pos[1]}, {pos[2]} + {size[2]}/2]
)

container_wall3 = scene.add_entity(
    gs.morphs.Box(size=[{size[0]}, {thickness}, {size[2]}]),
    material=gs.materials.Rigid(density={density}, friction={friction}),
    pos=[{pos[0]}, {pos[1]} - {size[1]}/2, {pos[2]} + {size[2]}/2]
)

container_wall4 = scene.add_entity(
    gs.morphs.Box(size=[{size[0]}, {thickness}, {size[2]}]),
    material=gs.materials.Rigid(density={density}, friction={friction}),
    pos=[{pos[0]}, {pos[1]} + {size[1]}/2, {pos[2]} + {size[2]}/2]
)
"""
        )
        
        # Environment elements
        self.templates["ground"] = EntityTemplate(
            name="ground",
            description="Ground plane",
            entity_type=EntityType.TERRAIN,
            physics_type=PhysicsType.RIGID,
            default_material=MaterialProperties(friction=1.0),
            geometry_params={"size": [10.0, 10.0]},
            code_template="""
ground = scene.add_entity(
    gs.morphs.Plane(),
    material=gs.materials.Rigid(friction={friction})
)
"""
        )
    
    def get_template(self, name: str) -> Optional[EntityTemplate]:
        """Get a template by name"""
        return self.templates.get(name)
    
    def list_templates(self) -> List[str]:
        """List all available template names"""
        return list(self.templates.keys())
    
    def get_templates_by_type(self, entity_type: EntityType) -> List[EntityTemplate]:
        """Get all templates of a specific entity type"""
        return [t for t in self.templates.values() if t.entity_type == entity_type]
    
    def get_templates_by_physics(self, physics_type: PhysicsType) -> List[EntityTemplate]:
        """Get all templates using a specific physics solver"""
        return [t for t in self.templates.values() if t.physics_type == physics_type]
    
    def search_templates(self, query: str) -> List[EntityTemplate]:
        """Search templates by name or description"""
        query = query.lower()
        results = []
        for template in self.templates.values():
            if (query in template.name.lower() or 
                query in template.description.lower()):
                results.append(template)
        return results
    
    def generate_entity_code(self, template_name: str, position: Tuple[float, float, float] = (0, 0, 0), **kwargs) -> str:
        """Generate code for creating an entity from a template with full validation"""
        
        # Step 1: Validate and sanitize inputs
        validated_name = self._validate_template_name(template_name)
        template = self.get_template(validated_name)
        
        if not template:
            raise EntityValidationError(f"Template '{validated_name}' not found")
        
        validated_position = self._validate_position(position)
        validated_kwargs = self._validate_kwargs(template, kwargs)
        
        # Step 2: Prepare parameters for code generation
        params = {
            "pos": list(validated_position),
            **template.geometry_params,
            **{k: v for k, v in template.default_material.__dict__.items() if v is not None},
            **validated_kwargs
        }
        
        # Step 3: Add asset path if available (with validation)
        if template.asset_path:
            try:
                # Validate asset path for security
                if not isinstance(template.asset_path, str):
                    raise EntityValidationError("Asset path must be a string")
                
                if any(dangerous in template.asset_path for dangerous in ['..', '~', '$', '|', ';', '&']):
                    raise EntityValidationError("Asset path contains dangerous characters")
                
                assets_dir = get_genesis_assets_path()
                asset_path = f"{assets_dir}/{template.asset_path}"
                params["asset_path"] = fix_urdf_path(asset_path)
            except Exception as e:
                gs.logger.warning(f"Could not resolve asset path for {template.name}: {e}")
                # Fallback to relative path (also validated)
                params["asset_path"] = fix_urdf_path(template.asset_path)
        
        # Step 4: Generate and validate code
        try:
            return self._sanitize_code_template(template, params)
        except Exception as e:
            raise EntityValidationError(f"Failed to generate code for template '{validated_name}': {e}")
    
    def get_library_info(self) -> Dict[str, Any]:
        """Get information about the entity library"""
        info = {
            "total_templates": len(self.templates),
            "by_type": {},
            "by_physics": {}
        }
        
        # Count by entity type
        for entity_type in EntityType:
            count = len(self.get_templates_by_type(entity_type))
            if count > 0:
                info["by_type"][entity_type.value] = count
        
        # Count by physics type
        for physics_type in PhysicsType:
            count = len(self.get_templates_by_physics(physics_type))
            if count > 0:
                info["by_physics"][physics_type.value] = count
        
        return info