"""
Advanced AI Capabilities for Genesis Generative Engine

Implements multimodal input support, iterative refinement, physics-aware generation,
and learning capabilities to dramatically improve generation quality and user experience.
"""

import base64
import io
import json
import time
import hashlib
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from dataclasses import dataclass, field
from pathlib import Path
import logging

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

import genesis as gs

logger = logging.getLogger(__name__)

@dataclass
class MultiModalInput:
    """Container for multimodal input data"""
    text: Optional[str] = None
    image_path: Optional[str] = None
    image_data: Optional[bytes] = None
    video_path: Optional[str] = None
    audio_path: Optional[str] = None
    sketch_data: Optional[Dict] = None  # For drawing/sketching input
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class RefinementStep:
    """Single step in iterative refinement process"""
    step_id: str
    user_feedback: str
    feedback_type: str  # "correction", "enhancement", "style", "physics"
    timestamp: float
    applied: bool = False
    improvement_score: Optional[float] = None

@dataclass
class PhysicsConstraint:
    """Physics constraint for validation"""
    constraint_type: str  # "material", "collision", "stability", "performance"
    description: str
    severity: str  # "error", "warning", "suggestion"
    auto_fixable: bool = False
    suggested_fix: Optional[str] = None

class ImageAnalyzer:
    """Analyzes images to extract simulation-relevant information"""
    
    def __init__(self):
        if not PIL_AVAILABLE:
            logger.warning("PIL not available - image analysis will be limited")
        if not OPENCV_AVAILABLE:
            logger.warning("OpenCV not available - advanced image analysis disabled")
    
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """Analyze image and extract relevant features"""
        if not PIL_AVAILABLE:
            return {"error": "PIL not available for image analysis"}
        
        try:
            image = Image.open(image_path)
            
            # Basic image properties
            analysis = {
                "size": image.size,
                "mode": image.mode,
                "format": image.format,
                "objects_detected": [],
                "scene_type": "unknown",
                "suggested_physics": [],
                "color_palette": self._extract_colors(image),
                "complexity_score": self._calculate_complexity(image)
            }
            
            # Detect basic shapes and objects (simplified - would use ML models in production)
            objects = self._detect_basic_shapes(image)
            analysis["objects_detected"] = objects
            
            # Infer physics based on detected objects
            physics_suggestions = self._infer_physics_from_objects(objects)
            analysis["suggested_physics"] = physics_suggestions
            
            # Determine scene type
            analysis["scene_type"] = self._classify_scene_type(objects, analysis["color_palette"])
            
            return analysis
            
        except Exception as e:
            logger.error(f"Image analysis failed: {e}")
            return {"error": str(e)}
    
    def _extract_colors(self, image: Image.Image) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from image"""
        # Convert to RGB and get dominant colors
        rgb_image = image.convert('RGB')
        colors = rgb_image.getcolors(maxcolors=256*256*256)
        
        if colors:
            # Get top 5 most common colors
            sorted_colors = sorted(colors, key=lambda x: x[0], reverse=True)[:5]
            return [color[1] for color in sorted_colors]
        
        return []
    
    def _detect_basic_shapes(self, image: Image.Image) -> List[Dict]:
        """Detect basic shapes in image (simplified implementation)"""
        objects = []
        
        # This is a placeholder - in production would use computer vision models
        # For now, return some example detections based on image characteristics
        width, height = image.size
        
        # Simple heuristics based on image properties
        if width > height:
            objects.append({"type": "rectangular_object", "confidence": 0.7, "position": "center"})
        else:
            objects.append({"type": "vertical_object", "confidence": 0.6, "position": "center"})
        
        # Add some generic objects that are common in simulations
        objects.extend([
            {"type": "surface", "confidence": 0.8, "position": "bottom"},
            {"type": "object_group", "confidence": 0.5, "position": "center"}
        ])
        
        return objects
    
    def _calculate_complexity(self, image: Image.Image) -> float:
        """Calculate scene complexity score (0-1)"""
        # Simple complexity based on image properties
        width, height = image.size
        pixel_count = width * height
        
        # Normalize based on typical image sizes
        complexity = min(pixel_count / (1920 * 1080), 1.0)
        
        return complexity
    
    def _infer_physics_from_objects(self, objects: List[Dict]) -> List[str]:
        """Infer physics requirements from detected objects"""
        physics = []
        
        object_types = [obj["type"] for obj in objects]
        
        # Mapping of objects to physics types
        physics_mapping = {
            "liquid": ["SPH", "fluid_dynamics"],
            "cloth": ["PBD", "soft_body"],
            "robot": ["rigid_body", "articulated"],
            "ball": ["rigid_body", "collision"],
            "surface": ["rigid_body", "static"],
            "rope": ["PBD", "constraint"],
            "sand": ["MPM", "granular"]
        }
        
        for obj_type in object_types:
            for key, physics_types in physics_mapping.items():
                if key in obj_type.lower():
                    physics.extend(physics_types)
        
        return list(set(physics))  # Remove duplicates
    
    def _classify_scene_type(self, objects: List[Dict], colors: List[Tuple]) -> str:
        """Classify the type of scene"""
        object_types = [obj["type"] for obj in objects]
        
        # Simple classification rules
        if any("liquid" in obj for obj in object_types):
            return "fluid_simulation"
        elif any("robot" in obj for obj in object_types):
            return "robotics"
        elif any("cloth" in obj for obj in object_types):
            return "soft_body"
        elif len(objects) > 5:
            return "complex_scene"
        else:
            return "basic_physics"

class VideoAnalyzer:
    """Analyzes videos to extract motion and temporal information"""
    
    def __init__(self):
        if not OPENCV_AVAILABLE:
            logger.warning("OpenCV not available - video analysis disabled")
    
    def analyze_video(self, video_path: str, max_frames: int = 30) -> Dict[str, Any]:
        """Analyze video and extract motion patterns"""
        if not OPENCV_AVAILABLE:
            return {"error": "OpenCV not available for video analysis"}
        
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                return {"error": f"Could not open video: {video_path}"}
            
            # Video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 0
            
            analysis = {
                "duration": duration,
                "fps": fps,
                "frame_count": frame_count,
                "motion_patterns": [],
                "key_movements": [],
                "physics_requirements": [],
                "suggested_parameters": {}
            }
            
            # Sample frames for analysis
            frame_interval = max(1, frame_count // max_frames)
            frames_analyzed = 0
            
            prev_frame = None
            motion_vectors = []
            
            while frames_analyzed < max_frames:
                cap.set(cv2.CAP_PROP_POS_FRAMES, frames_analyzed * frame_interval)
                ret, frame = cap.read()
                
                if not ret:
                    break
                
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                if prev_frame is not None:
                    # Calculate optical flow (motion)
                    flow = cv2.calcOpticalFlowPyrLK(
                        prev_frame, gray, 
                        np.array([[gray.shape[1]//2, gray.shape[0]//2]], dtype=np.float32),
                        None
                    )
                    
                    if flow[0] is not None:
                        motion_vectors.append(flow[0][0])
                
                prev_frame = gray
                frames_analyzed += 1
            
            cap.release()
            
            # Analyze motion patterns
            if motion_vectors:
                analysis.update(self._analyze_motion_patterns(motion_vectors, fps))
            
            return analysis
            
        except Exception as e:
            logger.error(f"Video analysis failed: {e}")
            return {"error": str(e)}
    
    def _analyze_motion_patterns(self, motion_vectors: List, fps: float) -> Dict[str, Any]:
        """Analyze motion patterns from optical flow data"""
        if not motion_vectors:
            return {}
        
        # Convert to numpy for analysis
        vectors = np.array(motion_vectors)
        
        # Calculate motion statistics
        motion_magnitude = np.linalg.norm(vectors, axis=1)
        avg_speed = np.mean(motion_magnitude) * fps  # Convert to units per second
        max_speed = np.max(motion_magnitude) * fps
        
        # Detect motion patterns
        patterns = []
        if avg_speed < 5:
            patterns.append("slow_motion")
        elif avg_speed > 50:
            patterns.append("fast_motion")
        else:
            patterns.append("normal_motion")
        
        # Detect acceleration patterns
        if len(motion_magnitude) > 1:
            acceleration = np.diff(motion_magnitude)
            if np.std(acceleration) > np.mean(acceleration):
                patterns.append("variable_acceleration")
            else:
                patterns.append("constant_velocity")
        
        return {
            "motion_patterns": patterns,
            "avg_speed": float(avg_speed),
            "max_speed": float(max_speed),
            "suggested_parameters": {
                "simulation_steps": max(1000, int(avg_speed * 20)),  # More steps for faster motion
                "time_step": min(0.01, 1.0 / max_speed) if max_speed > 0 else 0.01
            }
        }

class IterativeRefinementEngine:
    """Handles iterative refinement of simulations based on user feedback"""
    
    def __init__(self, base_engine):
        self.base_engine = base_engine
        self.refinement_sessions: Dict[str, List[RefinementStep]] = {}
        self.learned_patterns: Dict[str, Any] = {}
        self.feedback_classifier = FeedbackClassifier()
    
    def create_refinement_session(self, session_id: str, initial_description: str) -> str:
        """Create a new refinement session"""
        self.refinement_sessions[session_id] = []
        logger.info(f"Created refinement session: {session_id}")
        return session_id
    
    def add_feedback(self, session_id: str, feedback: str, feedback_type: Optional[str] = None) -> RefinementStep:
        """Add user feedback to refinement session"""
        if session_id not in self.refinement_sessions:
            raise ValueError(f"Refinement session {session_id} not found")
        
        # Classify feedback type if not provided
        if not feedback_type:
            feedback_type = self.feedback_classifier.classify_feedback(feedback)
        
        step = RefinementStep(
            step_id=f"{session_id}_{len(self.refinement_sessions[session_id])}",
            user_feedback=feedback,
            feedback_type=feedback_type,
            timestamp=time.time()
        )
        
        self.refinement_sessions[session_id].append(step)
        logger.info(f"Added feedback to session {session_id}: {feedback_type}")
        
        return step
    
    def refine_simulation(self, session_id: str, current_description: str) -> Tuple[str, List[str]]:
        """Refine simulation based on accumulated feedback"""
        if session_id not in self.refinement_sessions:
            raise ValueError(f"Refinement session {session_id} not found")
        
        feedback_steps = self.refinement_sessions[session_id]
        if not feedback_steps:
            return current_description, []
        
        # Apply feedback to description
        refined_description = self._apply_feedback_to_description(
            current_description, feedback_steps
        )
        
        # Generate refinement suggestions
        suggestions = self._generate_refinement_suggestions(feedback_steps)
        
        # Mark feedback as applied
        for step in feedback_steps:
            step.applied = True
        
        return refined_description, suggestions
    
    def _apply_feedback_to_description(self, description: str, feedback_steps: List[RefinementStep]) -> str:
        """Apply user feedback to improve the description"""
        refined = description
        
        for step in feedback_steps:
            if step.applied:
                continue
            
            feedback = step.user_feedback.lower()
            
            # Apply different types of feedback
            if step.feedback_type == "correction":
                refined = self._apply_corrections(refined, feedback)
            elif step.feedback_type == "enhancement":
                refined = self._apply_enhancements(refined, feedback)
            elif step.feedback_type == "style":
                refined = self._apply_style_changes(refined, feedback)
            elif step.feedback_type == "physics":
                refined = self._apply_physics_changes(refined, feedback)
        
        return refined
    
    def _apply_corrections(self, description: str, feedback: str) -> str:
        """Apply correction feedback"""
        corrections = {
            "faster": "with increased speed",
            "slower": "with reduced speed", 
            "bigger": "with larger scale",
            "smaller": "with smaller scale",
            "more realistic": "with enhanced realism and accurate physics",
            "less realistic": "with simplified physics"
        }
        
        for trigger, modification in corrections.items():
            if trigger in feedback:
                description += f" {modification}"
        
        return description
    
    def _apply_enhancements(self, description: str, feedback: str) -> str:
        """Apply enhancement feedback"""
        enhancements = {
            "add lighting": "with dynamic lighting effects",
            "add shadows": "with realistic shadow casting",
            "add particles": "with particle effects",
            "add sound": "with audio feedback",
            "more detail": "with enhanced visual detail and complexity"
        }
        
        for trigger, enhancement in enhancements.items():
            if trigger in feedback:
                description += f" {enhancement}"
        
        return description
    
    def _apply_style_changes(self, description: str, feedback: str) -> str:
        """Apply style-related feedback"""
        # Style modifications would be applied here
        return description
    
    def _apply_physics_changes(self, description: str, feedback: str) -> str:
        """Apply physics-related feedback"""
        physics_changes = {
            "more gravity": "with increased gravitational force",
            "less gravity": "with reduced gravitational force",
            "more friction": "with high friction surfaces",
            "less friction": "with low friction surfaces",
            "more bounce": "with high restitution coefficients",
            "less bounce": "with dampened collisions"
        }
        
        for trigger, change in physics_changes.items():
            if trigger in feedback:
                description += f" {change}"
        
        return description
    
    def _generate_refinement_suggestions(self, feedback_steps: List[RefinementStep]) -> List[str]:
        """Generate suggestions based on feedback patterns"""
        suggestions = []
        
        feedback_types = [step.feedback_type for step in feedback_steps]
        
        if feedback_types.count("physics") > 2:
            suggestions.append("Consider using physics-aware generation for better realism")
        
        if feedback_types.count("correction") > 3:
            suggestions.append("The initial description might benefit from more detail")
        
        if "enhancement" in feedback_types and "style" in feedback_types:
            suggestions.append("Try using multimodal input with reference images")
        
        return suggestions
    
    def save_learned_pattern(self, session_id: str, pattern_name: str) -> bool:
        """Save successful refinement pattern for reuse"""
        if session_id not in self.refinement_sessions:
            return False
        
        pattern = {
            "name": pattern_name,
            "refinement_steps": [step.__dict__ for step in self.refinement_sessions[session_id]],
            "timestamp": time.time(),
            "success_score": self._calculate_success_score(session_id)
        }
        
        self.learned_patterns[pattern_name] = pattern
        logger.info(f"Saved learned pattern: {pattern_name}")
        
        return True
    
    def _calculate_success_score(self, session_id: str) -> float:
        """Calculate success score for a refinement session"""
        steps = self.refinement_sessions.get(session_id, [])
        if not steps:
            return 0.0
        
        # Simple scoring based on feedback diversity and progression
        feedback_types = set(step.feedback_type for step in steps)
        diversity_score = len(feedback_types) / 4.0  # 4 possible types
        
        # Favor sessions with fewer correction steps (indicates good initial generation)
        correction_ratio = sum(1 for step in steps if step.feedback_type == "correction") / len(steps)
        quality_score = 1.0 - correction_ratio
        
        return (diversity_score + quality_score) / 2.0

class FeedbackClassifier:
    """Classifies user feedback into categories"""
    
    def __init__(self):
        self.classification_rules = {
            "correction": [
                "wrong", "incorrect", "fix", "change", "not right", "should be",
                "faster", "slower", "bigger", "smaller", "move", "position"
            ],
            "enhancement": [
                "add", "include", "more", "better", "enhance", "improve",
                "lighting", "shadows", "particles", "effects", "detail"
            ],
            "style": [
                "color", "appearance", "look", "style", "visual", "aesthetic",
                "theme", "mood", "atmosphere"
            ],
            "physics": [
                "physics", "gravity", "friction", "bounce", "collision", "force",
                "realistic", "momentum", "energy", "dynamics", "stability"
            ]
        }
    
    def classify_feedback(self, feedback: str) -> str:
        """Classify feedback into one of the predefined categories"""
        feedback_lower = feedback.lower()
        
        scores = {}
        for category, keywords in self.classification_rules.items():
            score = sum(1 for keyword in keywords if keyword in feedback_lower)
            scores[category] = score
        
        # Return category with highest score, default to "correction"
        return max(scores, key=scores.get) if max(scores.values()) > 0 else "correction"

class PhysicsAwareEngine:
    """Enhanced engine with physics validation and correction"""
    
    def __init__(self, base_engine):
        self.base_engine = base_engine
        self.physics_validator = PhysicsValidator()
        self.auto_correction_enabled = True
    
    def generate_simulation(self, 
                          description: str,
                          physics_validation: bool = True,
                          auto_correct_physics: bool = True,
                          realism_level: str = "medium",
                          **kwargs):
        """Generate simulation with physics awareness"""
        
        # First, analyze description for physics requirements
        physics_analysis = self._analyze_physics_requirements(description)
        
        # Validate physics feasibility
        if physics_validation:
            constraints = self.physics_validator.validate_description(description)
            
            # Handle physics violations
            if constraints:
                if auto_correct_physics:
                    description = self._auto_correct_physics(description, constraints)
                else:
                    # Return constraints for user review
                    return {
                        "success": False,
                        "error": "Physics validation failed",
                        "constraints": [constraint.__dict__ for constraint in constraints],
                        "original_description": description
                    }
        
        # Enhance description with physics details based on realism level
        enhanced_description = self._enhance_with_physics(
            description, physics_analysis, realism_level
        )
        
        # Generate with enhanced description
        result = self.base_engine.generate_simulation(enhanced_description, **kwargs)
        
        # Post-process result with physics metadata
        if hasattr(result, '__dict__'):
            result.physics_analysis = physics_analysis
            result.physics_enhancements = enhanced_description != description
        
        return result
    
    def _analyze_physics_requirements(self, description: str) -> Dict[str, Any]:
        """Analyze description to identify physics requirements"""
        analysis = {
            "physics_types": [],
            "materials": [],
            "interactions": [],
            "environmental_factors": [],
            "complexity_score": 0.0,
            "recommended_solvers": []
        }
        
        description_lower = description.lower()
        
        # Identify physics types
        physics_keywords = {
            "rigid_body": ["robot", "arm", "rigid", "solid", "metal", "wood", "stone"],
            "fluid": ["water", "liquid", "pour", "flow", "splash", "fluid"],
            "soft_body": ["cloth", "fabric", "soft", "deformable", "rubber", "elastic"],
            "granular": ["sand", "powder", "grain", "particles"],
            "gas": ["smoke", "gas", "air", "wind"]
        }
        
        for physics_type, keywords in physics_keywords.items():
            if any(keyword in description_lower for keyword in keywords):
                analysis["physics_types"].append(physics_type)
        
        # Map physics types to Genesis solvers
        solver_mapping = {
            "rigid_body": "rigid",
            "fluid": "SPH", 
            "soft_body": "FEM",
            "granular": "MPM",
            "cloth": "PBD"
        }
        
        analysis["recommended_solvers"] = [
            solver_mapping.get(ptype, "rigid") for ptype in analysis["physics_types"]
        ]
        
        # Calculate complexity score
        analysis["complexity_score"] = len(analysis["physics_types"]) / 5.0
        
        return analysis
    
    def _auto_correct_physics(self, description: str, constraints: List[PhysicsConstraint]) -> str:
        """Automatically correct physics issues in description"""
        corrected = description
        
        for constraint in constraints:
            if constraint.auto_fixable and constraint.suggested_fix:
                # Apply suggested fix
                corrected += f" {constraint.suggested_fix}"
                logger.info(f"Auto-corrected physics: {constraint.description}")
        
        return corrected
    
    def _enhance_with_physics(self, description: str, analysis: Dict, realism_level: str) -> str:
        """Enhance description with physics-specific details"""
        enhancements = []
        
        if realism_level == "high":
            # Add realistic physics parameters
            if "rigid_body" in analysis["physics_types"]:
                enhancements.append("with realistic material densities and friction coefficients")
            
            if "fluid" in analysis["physics_types"]:
                enhancements.append("with accurate fluid viscosity and surface tension")
            
            if "soft_body" in analysis["physics_types"]:
                enhancements.append("with proper elastic modulus and damping")
        
        elif realism_level == "medium":
            # Add moderate physics details
            enhancements.append("with physically plausible behavior")
        
        # Low realism level uses simplified physics (no enhancements)
        
        if enhancements:
            return f"{description} {' '.join(enhancements)}"
        
        return description

class PhysicsValidator:
    """Validates physics feasibility of descriptions"""
    
    def validate_description(self, description: str) -> List[PhysicsConstraint]:
        """Validate physics feasibility and return constraints"""
        constraints = []
        description_lower = description.lower()
        
        # Check for impossible combinations
        if "vacuum" in description_lower and any(word in description_lower for word in ["water", "air", "wind"]):
            constraints.append(PhysicsConstraint(
                constraint_type="material",
                description="Vacuum environment conflicts with fluid presence",
                severity="error",
                auto_fixable=True,
                suggested_fix="Remove vacuum condition or fluid elements"
            ))
        
        # Check for contradictory material properties
        if "frictionless" in description_lower and "grip" in description_lower:
            constraints.append(PhysicsConstraint(
                constraint_type="material",
                description="Frictionless surfaces cannot provide grip",
                severity="warning",
                auto_fixable=True,
                suggested_fix="Add friction to gripping surfaces"
            ))
        
        # Check for stability issues
        if "floating" in description_lower and "heavy" in description_lower:
            constraints.append(PhysicsConstraint(
                constraint_type="stability",
                description="Heavy objects cannot float without buoyancy",
                severity="warning",
                auto_fixable=True,
                suggested_fix="Add buoyancy force or reduce object density"
            ))
        
        return constraints

class MultiModalEngine:
    """Engine supporting multiple input modalities"""
    
    def __init__(self, base_engine):
        self.base_engine = base_engine
        self.image_analyzer = ImageAnalyzer()
        self.video_analyzer = VideoAnalyzer()
    
    def generate_from_image(self, image_path: str, prompt: str = "", **kwargs):
        """Generate simulation from image input"""
        # Analyze image
        image_analysis = self.image_analyzer.analyze_image(image_path)
        
        if "error" in image_analysis:
            return {"success": False, "error": image_analysis["error"]}
        
        # Create description from image analysis
        generated_description = self._create_description_from_image(image_analysis, prompt)
        
        # Generate simulation
        return self.base_engine.generate_simulation(generated_description, **kwargs)
    
    def generate_from_video(self, video_path: str, prompt: str = "", **kwargs):
        """Generate simulation from video reference"""
        # Analyze video
        video_analysis = self.video_analyzer.analyze_video(video_path)
        
        if "error" in video_analysis:
            return {"success": False, "error": video_analysis["error"]}
        
        # Create description from video analysis
        generated_description = self._create_description_from_video(video_analysis, prompt)
        
        # Apply video-specific parameters
        if "suggested_parameters" in video_analysis:
            kwargs.update(video_analysis["suggested_parameters"])
        
        # Generate simulation
        return self.base_engine.generate_simulation(generated_description, **kwargs)
    
    def generate_multimodal(self, 
                           text: Optional[str] = None,
                           reference_image: Optional[str] = None,
                           motion_video: Optional[str] = None,
                           **kwargs):
        """Generate simulation from multiple input modalities"""
        
        description_parts = []
        
        # Process text input
        if text:
            description_parts.append(text)
        
        # Process image input
        if reference_image:
            image_analysis = self.image_analyzer.analyze_image(reference_image)
            if "error" not in image_analysis:
                image_desc = self._create_description_from_image(image_analysis)
                description_parts.append(f"visual reference: {image_desc}")
        
        # Process video input
        if motion_video:
            video_analysis = self.video_analyzer.analyze_video(motion_video)
            if "error" not in video_analysis:
                motion_desc = self._create_description_from_video(video_analysis)
                description_parts.append(f"motion reference: {motion_desc}")
                
                # Apply video parameters
                if "suggested_parameters" in video_analysis:
                    kwargs.update(video_analysis["suggested_parameters"])
        
        # Combine all descriptions
        combined_description = ". ".join(description_parts)
        
        # Generate simulation
        return self.base_engine.generate_simulation(combined_description, **kwargs)
    
    def _create_description_from_image(self, analysis: Dict, prompt: str = "") -> str:
        """Create text description from image analysis"""
        parts = []
        
        if prompt:
            parts.append(prompt)
        
        # Add scene type
        if analysis.get("scene_type") != "unknown":
            parts.append(f"Scene type: {analysis['scene_type']}")
        
        # Add detected objects
        objects = analysis.get("objects_detected", [])
        if objects:
            obj_descriptions = [obj["type"].replace("_", " ") for obj in objects]
            parts.append(f"Contains: {', '.join(obj_descriptions)}")
        
        # Add physics suggestions
        physics = analysis.get("suggested_physics", [])
        if physics:
            parts.append(f"Physics requirements: {', '.join(physics)}")
        
        return ". ".join(parts)
    
    def _create_description_from_video(self, analysis: Dict, prompt: str = "") -> str:
        """Create text description from video analysis"""
        parts = []
        
        if prompt:
            parts.append(prompt)
        
        # Add motion characteristics
        patterns = analysis.get("motion_patterns", [])
        if patterns:
            parts.append(f"Motion: {', '.join(patterns)}")
        
        # Add speed information
        if "avg_speed" in analysis:
            speed_desc = "slow" if analysis["avg_speed"] < 5 else "fast" if analysis["avg_speed"] > 50 else "medium"
            parts.append(f"{speed_desc} paced movement")
        
        # Add physics requirements
        physics = analysis.get("physics_requirements", [])
        if physics:
            parts.append(f"Physics: {', '.join(physics)}")
        
        return ". ".join(parts)

# Factory functions for easy integration
def create_advanced_engine(base_engine, **config):
    """Create advanced AI-enabled engine with all capabilities"""
    
    # Create multimodal engine
    multimodal = MultiModalEngine(base_engine)
    
    # Add physics awareness
    physics_aware = PhysicsAwareEngine(multimodal)
    
    # Add iterative refinement
    iterative = IterativeRefinementEngine(physics_aware)
    
    return iterative

def create_multimodal_engine(base_engine):
    """Create engine with multimodal input support"""
    return MultiModalEngine(base_engine)

def create_physics_aware_engine(base_engine):
    """Create engine with physics validation and correction"""
    return PhysicsAwareEngine(base_engine)