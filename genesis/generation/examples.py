"""
Example use cases and demos for the Genesis Generative Engine.
"""

from typing import Dict, List, Any
import genesis as gs
from .engine import GenerativeEngine

# Collection of example descriptions for different simulation scenarios
EXAMPLE_DESCRIPTIONS = {
    "basic_robotics": {
        "title": "Robot Arm Grasping",
        "description": "A Franka robotic arm picking up a red cube from a table and placing it in a container",
        "complexity": "beginner",
        "physics_types": ["rigid"],
        "expected_entities": ["robot", "cube", "table", "container"]
    },
    
    "liquid_dynamics": {
        "title": "Water Pouring",
        "description": "Water being poured from a pitcher into a glass container with realistic splash effects",
        "complexity": "intermediate", 
        "physics_types": ["sph", "rigid"],
        "expected_entities": ["liquid", "container", "pitcher"]
    },
    
    "soft_body": {
        "title": "Soft Object Manipulation",
        "description": "A robotic gripper gently squeezing a soft rubber ball without damaging it",
        "complexity": "intermediate",
        "physics_types": ["rigid", "fem"],
        "expected_entities": ["robot", "soft_body"]
    },
    
    "cloth_simulation": {
        "title": "Cloth Draping",
        "description": "A piece of cloth falling and draping over a sphere, showing realistic fabric behavior",
        "complexity": "intermediate",
        "physics_types": ["pbd", "rigid"],
        "expected_entities": ["cloth", "sphere"]
    },
    
    "granular_materials": {
        "title": "Sand Interaction",
        "description": "A robotic arm pushing through a pile of sand, creating realistic granular flow patterns",
        "complexity": "advanced",
        "physics_types": ["mpm", "rigid"],
        "expected_entities": ["robot", "granular"]
    },
    
    "multi_physics": {
        "title": "Complex Multi-Physics Scene",
        "description": "A robotic arm pouring water into a container with sand, while a cloth covers part of the setup",
        "complexity": "advanced",
        "physics_types": ["rigid", "sph", "mpm", "pbd"],
        "expected_entities": ["robot", "liquid", "granular", "cloth", "container"]
    },
    
    "locomotion": {
        "title": "Quadruped Robot Walking",
        "description": "A Go2 quadruped robot walking across uneven terrain with rocks and slopes",
        "complexity": "intermediate",
        "physics_types": ["rigid"],
        "expected_entities": ["robot", "terrain"]
    },
    
    "collision_dynamics": {
        "title": "Ball Collision Chain",
        "description": "A line of bouncy balls where one ball impacts the first, creating a chain reaction",
        "complexity": "beginner",
        "physics_types": ["rigid"],
        "expected_entities": ["spheres"]
    },
    
    "industrial_task": {
        "title": "Assembly Line Simulation",
        "description": "Two robotic arms working together to assemble objects by picking parts from conveyor belts",
        "complexity": "advanced",
        "physics_types": ["rigid"],
        "expected_entities": ["robots", "objects", "conveyor"]
    },
    
    "fluid_container": {
        "title": "Container Filling Test",
        "description": "Testing different shaped containers by filling them with colored water to study flow patterns",
        "complexity": "intermediate",
        "physics_types": ["sph", "rigid"],
        "expected_entities": ["liquid", "containers"]
    }
}

def get_example_descriptions() -> Dict[str, Dict[str, Any]]:
    """Get all available example descriptions"""
    return EXAMPLE_DESCRIPTIONS.copy()

def list_examples_by_complexity(complexity: str) -> List[str]:
    """List examples filtered by complexity level"""
    return [key for key, example in EXAMPLE_DESCRIPTIONS.items() 
            if example["complexity"] == complexity]

def list_examples_by_physics(physics_type: str) -> List[str]:
    """List examples that use a specific physics solver"""
    return [key for key, example in EXAMPLE_DESCRIPTIONS.items() 
            if physics_type in example["physics_types"]]

def run_example(example_key: str, **kwargs) -> Any:
    """
    Run a specific example by key.
    
    Args:
        example_key: Key from EXAMPLE_DESCRIPTIONS
        **kwargs: Additional arguments passed to GenerativeEngine
        
    Returns:
        Result from GenerativeEngine.generate_simulation()
    """
    
    if example_key not in EXAMPLE_DESCRIPTIONS:
        available = list(EXAMPLE_DESCRIPTIONS.keys())
        raise ValueError(f"Example '{example_key}' not found. Available: {available}")
    
    example = EXAMPLE_DESCRIPTIONS[example_key]
    description = example["description"]
    
    gs.logger.info(f"Running example: {example['title']}")
    gs.logger.info(f"Description: {description}")
    gs.logger.info(f"Complexity: {example['complexity']}")
    gs.logger.info(f"Physics types: {example['physics_types']}")
    
    # Create engine and generate simulation
    engine = GenerativeEngine()
    return engine.generate_simulation(description, **kwargs)

def run_all_examples(complexity_filter: str = None, 
                    physics_filter: str = None,
                    **kwargs) -> Dict[str, Any]:
    """
    Run multiple examples with optional filtering.
    
    Args:
        complexity_filter: Only run examples of this complexity ('beginner', 'intermediate', 'advanced')
        physics_filter: Only run examples using this physics type
        **kwargs: Arguments passed to each generation
        
    Returns:
        Dictionary mapping example keys to results
    """
    
    results = {}
    examples_to_run = []
    
    # Filter examples
    for key, example in EXAMPLE_DESCRIPTIONS.items():
        if complexity_filter and example["complexity"] != complexity_filter:
            continue
        if physics_filter and physics_filter not in example["physics_types"]:
            continue
        examples_to_run.append(key)
    
    gs.logger.info(f"Running {len(examples_to_run)} examples...")
    
    # Run each example
    for i, example_key in enumerate(examples_to_run):
        gs.logger.info(f"[{i+1}/{len(examples_to_run)}] Running {example_key}...")
        
        try:
            result = run_example(example_key, **kwargs)
            results[example_key] = {
                "success": True,
                "result": result
            }
            gs.logger.info(f"✓ {example_key} completed successfully")
            
        except Exception as e:
            results[example_key] = {
                "success": False,
                "error": str(e)
            }
            gs.logger.error(f"✗ {example_key} failed: {e}")
    
    # Summary
    successful = sum(1 for r in results.values() if r["success"])
    gs.logger.info(f"Completed {successful}/{len(examples_to_run)} examples successfully")
    
    return results

def demo_interactive_generation():
    """Interactive demo that prompts user for descriptions"""
    
    print("\n🚀 Genesis Generative Engine - Interactive Demo")
    print("=" * 50)
    print("Describe what you want to simulate, and I'll generate it for you!")
    print("Type 'quit' to exit, 'examples' to see predefined examples")
    print()
    
    engine = GenerativeEngine()
    
    if not engine.llm_interface.is_available():
        print("❌ No LLM provider available. Please configure OpenAI, Anthropic, or local LLM.")
        return
    
    provider_info = engine.llm_interface.get_provider_info()
    print(f"🤖 Using {provider_info['provider']} ({provider_info['model']})")
    print()
    
    while True:
        try:
            description = input("🎯 Describe your simulation: ").strip()
            
            if description.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if description.lower() in ['examples', 'ex']:
                print("\n📚 Available Examples:")
                for key, example in EXAMPLE_DESCRIPTIONS.items():
                    print(f"  • {example['title']}: {example['description'][:60]}...")
                print()
                continue
            
            if not description:
                continue
            
            print(f"\n🔮 Generating simulation for: '{description}'")
            print("⏳ This may take a moment...")
            
            # Generate simulation
            result = engine.generate_simulation(
                description,
                show_viewer=True,
                simulation_steps=500,
                auto_run=False  # Let user decide when to run
            )
            
            if isinstance(result, dict) and not result.get("success", True):
                print(f"❌ Generation failed: {result.get('error', 'Unknown error')}")
            else:
                print("✅ Simulation generated successfully!")
                
                # Ask if user wants to run it
                run_choice = input("🚀 Run the simulation? (y/n): ").strip().lower()
                if run_choice in ['y', 'yes']:
                    try:
                        result.build()
                        result.visualizer.viewer.open()
                        
                        print("▶️  Running simulation... (close viewer window to continue)")
                        for i in range(1000):
                            result.step()
                            if i % 10 == 0:
                                result.visualizer.viewer.update()
                        
                        print("✅ Simulation completed!")
                    except Exception as e:
                        print(f"❌ Error running simulation: {e}")
            
            print()
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            print()

def benchmark_generation_speed():
    """Benchmark the generation speed across different example types"""
    
    print("\n⚡ Genesis Generative Engine - Speed Benchmark")
    print("=" * 50)
    
    engine = GenerativeEngine()
    if not engine.llm_interface.is_available():
        print("❌ No LLM provider available for benchmarking")
        return
    
    import time
    
    # Select a variety of examples for benchmarking
    benchmark_examples = ["basic_robotics", "liquid_dynamics", "soft_body", "collision_dynamics"]
    
    results = []
    
    for example_key in benchmark_examples:
        example = EXAMPLE_DESCRIPTIONS[example_key]
        print(f"\n🧪 Benchmarking: {example['title']}")
        
        start_time = time.time()
        
        try:
            result = engine.generate_simulation(
                example["description"],
                show_viewer=False,
                auto_run=False
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            success = not isinstance(result, dict) or result.get("success", True)
            
            results.append({
                "example": example_key,
                "title": example["title"],
                "success": success,
                "duration": duration,
                "complexity": example["complexity"]
            })
            
            print(f"  ✅ Generated in {duration:.2f}s")
            
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            
            results.append({
                "example": example_key,
                "title": example["title"],
                "success": False,
                "duration": duration,
                "error": str(e),
                "complexity": example["complexity"]
            })
            
            print(f"  ❌ Failed after {duration:.2f}s: {e}")
    
    # Summary
    print(f"\n📊 Benchmark Results:")
    print("-" * 40)
    
    successful = [r for r in results if r["success"]]
    failed = [r for r in results if not r["success"]]
    
    if successful:
        avg_time = sum(r["duration"] for r in successful) / len(successful)
        print(f"✅ Successful generations: {len(successful)}/{len(results)}")
        print(f"⏱️  Average generation time: {avg_time:.2f}s")
        print(f"🚀 Fastest: {min(successful, key=lambda x: x['duration'])['title']} ({min(r['duration'] for r in successful):.2f}s)")
        print(f"🐌 Slowest: {max(successful, key=lambda x: x['duration'])['title']} ({max(r['duration'] for r in successful):.2f}s)")
    
    if failed:
        print(f"❌ Failed generations: {len(failed)}")
        for failure in failed:
            print(f"  • {failure['title']}: {failure.get('error', 'Unknown error')[:50]}...")

if __name__ == "__main__":
    # Run interactive demo if script is executed directly
    demo_interactive_generation()