#!/usr/bin/env python3
"""
Simple test for Genesis Generative Engine enhancements
"""

import sys
import os
import time

# Add genesis to path
sys.path.insert(0, os.path.dirname(__file__))

def test_imports():
    """Test that our enhancement modules can be imported"""
    print("Testing imports...")
    
    try:
        from genesis.generation.performance_optimizations import SimilarityCache
        print("PASS: Performance optimizations imported")
        
        from genesis.generation.analytics_monitoring import GenerationEvent
        print("PASS: Analytics monitoring imported")
        
        from genesis.generation.advanced_ai_capabilities import FeedbackClassifier
        print("PASS: Advanced AI capabilities imported")
        
        return True
    except Exception as e:
        print(f"FAIL: Import error - {e}")
        return False

def test_cache():
    """Test the similarity cache"""
    print("\nTesting similarity cache...")
    
    try:
        from genesis.generation.performance_optimizations import SimilarityCache
        
        cache = SimilarityCache(max_size=5, ttl_hours=1)
        
        # Add some test data
        cache.put("robot arm", {"scene": "test1"}, 2.5)
        cache.put("water sim", {"scene": "test2"}, 3.0)
        
        # Test retrieval
        result = cache.get("robot arm")
        if result and result[0]["scene"] == "test1":
            print("PASS: Cache storage and retrieval works")
            return True
        else:
            print("FAIL: Cache retrieval failed")
            return False
            
    except Exception as e:
        print(f"FAIL: Cache error - {e}")
        return False

def test_feedback():
    """Test feedback classification"""
    print("\nTesting feedback classifier...")
    
    try:
        from genesis.generation.advanced_ai_capabilities import FeedbackClassifier
        
        classifier = FeedbackClassifier()
        
        result = classifier.classify_feedback("make it faster")
        if result == "correction":
            print("PASS: Feedback classification works")
            return True
        else:
            print(f"FAIL: Expected 'correction', got '{result}'")
            return False
            
    except Exception as e:
        print(f"FAIL: Feedback error - {e}")
        return False

def main():
    print("Genesis Enhancement System - Simple Test")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_cache, 
        test_feedback
    ]
    
    passed = 0
    for test in tests:
        if test():
            passed += 1
    
    print(f"\nResults: {passed}/{len(tests)} tests passed")
    
    if passed == len(tests):
        print("SUCCESS: All core systems working!")
    else:
        print("WARNING: Some systems need attention")

if __name__ == "__main__":
    main()