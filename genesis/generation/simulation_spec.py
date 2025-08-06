"""
Data structures for representing simulation specifications generated from natural language.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import numpy as np

class PhysicsType(Enum):
    """Supported physics solver types"""
    RIGID = "rigid"
    MPM = "mpm"
    SPH = "sph"
    FEM = "fem"
    PBD = "pbd"
    SF = "sf"  # Stable Fluid
    AVATAR = "avatar"
    TOOL = "tool"

class EntityType(Enum):
    """Common entity categories"""
    ROBOT = "robot"
    OBJECT = "object"
    LIQUID = "liquid"
    SOFT_BODY = "soft_body"
    CLOTH = "cloth"
    PARTICLE_SYSTEM = "particle_system"
    TERRAIN = "terrain"
    CONTAINER = "container"
    TOOL = "tool"

@dataclass
class MaterialProperties:
    """Physical material properties"""
    density: Optional[float] = None
    friction: Optional[float] = None
    restitution: Optional[float] = None  # bounciness
    young_modulus: Optional[float] = None  # stiffness
    poisson_ratio: Optional[float] = None
    viscosity: Optional[float] = None
    color: Optional[Tuple[float, float, float]] = None
    transparency: Optional[float] = None

@dataclass
class Transform:
    """Position, rotation, and scale"""
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)  # euler angles
    scale: Tuple[float, float, float] = (1.0, 1.0, 1.0)

@dataclass 
class EntitySpec:
    """Specification for a single entity in the simulation"""
    name: str
    entity_type: EntityType
    physics_type: PhysicsType
    transform: Transform = field(default_factory=Transform)
    material: MaterialProperties = field(default_factory=MaterialProperties)
    geometry: Dict[str, Any] = field(default_factory=dict)  # shape parameters
    asset_path: Optional[str] = None  # path to URDF/MJCF/mesh file
    interactions: List[str] = field(default_factory=list)  # interaction descriptions
    constraints: List[str] = field(default_factory=list)  # constraint descriptions

@dataclass
class EnvironmentSpec:
    """Specification for the simulation environment"""
    gravity: Tuple[float, float, float] = (0.0, 0.0, -9.81)
    ground_plane: bool = True
    ground_friction: float = 1.0
    boundaries: Optional[Dict[str, Any]] = None
    lighting: Dict[str, Any] = field(default_factory=dict)
    background: Optional[str] = None
    atmosphere: Optional[Dict[str, Any]] = None

@dataclass
class CameraSpec:
    """Camera configuration for visualization"""
    position: Tuple[float, float, float] = (3.0, 3.0, 2.0)
    target: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    fov: float = 45.0
    resolution: Tuple[int, int] = (1024, 768)

@dataclass
class SimulationSpec:
    """Complete specification for a simulation"""
    description: str  # original natural language description
    entities: List[EntitySpec] = field(default_factory=list)
    environment: EnvironmentSpec = field(default_factory=EnvironmentSpec)
    camera: CameraSpec = field(default_factory=CameraSpec)
    simulation_time: float = 10.0
    time_step: float = 0.01
    solver_iterations: int = 10
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_entity(self, entity: EntitySpec):
        """Add an entity to the simulation"""
        self.entities.append(entity)

    def get_entities_by_type(self, entity_type: EntityType) -> List[EntitySpec]:
        """Get all entities of a specific type"""
        return [e for e in self.entities if e.entity_type == entity_type]

    def get_physics_types_used(self) -> List[PhysicsType]:
        """Get list of physics solvers needed for this simulation"""
        return list(set(e.physics_type for e in self.entities))

    def validate(self) -> List[str]:
        """Validate the simulation specification and return any issues"""
        issues = []
        
        if not self.entities:
            issues.append("Simulation has no entities")
        
        if self.time_step <= 0:
            issues.append("Time step must be positive")
            
        if self.simulation_time <= 0:
            issues.append("Simulation time must be positive")
            
        # Check for entity name collisions
        entity_names = [e.name for e in self.entities]
        if len(entity_names) != len(set(entity_names)):
            issues.append("Duplicate entity names found")
            
        return issues