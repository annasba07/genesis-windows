"""
Genesis Generative Engine Demo

This example demonstrates how to use the Genesis Generative Engine to create
simulations from natural language descriptions.

Usage:
    python examples/generative_engine_demo.py
"""

import genesis as gs
from genesis.generation import GenerativeEngine, generate, get_example_descriptions, run_example

def main():
    """Main demo function"""
    
    print("🚀 Genesis Generative Engine Demo")
    print("=" * 50)
    print()
    
    # Initialize Genesis
    gs.init(backend=gs.gpu, precision="32")
    
    # Method 1: Quick generation using convenience function
    print("📝 Method 1: Quick Generation")
    print("-" * 30)
    
    simple_description = "A bouncy red ball falling onto a table"
    print(f"Generating: '{simple_description}'")
    
    try:
        scene = generate(simple_description, show_viewer=False, auto_run=False)
        
        if isinstance(scene, dict) and not scene.get("success", True):
            print(f"❌ Generation failed: {scene.get('error')}")
        else:
            print("✅ Simple scene generated successfully!")
            print(f"   Entities created: {len(scene._entities) if hasattr(scene, '_entities') else 'Unknown'}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()
    
    # Method 2: Using the full GenerativeEngine class
    print("🔧 Method 2: Full Engine Usage")
    print("-" * 30)
    
    engine = GenerativeEngine()
    
    # Check engine status
    status = engine.get_engine_status()
    print(f"LLM Available: {status['llm_available']}")
    if status['llm_available']:
        print(f"LLM Provider: {status['llm_provider']['provider']} ({status['llm_provider']['model']})")
    print(f"Entity Templates: {status['entity_templates']['total_templates']}")
    print()
    
    # Generate a more complex simulation
    complex_description = """
    A Franka robotic arm is positioned next to a table. On the table there is a small
    blue cube and a container. The robot should pick up the cube and place it in the container.
    The cube should be made of a slightly bouncy material, and the table should have
    realistic friction.
    """
    
    print("Generating complex robotics scene...")
    print(f"Description: {complex_description[:100]}...")
    
    try:
        scene, code = engine.generate_simulation(
            complex_description,
            show_viewer=False,
            auto_run=False,
            return_code=True
        )
        
        if isinstance(scene, dict) and not scene.get("success", True):
            print(f"❌ Generation failed: {scene.get('error')}")
        else:
            print("✅ Complex scene generated successfully!")
            print(f"   Generated code length: {len(code.split('\\n'))} lines")
            
            # Optionally print the generated code
            print("\\n📄 Generated Code Preview:")
            print("-" * 30)
            code_lines = code.split('\\n')
            for i, line in enumerate(code_lines[:10], 1):  # Show first 10 lines
                print(f"{i:2d}: {line}")
            if len(code_lines) > 10:
                print(f"    ... and {len(code_lines) - 10} more lines")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print()
    
    # Method 3: Running predefined examples
    print("📚 Method 3: Predefined Examples")
    print("-" * 30)
    
    examples = get_example_descriptions()
    print(f"Available examples: {len(examples)}")
    
    # List some examples
    for i, (key, example) in enumerate(list(examples.items())[:3]):
        print(f"  {i+1}. {example['title']} ({example['complexity']})")
        print(f"     {example['description'][:70]}...")
    
    print("\\n🧪 Running a sample example...")
    
    try:
        result = run_example(
            "collision_dynamics",  # Simple collision example
            show_viewer=False,
            auto_run=False,
            simulation_steps=100
        )
        
        if isinstance(result, dict) and not result.get("success", True):
            print(f"❌ Example failed: {result.get('error')}")
        else:
            print("✅ Example simulation generated successfully!")
    
    except Exception as e:
        print(f"❌ Error running example: {e}")
    
    print()
    
    # Method 4: Code-only generation
    print("💻 Method 4: Code-Only Generation")
    print("-" * 30)
    
    try:
        code_only = engine.generate_code_only("Two spheres colliding in mid-air with different materials")
        print("✅ Code generated successfully!")
        print(f"   Code length: {len(code_only.split('\\n'))} lines")
        
        # Show a snippet
        print("\\n📝 Code snippet:")
        lines = code_only.split('\\n')[:5]
        for line in lines:
            print(f"   {line}")
        print("   ...")
        
    except Exception as e:
        print(f"❌ Error generating code: {e}")
    
    print()
    
    # Show generation history and statistics
    print("📊 Statistics")
    print("-" * 30)
    
    history = engine.get_generation_history()
    if history:
        successful = sum(1 for h in history if h.get("success", False))
        print(f"Total generations: {len(history)}")
        print(f"Success rate: {(successful/len(history)*100):.1f}%")
        
        if successful > 0:
            successful_generations = [h for h in history if h.get("success", False)]
            avg_time = sum(h.get("generation_time", 0) for h in successful_generations) / len(successful_generations)
            print(f"Average generation time: {avg_time:.2f}s")
    else:
        print("No generations recorded yet")
    
    print()
    print("🎉 Demo completed!")
    print()
    print("Next steps:")
    print("  • Try the interactive demo: python -m genesis.generation.examples")
    print("  • Explore different LLM providers")
    print("  • Create custom entity templates")
    print("  • Build your own simulation descriptions")

def advanced_demo():
    """Advanced demo showing more sophisticated features"""
    
    print("🔬 Advanced Generative Engine Features")
    print("=" * 50)
    
    # Initialize with specific LLM configuration
    from genesis.generation import LLMConfig, LLMProvider
    
    # Example: Using a specific OpenAI model (if available)
    try:
        custom_config = LLMConfig(
            provider=LLMProvider.OPENAI,
            model="gpt-4-turbo-preview",
            temperature=0.3,  # Lower temperature for more consistent results
            max_tokens=3000
        )
        
        engine = GenerativeEngine(llm_config=custom_config)
        print(f"✅ Custom LLM configuration loaded")
        
    except Exception as e:
        print(f"⚠️  Custom LLM config failed, using auto-detection: {e}")
        engine = GenerativeEngine()
    
    # Multi-physics simulation
    complex_scene = """
    Create a complex multi-physics simulation with the following elements:
    
    1. A container filled with water (using SPH physics)
    2. A piece of cloth draped over part of the container (using PBD physics)  
    3. A robotic arm that pours sand into the water (using MPM for sand, rigid for robot)
    4. The setup should be on a table with realistic lighting
    
    Make sure all the different physics solvers work together properly.
    """
    
    print("🌊 Generating multi-physics simulation...")
    print("This demonstrates SPH + PBD + MPM + Rigid physics integration")
    
    try:
        result = engine.generate_simulation(
            complex_scene,
            show_viewer=False,
            auto_run=False
        )
        
        if isinstance(result, dict) and not result.get("success", True):
            print(f"❌ Multi-physics generation failed: {result.get('error')}")
        else:
            print("✅ Multi-physics simulation generated!")
            
            # Analyze what physics solvers were likely used
            history = engine.get_generation_history()
            if history:
                last_gen = history[-1]
                print(f"   Physics types detected: {last_gen.get('entity_types', [])}")
                print(f"   Interactions: {last_gen.get('interactions', [])}")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Custom entity template usage
    print("\\n🏗️  Custom Entity Templates")
    print("-" * 30)
    
    entity_lib = engine.entity_library
    
    # Show available templates
    templates = entity_lib.list_templates()
    print(f"Available templates: {len(templates)}")
    
    robots = entity_lib.get_templates_by_type(gs.generation.EntityType.ROBOT)
    liquids = entity_lib.get_templates_by_type(gs.generation.EntityType.LIQUID)
    
    print(f"Robot templates: {len(robots)}")
    print(f"Liquid templates: {len(liquids)}")
    
    # Generate code for specific entity
    try:
        robot_code = entity_lib.generate_entity_code("franka_arm", position=(0, 0, 1))
        print("\\n🤖 Generated robot code:")
        print(robot_code[:200] + "..." if len(robot_code) > 200 else robot_code)
    except Exception as e:
        print(f"❌ Template code generation failed: {e}")

if __name__ == "__main__":
    # Run basic demo
    main()
    
    print("\\n" + "="*60)
    
    # Optionally run advanced demo
    try:
        advanced_demo()
    except Exception as e:
        print(f"Advanced demo failed: {e}")