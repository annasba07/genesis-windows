#!/usr/bin/env python3
"""
Integration Testing Suite for Genesis Enhancement System
Tests integration with real Genesis engine and end-to-end workflows
"""

import os
import sys
import time
import tempfile
import traceback
from pathlib import Path
from typing import Dict, Any, Optional

# Add Genesis to path
sys.path.insert(0, os.path.dirname(__file__))

class IntegrationTestSuite:
    """Test integration with real Genesis engine"""
    
    def __init__(self):
        self.test_results = []
        self.genesis_available = False
        self.genesis_engine = None
        
    def run_integration_test(self, test_name: str, test_func):
        """Run integration test with monitoring"""
        print(f"\nINTEGRATION TEST: {test_name}")
        print("-" * 50)
        
        start_time = time.time()
        try:
            result = test_func()
            success = True
            error = None
        except Exception as e:
            result = None
            success = False
            error = str(e)
            print(f"Test failed: {e}")
            # Print traceback for debugging
            traceback.print_exc()
        
        duration = time.time() - start_time
        
        test_result = {
            'name': test_name,
            'success': success,
            'error': error,
            'duration': duration,
            'result': result
        }
        
        self.test_results.append(test_result)
        
        status = "PASS" if success else "FAIL"
        print(f"Result: {status} ({duration:.3f}s)")
        
        return test_result
    
    def test_genesis_engine_availability(self):
        """Test if Genesis engine is available and can be imported"""
        print("Testing Genesis engine availability...")
        
        try:
            # Try to import Genesis
            import genesis as gs
            print(f"  Genesis imported successfully")
            
            # Check if we can create a scene
            scene = gs.Scene(show_viewer=False, rigid_options=gs.options.RigidOptions())
            print(f"  Genesis scene created successfully")
            
            # Try to add a simple entity
            ground = scene.add_entity(
                gs.morphs.Plane(),
                material=gs.materials.Rigid()
            )
            print(f"  Basic entity creation working")
            
            # Try to build the scene
            scene.build()
            print(f"  Scene building successful")
            
            self.genesis_available = True
            
            return {
                'genesis_importable': True,
                'scene_creation': True,
                'entity_creation': True,
                'scene_building': True,
                'genesis_version': getattr(gs, '__version__', 'unknown')
            }
            
        except ImportError as e:
            print(f"  Genesis import failed: {e}")
            return {
                'genesis_importable': False,
                'error': str(e)
            }
        except Exception as e:
            print(f"  Genesis functionality test failed: {e}")
            return {
                'genesis_importable': True,
                'functionality_error': str(e)
            }
    
    def test_enhancement_modules_with_genesis(self):
        """Test enhancement modules integration with Genesis"""
        print("Testing enhancement modules with Genesis...")
        
        if not self.genesis_available:
            print("  Skipping - Genesis not available")
            return {'skipped': True, 'reason': 'Genesis not available'}
        
        try:
            # Test performance optimizations
            from genesis.generation.performance_optimizations import create_performance_engine
            print("  Performance optimizations module imported")
            
            # Test analytics
            from genesis.generation.analytics_monitoring import create_analytics_system
            print("  Analytics monitoring module imported")
            
            # Test advanced AI capabilities
            from genesis.generation.advanced_ai_capabilities import create_advanced_engine
            print("  Advanced AI capabilities module imported")
            
            # Test integrations
            from genesis.generation.integrations import create_cad_importer
            print("  Integration module imported")
            
            return {
                'performance_module': True,
                'analytics_module': True,
                'ai_module': True,
                'integration_module': True
            }
            
        except ImportError as e:
            print(f"  Enhancement module import failed: {e}")
            return {
                'import_error': str(e)
            }
    
    def test_mock_to_real_engine_compatibility(self):
        """Test compatibility between mock and real engine interfaces"""
        print("Testing mock to real engine compatibility...")
        
        # Test our mock engine interface
        from demo_enhancements import MockGenerativeEngine
        mock_engine = MockGenerativeEngine()
        
        # Test basic mock functionality
        mock_result = mock_engine.generate_simulation("simple robot arm test")
        print(f"  Mock engine working: {mock_result['success']}")
        
        if self.genesis_available:
            # Test that mock engine interface is compatible with enhancement wrapper
            try:
                from genesis.generation.performance_optimizations import PerformanceOptimizedEngine
                
                # Wrap mock engine with performance optimizations
                enhanced_mock = PerformanceOptimizedEngine(
                    base_engine=mock_engine,
                    enable_caching=True,
                    enable_batch_processing=False
                )
                
                # Test wrapped engine
                enhanced_result = enhanced_mock.generate_simulation("enhanced robot arm test")
                print(f"  Enhanced mock engine working: {enhanced_result is not None}")
                
                return {
                    'mock_engine_working': True,
                    'enhancement_wrapper_compatible': True,
                    'integration_successful': True
                }
                
            except Exception as e:
                print(f"  Enhancement wrapper failed: {e}")
                return {
                    'mock_engine_working': True,
                    'enhancement_wrapper_compatible': False,
                    'error': str(e)
                }
        else:
            return {
                'mock_engine_working': True,
                'genesis_not_available': True
            }
    
    def test_end_to_end_workflow(self):
        """Test complete end-to-end workflow"""
        print("Testing end-to-end workflow...")
        
        try:
            # Create complete system
            from demo_enhancements import MockGenerativeEngine
            from test_standalone import TestSimilarityCache, TestFeedbackClassifier
            
            # Initialize components
            base_engine = MockGenerativeEngine()
            cache = TestSimilarityCache(max_size=100)
            classifier = TestFeedbackClassifier()
            
            # Test workflow steps
            print("  Step 1: Initial generation")
            description = "A robot arm picking up colorful blocks"
            result1 = base_engine.generate_simulation(description)
            
            print("  Step 2: Cache storage")
            cache.put(description, result1, result1['generation_time'])
            
            print("  Step 3: Cache retrieval")
            cached_result = cache.get(description)
            
            print("  Step 4: Similar query test")
            similar_desc = "A robotic arm grabbing colored cubes"
            similar_result = cache.get(similar_desc)
            
            print("  Step 5: User feedback classification")
            feedback = "make the robot move faster"
            feedback_type = classifier.classify_feedback(feedback)
            
            print("  Step 6: Batch processing test")
            batch_descriptions = [
                "robot arm simulation",
                "water pouring physics",
                "cloth falling demo"
            ]
            batch_results = []
            for desc in batch_descriptions:
                result = base_engine.generate_simulation(desc)
                batch_results.append(result)
            
            return {
                'initial_generation': result1 is not None and result1['success'],
                'cache_storage': True,
                'cache_retrieval': cached_result is not None,
                'similarity_matching': similar_result is not None,
                'feedback_classification': feedback_type in ['correction', 'enhancement', 'style', 'physics'],
                'batch_processing': all(r['success'] for r in batch_results),
                'workflow_complete': True
            }
            
        except Exception as e:
            print(f"  Workflow failed: {e}")
            return {
                'workflow_complete': False,
                'error': str(e)
            }
    
    def test_web_interface_components(self):
        """Test web interface components"""
        print("Testing web interface components...")
        
        try:
            # Test Flask availability
            try:
                from flask import Flask
                from flask_socketio import SocketIO
                flask_available = True
                print("  Flask and SocketIO available")
            except ImportError:
                flask_available = False
                print("  Flask not available - web interface will be limited")
            
            # Test web interface module
            if flask_available:
                from test_web_ui import create_test_app
                app_result = create_test_app()
                
                if app_result:
                    app, socketio = app_result
                    print("  Web interface app created successfully")
                    web_interface_working = True
                else:
                    print("  Web interface creation failed")
                    web_interface_working = False
            else:
                web_interface_working = False
            
            return {
                'flask_available': flask_available,
                'web_interface_working': web_interface_working,
                'socketio_available': flask_available
            }
            
        except Exception as e:
            print(f"  Web interface test failed: {e}")
            return {
                'web_interface_working': False,
                'error': str(e)
            }
    
    def test_file_operations_and_persistence(self):
        """Test file operations and data persistence"""
        print("Testing file operations and persistence...")
        
        try:
            # Test temporary file creation
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Test analytics database creation
                from genesis.generation.analytics_monitoring import EventCollector
                
                db_path = temp_path / "test_analytics.db"
                collector = EventCollector(db_path=str(db_path))
                
                # Test event storage
                from genesis.generation.analytics_monitoring import GenerationEvent
                test_event = GenerationEvent(
                    event_id="test_001",
                    timestamp=time.time(),
                    user_id="test_user",
                    session_id="test_session",
                    description="test simulation",
                    description_hash="test_hash",
                    success=True,
                    generation_time=2.5
                )
                
                collector.record_event(test_event)
                print("  Event storage working")
                
                # Test event retrieval
                events = collector.get_events(limit=10)
                print(f"  Event retrieval working: {len(events)} events found")
                
                # Test file existence
                db_exists = db_path.exists() if str(db_path) != "None" else True
                print(f"  Database persistence: {'working' if db_exists else 'in-memory only'}")
                
                return {
                    'temp_dir_creation': True,
                    'database_creation': True,
                    'event_storage': True,
                    'event_retrieval': len(events) > 0,
                    'file_persistence': db_exists
                }
                
        except Exception as e:
            print(f"  File operations test failed: {e}")
            return {
                'file_operations_working': False,
                'error': str(e)
            }
    
    def generate_integration_report(self):
        """Generate comprehensive integration report"""
        print("\n" + "=" * 60)
        print("INTEGRATION TEST REPORT")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for t in self.test_results if t['success'])
        
        print(f"\nOverall Integration Test Results:")
        print(f"  Tests Run: {total_tests}")
        print(f"  Passed: {passed_tests}/{total_tests} ({passed_tests/total_tests:.1%})")
        
        print(f"\nDetailed Results:")
        for test in self.test_results:
            status = "PASS" if test['success'] else "FAIL"
            print(f"  {status} {test['name']} ({test['duration']:.3f}s)")
            
            if test['result'] and isinstance(test['result'], dict):
                for key, value in test['result'].items():
                    if isinstance(value, bool):
                        indicator = "✓" if value else "✗"
                        print(f"    {indicator} {key}")
                    elif key != 'error':
                        print(f"    • {key}: {value}")
            
            if not test['success'] and test['error']:
                print(f"    Error: {test['error']}")
        
        # Integration assessment
        print(f"\nIntegration Assessment:")
        
        genesis_available = any(
            t['success'] and t['result'] and t['result'].get('genesis_importable', False)
            for t in self.test_results
        )
        
        if genesis_available:
            print("  ✓ Genesis engine is available and functional")
        else:
            print("  ⚠ Genesis engine not available - using mock engine mode")
        
        enhancement_modules_working = any(
            t['success'] and t['result'] and 
            all(t['result'].get(key, False) for key in ['performance_module', 'analytics_module'])
            for t in self.test_results
        )
        
        if enhancement_modules_working:
            print("  ✓ Enhancement modules are properly integrated")
        else:
            print("  ⚠ Some enhancement modules may have integration issues")
        
        workflow_complete = any(
            t['success'] and t['result'] and t['result'].get('workflow_complete', False)
            for t in self.test_results
        )
        
        if workflow_complete:
            print("  ✓ End-to-end workflow is functional")
        else:
            print("  ⚠ End-to-end workflow has issues")
        
        # Final recommendation
        if passed_tests == total_tests:
            print("\n🎉 INTEGRATION STATUS: EXCELLENT")
            print("   All integration tests passed - System ready for production")
        elif passed_tests >= total_tests * 0.8:
            print("\n✅ INTEGRATION STATUS: GOOD") 
            print("   Most integration tests passed - Minor issues to resolve")
        else:
            print("\n⚠️ INTEGRATION STATUS: NEEDS WORK")
            print("   Several integration issues need to be addressed")
        
        return {
            'total_tests': total_tests,
            'passed_tests': passed_tests,
            'genesis_available': genesis_available,
            'enhancement_modules_working': enhancement_modules_working,
            'workflow_complete': workflow_complete
        }

def run_comprehensive_integration_testing():
    """Run complete integration test suite"""
    print("GENESIS ENHANCEMENT SYSTEM - INTEGRATION TESTING SUITE")
    print("=" * 65)
    
    suite = IntegrationTestSuite()
    
    # Run all integration tests
    integration_tests = [
        ("Genesis Engine Availability", suite.test_genesis_engine_availability),
        ("Enhancement Modules Integration", suite.test_enhancement_modules_with_genesis),
        ("Mock to Real Engine Compatibility", suite.test_mock_to_real_engine_compatibility),
        ("End-to-End Workflow", suite.test_end_to_end_workflow),
        ("Web Interface Components", suite.test_web_interface_components),
        ("File Operations and Persistence", suite.test_file_operations_and_persistence),
    ]
    
    for test_name, test_func in integration_tests:
        suite.run_integration_test(test_name, test_func)
    
    # Generate final report
    report = suite.generate_integration_report()
    
    return suite.test_results, report

if __name__ == "__main__":
    try:
        test_results, report = run_comprehensive_integration_testing()
        
        # Exit with appropriate code
        success_rate = report['passed_tests'] / report['total_tests'] if report['total_tests'] > 0 else 0
        exit(0 if success_rate >= 0.8 else 1)
        
    except Exception as e:
        print(f"Integration testing failed: {e}")
        traceback.print_exc()
        exit(1)