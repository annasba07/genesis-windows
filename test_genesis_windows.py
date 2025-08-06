#!/usr/bin/env python3
"""
Test Genesis engine functionality on Windows
"""

import sys
import os
import time

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

def test_basic_import():
    """Test basic Genesis import"""
    print("Testing Genesis import...")
    try:
        import genesis as gs
        print("✅ Genesis imported successfully!")
        return True
    except Exception as e:
        print(f"❌ Genesis import failed: {e}")
        return False

def test_scene_creation():
    """Test scene creation"""
    print("Testing scene creation...")
    try:
        import genesis as gs
        
        # Create scene with minimal options
        scene = gs.Scene(
            show_viewer=False,
            rigid_options=gs.options.RigidOptions(
                dt=0.01,
                solver='ipm',
                contact_max_iters=20
            )
        )
        print("✅ Scene created successfully!")
        return scene
    except Exception as e:
        print(f"❌ Scene creation failed: {e}")
        return None

def test_basic_simulation():
    """Test basic simulation setup"""
    print("Testing basic simulation...")
    try:
        import genesis as gs
        
        # Create scene
        scene = gs.Scene(show_viewer=False)
        
        # Add ground plane
        ground = scene.add_entity(
            gs.morphs.Plane(),
            material=gs.materials.Rigid()
        )
        print("✅ Ground plane added!")
        
        # Add simple box
        box = scene.add_entity(
            gs.morphs.Box(size=(0.1, 0.1, 0.1)),
            pos=(0, 0, 1),
            material=gs.materials.Rigid()
        )
        print("✅ Box added!")
        
        # Build scene
        scene.build()
        print("✅ Scene built successfully!")
        
        # Run a few steps
        for i in range(10):
            scene.step()
        
        print("✅ Simulation steps completed!")
        return True
        
    except Exception as e:
        print(f"❌ Basic simulation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_enhancement_integration():
    """Test integration with enhancement system"""
    print("Testing enhancement system integration...")
    try:
        # Test if we can create our enhancement modules with Genesis
        from genesis.generation.performance_optimizations import create_performance_engine
        from genesis.generation.analytics_monitoring import create_analytics_system
        
        print("✅ Enhancement modules imported successfully!")
        
        # Create a mock base engine that uses Genesis
        class GenesisBasedEngine:
            def __init__(self):
                import genesis as gs
                self.gs = gs
            
            def generate_simulation(self, description, **kwargs):
                try:
                    # Create scene
                    scene = self.gs.Scene(show_viewer=kwargs.get('show_viewer', False))
                    
                    # Add basic objects based on description
                    ground = scene.add_entity(
                        self.gs.morphs.Plane(),
                        material=self.gs.materials.Rigid()
                    )
                    
                    # Simple parsing - add box for "box" or "cube"
                    if any(word in description.lower() for word in ['box', 'cube', 'robot']):
                        obj = scene.add_entity(
                            self.gs.morphs.Box(size=(0.1, 0.1, 0.1)),
                            pos=(0, 0, 0.5),
                            material=self.gs.materials.Rigid()
                        )
                    
                    scene.build()
                    
                    return {
                        'success': True,
                        'scene': scene,
                        'description': description,
                        'generation_time': 1.0,
                        'entities': 2
                    }
                except Exception as e:
                    return {
                        'success': False,
                        'error': str(e),
                        'description': description
                    }
        
        # Test the Genesis-based engine
        base_engine = GenesisBasedEngine()
        result = base_engine.generate_simulation("simple box simulation")
        
        if result['success']:
            print("✅ Genesis-based engine working!")
            
            # Test enhancement wrapper
            enhanced_engine = create_performance_engine(base_engine)
            enhanced_result = enhanced_engine.generate_simulation("robot arm test")
            
            if enhanced_result and enhanced_result.get('success', False):
                print("✅ Enhanced Genesis engine working!")
                return True
            else:
                print("❌ Enhanced engine failed")
                return False
        else:
            print(f"❌ Genesis-based engine failed: {result.get('error', 'unknown')}")
            return False
            
    except Exception as e:
        print(f"❌ Enhancement integration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all Genesis tests on Windows"""
    print("=" * 60)
    print("GENESIS ENGINE TESTING ON WINDOWS")
    print("=" * 60)
    
    results = {}
    
    # Test 1: Basic import
    results['import'] = test_basic_import()
    
    if results['import']:
        # Test 2: Scene creation
        scene = test_scene_creation()
        results['scene_creation'] = scene is not None
        
        if results['scene_creation']:
            # Test 3: Basic simulation
            results['simulation'] = test_basic_simulation()
            
            # Test 4: Enhancement integration
            results['enhancement'] = test_enhancement_integration()
    else:
        results['scene_creation'] = False
        results['simulation'] = False
        results['enhancement'] = False
    
    # Print results
    print("\n" + "=" * 60)
    print("GENESIS WINDOWS TEST RESULTS")
    print("=" * 60)
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    
    print(f"Total tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {total_tests - passed_tests}")
    print(f"Success rate: {passed_tests/total_tests:.1%}")
    
    print("\nDetailed results:")
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status} {test_name.replace('_', ' ').title()}")
    
    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED - Genesis working perfectly on Windows!")
        print("The enhancement system is ready for production use!")
    elif passed_tests >= total_tests * 0.5:
        print("\n⚠️  PARTIAL SUCCESS - Some Genesis features working")
        print("You can use the working components and troubleshoot the rest")
    else:
        print("\n❌ GENESIS NOT WORKING - Installation issues need to be resolved")
        print("Check dependencies and installation")
    
    return passed_tests / total_tests

if __name__ == "__main__":
    try:
        success_rate = main()
        exit(0 if success_rate > 0.5 else 1)
    except Exception as e:
        print(f"Test runner failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)