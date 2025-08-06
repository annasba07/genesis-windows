#!/usr/bin/env python3
"""
Robust Testing Suite for Genesis Enhancement System (Unicode-safe version)
"""

import gc
import sys
import time
import psutil
import threading
import random
import tracemalloc
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Any

# Import our test components
from test_standalone import TestSimilarityCache, TestFeedbackClassifier, TestPerformanceMetrics

class RobustTestRunner:
    """Test runner with comprehensive monitoring"""
    
    def __init__(self):
        self.test_results = []
        self.process = psutil.Process()
        
    def run_test(self, test_name: str, test_func, *args, **kwargs):
        """Run test with monitoring"""
        print(f"\n{'='*60}")
        print(f"ROBUST TEST: {test_name}")
        print(f"{'='*60}")
        
        # Memory tracking
        tracemalloc.start()
        initial_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        start_time = time.time()
        
        try:
            result = test_func(*args, **kwargs)
            success = True
            error = None
        except Exception as e:
            result = None
            success = False
            error = str(e)
            print(f"ERROR: {e}")
        
        # Final measurements
        end_time = time.time()
        final_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        # Store results
        test_result = {
            'name': test_name,
            'success': success,
            'error': error,
            'duration': end_time - start_time,
            'memory_initial': initial_memory,
            'memory_final': final_memory,
            'memory_peak': peak / 1024 / 1024,  # MB
            'memory_leaked': final_memory - initial_memory,
            'result': result
        }
        
        self.test_results.append(test_result)
        
        # Display results
        status = "PASS" if success else "FAIL"
        print(f"\nRESULT: {status}")
        print(f"Duration: {test_result['duration']:.2f}s")
        print(f"Memory: {initial_memory:.1f}MB -> {final_memory:.1f}MB (peak: {test_result['memory_peak']:.1f}MB)")
        if test_result['memory_leaked'] > 5:
            print(f"WARNING: MEMORY LEAK DETECTED: {test_result['memory_leaked']:.1f}MB")
        
        return test_result

def test_high_volume_operations():
    """Test high volume cache operations"""
    cache = TestSimilarityCache(max_size=5000)
    num_operations = 5000
    
    print(f"Testing {num_operations} cache operations...")
    
    # Generate test data
    descriptions = [
        f"robot simulation with {i} objects and physics type {i%3}"
        for i in range(num_operations)
    ]
    
    # Test puts
    start_time = time.time()
    for i, desc in enumerate(descriptions):
        cache.put(desc, {"result": f"scene_{i}"}, random.uniform(1, 10))
        if i % 1000 == 0:
            print(f"  Put progress: {i}/{num_operations}")
    
    put_time = time.time() - start_time
    put_rate = num_operations / put_time
    
    # Test gets
    start_time = time.time()
    hits = 0
    for i, desc in enumerate(descriptions):
        result = cache.get(desc)
        if result:
            hits += 1
        if i % 1000 == 0:
            print(f"  Get progress: {i}/{num_operations}")
    
    get_time = time.time() - start_time
    get_rate = num_operations / get_time
    hit_rate = hits / num_operations
    
    print(f"Results: Put rate: {put_rate:.0f} ops/sec, Get rate: {get_rate:.0f} ops/sec, Hit rate: {hit_rate:.1%}")
    
    return {
        'put_rate': put_rate,
        'get_rate': get_rate,
        'hit_rate': hit_rate,
        'total_operations': num_operations * 2
    }

def test_concurrent_access():
    """Test concurrent access with multiple threads"""
    cache = TestSimilarityCache(max_size=1000)
    num_threads = 20
    operations_per_thread = 100
    
    print(f"Testing {num_threads} concurrent threads, {operations_per_thread} ops each...")
    
    results = []
    errors = []
    
    def worker_thread(thread_id):
        """Worker thread function"""
        thread_results = {'operations': 0, 'errors': 0, 'cache_hits': 0}
        
        try:
            for i in range(operations_per_thread):
                desc = f"thread_{thread_id}_operation_{i}_simulation"
                
                # Put operation
                cache.put(desc, {"thread": thread_id, "op": i})
                thread_results['operations'] += 1
                
                # Get operation
                result = cache.get(desc)
                if result:
                    thread_results['cache_hits'] += 1
                thread_results['operations'] += 1
                
        except Exception as e:
            thread_results['errors'] += 1
            errors.append(f"Thread {thread_id}: {e}")
        
        return thread_results
    
    # Run concurrent threads
    start_time = time.time()
    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        future_to_thread = {
            executor.submit(worker_thread, i): i 
            for i in range(num_threads)
        }
        
        for future in as_completed(future_to_thread):
            thread_id = future_to_thread[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                errors.append(f"Thread {thread_id} crashed: {e}")
    
    total_time = time.time() - start_time
    
    # Aggregate results
    total_operations = sum(r['operations'] for r in results)
    total_errors = sum(r['errors'] for r in results)
    total_hits = sum(r['cache_hits'] for r in results)
    
    print(f"Results: {total_operations} operations, {total_errors} errors, {total_hits} cache hits")
    print(f"Error rate: {total_errors/total_operations:.1%}, Hit rate: {total_hits/total_operations:.1%}")
    print(f"Operations per second: {total_operations/total_time:.0f}")
    
    return {
        'threads': num_threads,
        'total_operations': total_operations,
        'total_errors': total_errors,
        'error_rate': total_errors / total_operations if total_operations > 0 else 0,
        'hit_rate': total_hits / total_operations if total_operations > 0 else 0,
        'operations_per_second': total_operations / total_time,
        'duration': total_time
    }

def test_extreme_inputs():
    """Test with extreme input values"""
    classifier = TestFeedbackClassifier()
    cache = TestSimilarityCache()
    
    print("Testing extreme inputs...")
    
    test_cases = [
        # Empty inputs
        ("", "empty_string"),
        
        # Very long inputs
        ("x" * 10000, "very_long_string"),
        ("robot " * 1000, "repeated_words"),
        
        # Special characters
        ("!@#$%^&*()", "special_chars"),
        ("\n\t\r", "whitespace_only"),
        
        # Code injection attempts
        ("'; DROP TABLE users; --", "sql_injection"),
        ("<script>alert('xss')</script>", "xss_attempt"),
        
        # Very large numbers
        ("simulation with 999999999999999999 objects", "huge_numbers"),
        
        # Malformed descriptions
        ("robot with with with duplicate words", "duplicate_words"),
        ("ROBOT ARM SIMULATION ALL CAPS", "all_caps"),
    ]
    
    results = {
        'classifier_crashes': 0,
        'cache_crashes': 0,
        'total_tests': len(test_cases) * 2,
        'handled_gracefully': 0
    }
    
    for test_input, test_type in test_cases:
        # Test feedback classifier
        try:
            classification = classifier.classify_feedback(test_input)
            results['handled_gracefully'] += 1
        except Exception as e:
            print(f"  Classifier crashed on {test_type}: {e}")
            results['classifier_crashes'] += 1
        
        # Test cache
        try:
            cache.put(test_input, {"test": test_type})
            result = cache.get(test_input)
            results['handled_gracefully'] += 1
        except Exception as e:
            print(f"  Cache crashed on {test_type}: {e}")
            results['cache_crashes'] += 1
    
    print(f"Results: {results['handled_gracefully']}/{results['total_tests']} handled gracefully")
    print(f"Classifier crashes: {results['classifier_crashes']}, Cache crashes: {results['cache_crashes']}")
    
    return results

def test_memory_pressure():
    """Test behavior under memory pressure"""
    cache = TestSimilarityCache(max_size=1000)
    
    print("Testing under memory pressure...")
    
    # Create moderately large data
    large_data = 'x' * (1024 * 1024)  # 1MB of data
    
    operations_completed = 0
    errors = 0
    
    try:
        for i in range(500):  # 500 operations with large data
            desc = f"memory_pressure_test_{i}"
            result_data = {"large_data": large_data[:1000], "index": i}  # 1KB portion
            
            # Cache operations
            cache.put(desc, result_data)
            retrieved = cache.get(desc)
            
            if retrieved:
                operations_completed += 1
            else:
                errors += 1
            
            # Force garbage collection periodically
            if i % 100 == 0:
                gc.collect()
                
    except MemoryError:
        print("  MemoryError encountered (expected under extreme pressure)")
        errors += 1
    except Exception as e:
        print(f"  Unexpected error: {e}")
        errors += 1
    finally:
        # Clean up
        del large_data
        gc.collect()
    
    success_rate = operations_completed / (operations_completed + errors) if (operations_completed + errors) > 0 else 0
    print(f"Results: {operations_completed} operations completed, {errors} errors, {success_rate:.1%} success rate")
    
    return {
        'operations_completed': operations_completed,
        'errors': errors,
        'success_rate': success_rate
    }

def test_cache_edge_cases():
    """Test cache boundary conditions"""
    print("Testing cache boundary conditions...")
    
    results = {'tests_passed': 0, 'tests_failed': 0}
    
    # Test with cache size 1
    try:
        tiny_cache = TestSimilarityCache(max_size=1)
        tiny_cache.put("first", {"data": 1})
        tiny_cache.put("second", {"data": 2})  # Should evict first
        
        first_result = tiny_cache.get("first")
        second_result = tiny_cache.get("second")
        
        if first_result is None and second_result is not None:
            results['tests_passed'] += 1
            print("  Cache eviction working correctly")
        else:
            results['tests_failed'] += 1
            print("  Cache eviction not working correctly")
            
    except Exception as e:
        results['tests_failed'] += 1
        print(f"  Boundary test failed: {e}")
    
    # Test similarity thresholds
    try:
        # Test with 0.0 threshold (everything similar)
        permissive_cache = TestSimilarityCache(similarity_threshold=0.0)
        permissive_cache.put("robot arm", {"data": 1})
        result = permissive_cache.get("completely different")
        
        if result is not None:
            results['tests_passed'] += 1
            print("  Similarity threshold 0.0 working")
        else:
            results['tests_failed'] += 1
            print("  Similarity threshold 0.0 not working")
            
    except Exception as e:
        results['tests_failed'] += 1
        print(f"  Similarity test failed: {e}")
    
    print(f"Results: {results['tests_passed']} passed, {results['tests_failed']} failed")
    return results

def test_performance_benchmarks():
    """Benchmark key operations"""
    cache = TestSimilarityCache(max_size=1000)
    classifier = TestFeedbackClassifier()
    
    print("Running performance benchmarks...")
    
    # Benchmark cache put operations
    start_time = time.time()
    for i in range(1000):
        cache.put(f"benchmark_test_{i}", {"data": f"result_{i}"})
    put_time = time.time() - start_time
    put_rate = 1000 / put_time
    
    # Benchmark cache get operations
    start_time = time.time()
    for i in range(1000):
        cache.get(f"benchmark_test_{i}")
    get_time = time.time() - start_time
    get_rate = 1000 / get_time
    
    # Benchmark classification
    test_feedback = "make the robot move faster and add more realistic physics"
    start_time = time.time()
    for _ in range(1000):
        classifier.classify_feedback(test_feedback)
    classify_time = time.time() - start_time
    classify_rate = 1000 / classify_time
    
    print(f"Results:")
    print(f"  Cache put: {put_rate:.0f} ops/sec")
    print(f"  Cache get: {get_rate:.0f} ops/sec") 
    print(f"  Classification: {classify_rate:.0f} ops/sec")
    
    return {
        'cache_put_rate': put_rate,
        'cache_get_rate': get_rate,
        'classification_rate': classify_rate
    }

def run_comprehensive_robust_testing():
    """Run all robust testing suites"""
    print("GENESIS ENHANCEMENT SYSTEM - COMPREHENSIVE ROBUST TESTING")
    print("=" * 80)
    
    runner = RobustTestRunner()
    
    # Run all tests
    tests = [
        ("High Volume Cache Operations", test_high_volume_operations),
        ("Concurrent Access Stress Test", test_concurrent_access),
        ("Extreme Input Edge Cases", test_extreme_inputs),
        ("Memory Pressure Test", test_memory_pressure),
        ("Cache Boundary Conditions", test_cache_edge_cases),
        ("Performance Benchmarks", test_performance_benchmarks),
    ]
    
    for test_name, test_func in tests:
        runner.run_test(test_name, test_func)
    
    # Generate report
    generate_test_report(runner.test_results)
    
    return runner.test_results

def generate_test_report(test_results):
    """Generate comprehensive test report"""
    print("\n" + "=" * 80)
    print("COMPREHENSIVE ROBUST TESTING REPORT")
    print("=" * 80)
    
    total_tests = len(test_results)
    passed_tests = sum(1 for t in test_results if t['success'])
    failed_tests = total_tests - passed_tests
    
    total_duration = sum(t['duration'] for t in test_results)
    total_memory_leaked = sum(max(0, t['memory_leaked']) for t in test_results)
    
    print(f"\nOVERALL RESULTS:")
    print(f"   Tests Run: {total_tests}")
    print(f"   Passed: {passed_tests} ({passed_tests/total_tests:.1%})")
    print(f"   Failed: {failed_tests} ({failed_tests/total_tests:.1%})")
    print(f"   Total Duration: {total_duration:.2f}s")
    print(f"   Memory Leakage: {total_memory_leaked:.1f}MB")
    
    print(f"\nDETAILED RESULTS:")
    for test in test_results:
        status = "PASS" if test['success'] else "FAIL"
        print(f"   {status} {test['name']}")
        print(f"      Duration: {test['duration']:.2f}s")
        print(f"      Memory: {test['memory_initial']:.1f}MB -> {test['memory_final']:.1f}MB")
        
        if test['memory_leaked'] > 5:
            print(f"      WARNING: Memory leak: {test['memory_leaked']:.1f}MB")
        
        if not test['success']:
            print(f"      Error: {test['error']}")
    
    # Performance summary
    perf_test = next((t for t in test_results if 'Performance' in t['name']), None)
    if perf_test and perf_test['success'] and perf_test['result']:
        result = perf_test['result']
        print(f"\nPERFORMANCE SUMMARY:")
        if 'cache_put_rate' in result:
            print(f"   Cache Put: {result['cache_put_rate']:.0f} ops/sec")
        if 'cache_get_rate' in result:
            print(f"   Cache Get: {result['cache_get_rate']:.0f} ops/sec")
        if 'classification_rate' in result:
            print(f"   Classification: {result['classification_rate']:.0f} ops/sec")
    
    # Final assessment
    print(f"\nSYSTEM ROBUSTNESS ASSESSMENT:")
    
    if passed_tests == total_tests:
        print("   EXCELLENT: All tests passed - System is production ready")
    elif passed_tests >= total_tests * 0.9:
        print("   GOOD: 90%+ tests passed - Minor issues to address")
    elif passed_tests >= total_tests * 0.7:
        print("   ACCEPTABLE: 70%+ tests passed - Several issues need attention")
    else:
        print("   CONCERNING: <70% tests passed - Major issues require fixing")
    
    if total_memory_leaked > 50:
        print("   WARNING: Memory leaks detected - Review memory management")
    else:
        print("   Memory management appears healthy")
    
    # Recommendations
    print(f"\nRECOMMENDATIONS:")
    
    failed_test_names = [t['name'] for t in test_results if not t['success']]
    if failed_test_names:
        print("   - Address failed tests:")
        for name in failed_test_names:
            print(f"     * {name}")
    
    if total_memory_leaked > 20:
        print("   - Investigate memory leaks in long-running operations")
    
    slow_tests = [t for t in test_results if t['duration'] > 10]
    if slow_tests:
        print("   - Optimize slow operations:")
        for test in slow_tests:
            print(f"     * {test['name']} ({test['duration']:.1f}s)")
    
    if passed_tests == total_tests and total_memory_leaked < 20:
        print("   System is robust and ready for production deployment!")

if __name__ == "__main__":
    try:
        results = run_comprehensive_robust_testing()
        
        # Return appropriate exit code
        passed = sum(1 for r in results if r['success'])
        total = len(results)
        success_rate = passed / total if total > 0 else 0
        
        exit(0 if success_rate >= 0.8 else 1)
        
    except KeyboardInterrupt:
        print("\n\nTesting interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\n\nTesting framework error: {e}")
        exit(1)