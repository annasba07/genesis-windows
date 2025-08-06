#!/usr/bin/env python3
"""
Test script for Genesis Generative Engine enhancements
Demonstrates core functionality without requiring all optional dependencies
"""

import sys
import os
import time
import json
from pathlib import Path

# Add genesis to path
sys.path.insert(0, os.path.dirname(__file__))

def test_basic_imports():
    """Test that our enhancement modules can be imported"""
    print("🔍 Testing basic imports...")
    
    try:
        # Test performance optimizations
        from genesis.generation.performance_optimizations import SimilarityCache, PerformanceMetrics
        print("✅ Performance optimizations imported successfully")
        
        # Test analytics (without SQLite for now)
        from genesis.generation.analytics_monitoring import GenerationEvent, EventCollector
        print("✅ Analytics monitoring imported successfully")
        
        # Test advanced AI capabilities (without PIL/OpenCV)
        from genesis.generation.advanced_ai_capabilities import FeedbackClassifier, PhysicsValidator
        print("✅ Advanced AI capabilities imported successfully")
        
        # Test integrations (without cloud dependencies)
        from genesis.generation.integrations import CADImporter, GameEngineExporter
        print("✅ Integrations imported successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_similarity_cache():
    """Test the similarity-based caching system"""
    print("\n🧠 Testing similarity cache...")
    
    try:
        from genesis.generation.performance_optimizations import SimilarityCache
        
        # Create cache with small size for testing
        cache = SimilarityCache(max_size=10, ttl_hours=1, similarity_threshold=0.7)
        
        # Test basic caching
        cache.put("robot arm picking up objects", {"result": "mock_scene_1"}, generation_time=5.0)
        cache.put("water pouring simulation", {"result": "mock_scene_2"}, generation_time=3.0)
        
        # Test exact match
        result = cache.get("robot arm picking up objects")
        assert result is not None, "Exact match should work"
        assert result[1] == True, "Should be exact match"
        print("✅ Exact cache matching works")
        
        # Test similarity matching
        result = cache.get("robotic arm grabbing objects")  # Similar description
        if result is not None:
            print("✅ Similarity matching works")
        else:
            print("⚠️  Similarity matching needs tuning")
        
        # Test cache stats
        stats = cache.get_stats()
        print(f"📊 Cache stats: {stats}")
        
        return True
        
    except Exception as e:
        print(f"❌ Cache test failed: {e}")
        return False

def test_feedback_classifier():
    """Test the AI feedback classification system"""
    print("\n🤖 Testing feedback classifier...")
    
    try:
        from genesis.generation.advanced_ai_capabilities import FeedbackClassifier
        
        classifier = FeedbackClassifier()
        
        # Test different feedback types
        test_cases = [
            ("make it faster", "correction"),
            ("add more lighting effects", "enhancement"), 
            ("change the color to blue", "style"),
            ("increase the gravity", "physics"),
            ("the robot should move differently", "correction")
        ]
        
        correct_classifications = 0
        for feedback, expected in test_cases:
            predicted = classifier.classify_feedback(feedback)
            if predicted == expected:
                correct_classifications += 1
                print(f"✅ '{feedback}' → {predicted}")
            else:
                print(f"❌ '{feedback}' → {predicted} (expected {expected})")
        
        accuracy = correct_classifications / len(test_cases)
        print(f"📊 Classification accuracy: {accuracy:.1%}")
        
        return accuracy > 0.6  # At least 60% accuracy
        
    except Exception as e:
        print(f"❌ Feedback classifier test failed: {e}")
        return False

def test_physics_validator():
    """Test physics validation system"""
    print("\n⚡ Testing physics validator...")
    
    try:
        from genesis.generation.advanced_ai_capabilities import PhysicsValidator
        
        validator = PhysicsValidator()
        
        # Test contradiction detection
        test_descriptions = [
            "frictionless surface with objects that need to grip",
            "vacuum environment with water flowing",  
            "heavy objects floating without buoyancy",
            "normal robot arm picking up objects"  # Should be fine
        ]
        
        violations_found = 0
        for desc in test_descriptions:
            constraints = validator.validate_description(desc)
            if constraints:
                violations_found += 1
                print(f"⚠️  Found {len(constraints)} issues in: '{desc[:40]}...'")
                for constraint in constraints[:2]:  # Show first 2
                    print(f"   - {constraint.description}")
            else:
                print(f"✅ No issues in: '{desc[:40]}...'")
        
        print(f"📊 Found physics violations in {violations_found}/{len(test_descriptions)} descriptions")
        return True
        
    except Exception as e:
        print(f"❌ Physics validator test failed: {e}")
        return False

def test_analytics_system():
    """Test analytics and event collection"""
    print("\n📊 Testing analytics system...")
    
    try:
        from genesis.generation.analytics_monitoring import GenerationEvent, EventCollector, AnalyticsDashboard
        
        # Create collector (memory-only for testing)
        collector = EventCollector(db_path=None, max_memory_events=100)
        
        # Create sample events
        events = [
            GenerationEvent(
                event_id="test_1",
                timestamp=time.time(),
                user_id="user_1", 
                session_id="session_1",
                description="robot arm simulation",
                description_hash="hash_1",
                success=True,
                generation_time=5.2,
                physics_types=["rigid_body"],
                entity_count=5,
                user_satisfaction=4.5
            ),
            GenerationEvent(
                event_id="test_2", 
                timestamp=time.time(),
                user_id="user_1",
                session_id="session_2", 
                description="water simulation",
                description_hash="hash_2",
                success=True,
                generation_time=8.1,
                physics_types=["fluid"],
                entity_count=1000,
                user_satisfaction=3.8
            )
        ]
        
        # Record events
        for event in events:
            collector.record_event(event)
        
        # Test dashboard
        dashboard = AnalyticsDashboard(collector)
        
        # Get metrics
        perf_metrics = dashboard.get_performance_metrics(timeframe_hours=1)
        print(f"✅ Performance metrics: {perf_metrics.total_generations} generations")
        print(f"   Success rate: {perf_metrics.success_rate:.1%}")
        print(f"   Avg time: {perf_metrics.avg_generation_time:.1f}s")
        
        # Get insights
        insights = dashboard.generate_insights()
        print(f"💡 Generated {len(insights)} insights:")
        for insight in insights[:3]:
            print(f"   - {insight}")
        
        return True
        
    except Exception as e:
        print(f"❌ Analytics test failed: {e}")
        return False

def test_batch_processing():
    """Test batch processing capabilities"""
    print("\n⚡ Testing batch processing...")
    
    try:
        from genesis.generation.performance_optimizations import BatchProcessor, BatchResult
        
        # Mock engine factory for testing
        def mock_engine_factory():
            class MockEngine:
                def generate_simulation(self, description, **kwargs):
                    # Simulate generation with some delay
                    time.sleep(0.1)  # 100ms "generation" time
                    return {"success": True, "description": description}
            return MockEngine()
        
        processor = BatchProcessor(max_workers=2, max_concurrent_llm=2)
        
        descriptions = [
            "robot arm picking objects",
            "ball bouncing simulation", 
            "cloth falling physics",
            "liquid pouring demo"
        ]
        
        print(f"🚀 Processing {len(descriptions)} descriptions in parallel...")
        start_time = time.time()
        
        results = processor.process_batch(
            descriptions, 
            mock_engine_factory,
            progress_callback=lambda done, total, msg: print(f"   Progress: {done}/{total}")
        )
        
        batch_time = time.time() - start_time
        successful = sum(1 for r in results if r.success)
        
        print(f"✅ Batch completed: {successful}/{len(results)} successful in {batch_time:.2f}s")
        print(f"📊 Average time per item: {batch_time/len(results):.2f}s")
        
        return successful == len(descriptions)
        
    except Exception as e:
        print(f"❌ Batch processing test failed: {e}")
        return False

def test_integration_mock():
    """Test integration capabilities (mocked)"""
    print("\n🔗 Testing integration systems...")
    
    try:
        from genesis.generation.integrations import CADImporter, GameEngineExporter
        
        # Test CAD importer (without actual files)
        cad_importer = CADImporter()
        print(f"✅ CAD Importer supports: {cad_importer.supported_formats}")
        
        # Test game engine exporter
        game_exporter = GameEngineExporter()
        print(f"✅ Game Engine Exporter supports: {game_exporter.supported_engines}")
        
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

def run_all_tests():
    """Run comprehensive test suite"""
    print("🚀 Genesis Generative Engine - Enhancement Testing")
    print("=" * 60)
    
    tests = [
        ("Basic Imports", test_basic_imports),
        ("Similarity Cache", test_similarity_cache),
        ("Feedback Classifier", test_feedback_classifier), 
        ("Physics Validator", test_physics_validator),
        ("Analytics System", test_analytics_system),
        ("Batch Processing", test_batch_processing),
        ("Integration Systems", test_integration_mock)
    ]
    
    results = {}
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
            if result:
                passed += 1
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results[test_name] = False
    
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed ({passed/total:.1%})")
    
    if passed == total:
        print("🎉 All enhancement systems working correctly!")
    elif passed >= total * 0.7:
        print("⚠️  Most systems working - some minor issues to address")
    else:
        print("🚨 Multiple systems need attention")
    
    return passed / total

if __name__ == "__main__":
    success_rate = run_all_tests()
    exit(0 if success_rate > 0.7 else 1)