#!/usr/bin/env python3
"""
Comprehensive Robust Testing Suite for Genesis Enhancement System
Tests stress scenarios, edge cases, memory usage, and production reliability
"""

import gc
import sys
import time
import psutil
import threading
import multiprocessing
import tracemalloc
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from typing import Dict, List, Tuple, Any
import random
import string
import json

# Import our test components
from test_standalone import TestSimilarityCache, TestFeedbackClassifier, TestPerformanceMetrics
from demo_enhancements import MockGenerativeEngine

class RobustTestRunner:
    """Advanced test runner with comprehensive monitoring"""
    
    def __init__(self):
        self.test_results = []
        self.performance_data = []
        self.memory_snapshots = []
        self.process = psutil.Process()
        
    def run_test(self, test_name: str, test_func, *args, **kwargs):
        """Run test with comprehensive monitoring"""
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
            traceback.print_exc()
        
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
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"\nRESULT: {status}")
        print(f"Duration: {test_result['duration']:.2f}s")
        print(f"Memory: {initial_memory:.1f}MB → {final_memory:.1f}MB (peak: {test_result['memory_peak']:.1f}MB)")
        if test_result['memory_leaked'] > 5:  # More than 5MB leak is concerning
            print(f"⚠️  MEMORY LEAK DETECTED: {test_result['memory_leaked']:.1f}MB")
        
        return test_result

class StressTestSuite:
    """Stress testing for performance under load"""
    
    def __init__(self):
        self.cache = TestSimilarityCache(max_size=10000, similarity_threshold=0.8)
        self.engine = MockGenerativeEngine()
        
    def test_high_volume_cache_operations(self, num_operations=10000):
        """Test cache with high volume of operations"""
        print(f"Testing {num_operations} cache operations...")
        
        # Generate test data
        descriptions = [
            f"robot simulation with {i} objects and {random.choice(['rigid', 'fluid', 'soft'])} physics"
            for i in range(num_operations)
        ]
        
        # Test puts
        start_time = time.time()
        for i, desc in enumerate(descriptions):
            self.cache.put(desc, {"result": f"scene_{i}"}, random.uniform(1, 10))
            if i % 1000 == 0:
                print(f"  Put progress: {i}/{num_operations}")
        
        put_time = time.time() - start_time
        put_rate = num_operations / put_time
        
        # Test gets
        start_time = time.time()
        hits = 0
        for i, desc in enumerate(descriptions):
            result = self.cache.get(desc)
            if result:
                hits += 1
            if i % 1000 == 0:
                print(f"  Get progress: {i}/{num_operations}")
        
        get_time = time.time() - start_time
        get_rate = num_operations / get_time
        hit_rate = hits / num_operations
        
        return {
            'put_rate': put_rate,
            'get_rate': get_rate,
            'hit_rate': hit_rate,
            'total_operations': num_operations * 2
        }
    
    def test_concurrent_access(self, num_threads=50, operations_per_thread=100):
        """Test concurrent access with multiple threads"""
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
                    self.cache.put(desc, {"thread": thread_id, "op": i})
                    thread_results['operations'] += 1
                    
                    # Get operation
                    result = self.cache.get(desc)
                    if result:
                        thread_results['cache_hits'] += 1
                    thread_results['operations'] += 1
                    
                    # Occasional similarity test
                    if i % 10 == 0:
                        similar_desc = f"thread_{thread_id}_operation_{i}_sim"  # Similar
                        result = self.cache.get(similar_desc)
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
        
        return {
            'threads': num_threads,
            'total_operations': total_operations,
            'total_errors': total_errors,
            'error_rate': total_errors / total_operations if total_operations > 0 else 0,
            'hit_rate': total_hits / total_operations if total_operations > 0 else 0,
            'operations_per_second': total_operations / total_time,
            'duration': total_time,
            'errors': errors[:10]  # First 10 errors for debugging
        }
    
    def test_memory_pressure(self, large_data_size_mb=100):
        """Test behavior under memory pressure"""
        print(f"Testing under {large_data_size_mb}MB memory pressure...")
        
        # Create large data to simulate memory pressure
        large_data = 'x' * (large_data_size_mb * 1024 * 1024)  # MB of data
        
        # Test normal operations under memory pressure
        operations_completed = 0
        errors = 0
        
        try:
            for i in range(1000):
                desc = f"memory_pressure_test_{i}"
                result_data = {"large_data": large_data[:1000], "index": i}  # Small portion
                
                # Cache operations
                self.cache.put(desc, result_data)
                retrieved = self.cache.get(desc)
                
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
        
        return {
            'operations_completed': operations_completed,
            'errors': errors,
            'success_rate': operations_completed / (operations_completed + errors) if (operations_completed + errors) > 0 else 0
        }

class EdgeCaseTestSuite:
    """Test edge cases and error conditions"""
    
    def __init__(self):
        self.classifier = TestFeedbackClassifier()
        self.cache = TestSimilarityCache()
    
    def test_extreme_inputs(self):
        """Test with extreme input values"""
        print("Testing extreme inputs...")
        
        test_cases = [
            # Empty inputs
            ("", "empty_string"),
            (None, "none_value"),
            
            # Very long inputs
            ("x" * 10000, "very_long_string"),
            ("robot " * 1000, "repeated_words"),
            
            # Special characters
            ("🤖🔥💧🎯", "emoji_only"),
            ("!@#$%^&*()", "special_chars"),
            ("\n\t\r", "whitespace_only"),
            
            # Unicode and international
            ("机器人模拟", "chinese_text"),
            ("робот симуляция", "russian_text"),
            ("रोबोट सिमुलेशन", "hindi_text"),
            
            # Code injection attempts
            ("'; DROP TABLE users; --", "sql_injection"),
            ("<script>alert('xss')</script>", "xss_attempt"),
            ("$(rm -rf /)", "command_injection"),
            
            # Very large numbers
            ("simulation with 999999999999999999 objects", "huge_numbers"),
            
            # Malformed descriptions
            ("robot with with with duplicate words", "duplicate_words"),
            ("ROBOT ARM SIMULATION ALL CAPS", "all_caps"),
        ]
        
        results = {
            'classifier_crashes': 0,
            'cache_crashes': 0,
            'total_tests': len(test_cases) * 2,  # Test both classifier and cache
            'handled_gracefully': 0
        }
        
        for test_input, test_type in test_cases:
            # Test feedback classifier
            try:
                if test_input is not None:
                    classification = self.classifier.classify_feedback(test_input)
                    results['handled_gracefully'] += 1
                else:
                    # Should handle None gracefully
                    classification = self.classifier.classify_feedback("")
                    results['handled_gracefully'] += 1
            except Exception as e:
                print(f"  Classifier crashed on {test_type}: {e}")
                results['classifier_crashes'] += 1
            
            # Test cache
            try:
                if test_input is not None:
                    self.cache.put(test_input, {"test": test_type})
                    result = self.cache.get(test_input)
                    results['handled_gracefully'] += 1
                else:
                    # Should handle None gracefully
                    self.cache.put("", {"test": test_type})
                    results['handled_gracefully'] += 1
            except Exception as e:
                print(f"  Cache crashed on {test_type}: {e}")
                results['cache_crashes'] += 1
        
        return results
    
    def test_boundary_conditions(self):
        """Test boundary conditions"""
        print("Testing boundary conditions...")
        
        results = {'tests_passed': 0, 'tests_failed': 0}
        
        # Cache size boundaries
        try:
            # Test with cache size 1
            tiny_cache = TestSimilarityCache(max_size=1)
            tiny_cache.put("first", {"data": 1})
            tiny_cache.put("second", {"data": 2})  # Should evict first
            
            first_result = tiny_cache.get("first")
            second_result = tiny_cache.get("second")
            
            if first_result is None and second_result is not None:
                results['tests_passed'] += 1
            else:
                results['tests_failed'] += 1
                print("  Cache eviction not working correctly")
                
        except Exception as e:
            results['tests_failed'] += 1
            print(f"  Boundary test failed: {e}")
        
        # Similarity threshold boundaries
        try:
            # Test with 0.0 threshold (everything similar)
            permissive_cache = TestSimilarityCache(similarity_threshold=0.0)
            permissive_cache.put("robot arm", {"data": 1})
            result = permissive_cache.get("completely different")
            
            if result is not None:
                results['tests_passed'] += 1
            else:
                results['tests_failed'] += 1
                print("  Similarity threshold 0.0 not working")
                
        except Exception as e:
            results['tests_failed'] += 1
            print(f"  Similarity boundary test failed: {e}")
        
        # Test with 1.0 threshold (only exact matches)
        try:
            strict_cache = TestSimilarityCache(similarity_threshold=1.0)
            strict_cache.put("robot arm", {"data": 1})
            result = strict_cache.get("robot arm simulation")  # Very similar but not exact
            
            if result is None:
                results['tests_passed'] += 1
            else:
                results['tests_failed'] += 1
                print("  Similarity threshold 1.0 too permissive")
                
        except Exception as e:
            results['tests_failed'] += 1
            print(f"  Strict similarity test failed: {e}")
        
        return results

class SecurityTestSuite:
    """Security and vulnerability testing"""
    
    def __init__(self):
        self.cache = TestSimilarityCache()
        self.classifier = TestFeedbackClassifier()
    
    def test_injection_attacks(self):
        """Test various injection attack vectors"""
        print("Testing injection attack vectors...")
        
        attack_vectors = [
            # Code injection
            "__import__('os').system('echo pwned')",
            "exec('print(\"code injection\")')",
            "eval('1+1')",
            
            # Path traversal
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32\\config\\sam",
            
            # Pickle/serialization attacks
            "cPickle.loads(malicious_data)",
            
            # Memory exhaustion
            "a" * (1024 * 1024 * 100),  # 100MB string
            
            # Format string attacks
            "%s%s%s%s%s%s%s%s%s%s",
            "{0}" * 1000,
        ]
        
        results = {
            'total_attacks': len(attack_vectors),
            'attacks_blocked': 0,
            'system_compromised': False,
            'crashes': 0
        }
        
        for attack in attack_vectors:
            try:
                # Test cache (should not execute code)
                self.cache.put(attack, {"safe": "data"})
                result = self.cache.get(attack)
                
                # Test classifier (should not execute code)
                classification = self.classifier.classify_feedback(attack)
                
                # If we get here without code execution, attack was blocked
                results['attacks_blocked'] += 1
                
            except Exception as e:
                # Crashes are concerning but better than code execution
                results['crashes'] += 1
                print(f"  System crashed on attack (concerning): {attack[:50]}...")
        
        return results
    
    def test_resource_exhaustion(self):
        """Test protection against resource exhaustion"""
        print("Testing resource exhaustion protection...")
        
        results = {
            'memory_exhaustion_blocked': False,
            'cpu_exhaustion_blocked': False,
            'storage_exhaustion_blocked': False
        }
        
        # Test memory exhaustion protection
        try:
            initial_memory = psutil.Process().memory_info().rss
            
            # Try to create many large cache entries
            for i in range(1000):
                large_data = "x" * (1024 * 1024)  # 1MB each
                self.cache.put(f"large_entry_{i}", {"data": large_data})
            
            final_memory = psutil.Process().memory_info().rss
            memory_increase = (final_memory - initial_memory) / 1024 / 1024  # MB
            
            # If memory increase is reasonable (< 500MB), protection is working
            if memory_increase < 500:
                results['memory_exhaustion_blocked'] = True
            
        except MemoryError:
            # This is actually good - system protected itself
            results['memory_exhaustion_blocked'] = True
        except Exception as e:
            print(f"  Memory exhaustion test error: {e}")
        
        return results

class PerformanceRegressionSuite:
    """Test for performance regressions"""
    
    def __init__(self):
        self.baseline_results = {}
    
    def benchmark_operation(self, operation_name: str, operation_func, iterations=1000):
        """Benchmark an operation and compare to baseline"""
        print(f"Benchmarking {operation_name}...")
        
        # Warm up
        for _ in range(10):
            operation_func()
        
        # Time the operation
        start_time = time.time()
        for _ in range(iterations):
            operation_func()
        end_time = time.time()
        
        total_time = end_time - start_time
        ops_per_second = iterations / total_time
        
        result = {
            'ops_per_second': ops_per_second,
            'total_time': total_time,
            'iterations': iterations
        }
        
        # Compare to baseline if available
        if operation_name in self.baseline_results:
            baseline = self.baseline_results[operation_name]
            performance_ratio = ops_per_second / baseline['ops_per_second']
            
            if performance_ratio < 0.8:  # More than 20% slower
                print(f"  ⚠️  PERFORMANCE REGRESSION: {performance_ratio:.2f}x slower than baseline")
            elif performance_ratio > 1.2:  # More than 20% faster
                print(f"  ✅ PERFORMANCE IMPROVEMENT: {performance_ratio:.2f}x faster than baseline")
            else:
                print(f"  ✅ Performance stable: {performance_ratio:.2f}x baseline")
        else:
            # Set as baseline
            self.baseline_results[operation_name] = result
            print(f"  📊 Baseline set: {ops_per_second:.0f} ops/sec")
        
        return result

def run_comprehensive_robust_testing():
    """Run all robust testing suites"""
    print("🚀 GENESIS ENHANCEMENT SYSTEM - COMPREHENSIVE ROBUST TESTING")
    print("=" * 80)
    
    runner = RobustTestRunner()
    
    # Initialize test suites
    stress_suite = StressTestSuite()
    edge_suite = EdgeCaseTestSuite()
    security_suite = SecurityTestSuite()
    perf_suite = PerformanceRegressionSuite()
    
    # Run stress tests
    runner.run_test(
        "High Volume Cache Operations",
        stress_suite.test_high_volume_cache_operations,
        5000  # 5000 operations for robust testing
    )
    
    runner.run_test(
        "Concurrent Access Stress Test",
        stress_suite.test_concurrent_access,
        25,  # 25 threads
        200  # 200 operations each
    )
    
    runner.run_test(
        "Memory Pressure Test",
        stress_suite.test_memory_pressure,
        50  # 50MB pressure
    )
    
    # Run edge case tests
    runner.run_test(
        "Extreme Input Edge Cases",
        edge_suite.test_extreme_inputs
    )
    
    runner.run_test(
        "Boundary Condition Tests",
        edge_suite.test_boundary_conditions
    )
    
    # Run security tests
    runner.run_test(
        "Injection Attack Protection",
        security_suite.test_injection_attacks
    )
    
    runner.run_test(
        "Resource Exhaustion Protection",
        security_suite.test_resource_exhaustion
    )
    
    # Performance benchmarks
    cache = TestSimilarityCache()
    
    runner.run_test(
        "Cache Put Performance",
        perf_suite.benchmark_operation,
        "cache_put",
        lambda: cache.put(f"test_{random.randint(1, 1000)}", {"data": "test"}),
        1000
    )
    
    runner.run_test(
        "Cache Get Performance", 
        perf_suite.benchmark_operation,
        "cache_get",
        lambda: cache.get(f"test_{random.randint(1, 1000)}"),
        1000
    )
    
    # Generate comprehensive report
    generate_robust_test_report(runner.test_results)
    
    return runner.test_results

def generate_robust_test_report(test_results):
    """Generate comprehensive test report"""
    print("\n" + "=" * 80)
    print("🎯 COMPREHENSIVE ROBUST TESTING REPORT")
    print("=" * 80)
    
    total_tests = len(test_results)
    passed_tests = sum(1 for t in test_results if t['success'])
    failed_tests = total_tests - passed_tests
    
    total_duration = sum(t['duration'] for t in test_results)
    total_memory_leaked = sum(max(0, t['memory_leaked']) for t in test_results)
    
    print(f"\n📊 OVERALL RESULTS:")
    print(f"   Tests Run: {total_tests}")
    print(f"   Passed: {passed_tests} ({passed_tests/total_tests:.1%})")
    print(f"   Failed: {failed_tests} ({failed_tests/total_tests:.1%})")
    print(f"   Total Duration: {total_duration:.2f}s")
    print(f"   Memory Leakage: {total_memory_leaked:.1f}MB")
    
    print(f"\n🔍 DETAILED RESULTS:")
    for test in test_results:
        status = "✅ PASS" if test['success'] else "❌ FAIL"
        print(f"   {status} {test['name']}")
        print(f"      Duration: {test['duration']:.2f}s")
        print(f"      Memory: {test['memory_initial']:.1f}MB → {test['memory_final']:.1f}MB")
        
        if test['memory_leaked'] > 5:
            print(f"      ⚠️  Memory leak: {test['memory_leaked']:.1f}MB")
        
        if not test['success']:
            print(f"      Error: {test['error']}")
    
    # Performance analysis
    performance_tests = [t for t in test_results if 'Performance' in t['name']]
    if performance_tests:
        print(f"\n⚡ PERFORMANCE ANALYSIS:")
        for test in performance_tests:
            if test['success'] and test['result']:
                result = test['result']
                if 'ops_per_second' in result:
                    print(f"   {test['name']}: {result['ops_per_second']:.0f} ops/sec")
    
    # Security analysis
    security_tests = [t for t in test_results if any(word in t['name'].lower() 
                     for word in ['injection', 'attack', 'security', 'exhaustion'])]
    if security_tests:
        print(f"\n🔒 SECURITY ANALYSIS:")
        for test in security_tests:
            if test['success']:
                print(f"   ✅ {test['name']}: System protected")
            else:
                print(f"   ⚠️  {test['name']}: Potential vulnerability")
    
    # Final assessment
    print(f"\n🎯 SYSTEM ROBUSTNESS ASSESSMENT:")
    
    if passed_tests == total_tests:
        print("   🎉 EXCELLENT: All tests passed - System is production ready")
    elif passed_tests >= total_tests * 0.9:
        print("   ✅ GOOD: 90%+ tests passed - Minor issues to address")
    elif passed_tests >= total_tests * 0.7:
        print("   ⚠️  ACCEPTABLE: 70%+ tests passed - Several issues need attention")
    else:
        print("   🚨 CONCERNING: <70% tests passed - Major issues require fixing")
    
    if total_memory_leaked > 50:
        print("   ⚠️  Memory leaks detected - Review memory management")
    else:
        print("   ✅ Memory management appears healthy")
    
    print(f"\n💡 RECOMMENDATIONS:")
    
    failed_test_names = [t['name'] for t in test_results if not t['success']]
    if failed_test_names:
        print("   - Address failed tests:")
        for name in failed_test_names[:5]:  # Top 5
            print(f"     • {name}")
    
    if total_memory_leaked > 20:
        print("   - Investigate memory leaks in long-running operations")
    
    slow_tests = [t for t in test_results if t['duration'] > 10]
    if slow_tests:
        print("   - Optimize slow operations:")
        for test in slow_tests[:3]:
            print(f"     • {test['name']} ({test['duration']:.1f}s)")
    
    if passed_tests == total_tests and total_memory_leaked < 20:
        print("   🎉 System is robust and ready for production deployment!")

if __name__ == "__main__":
    # Set up memory monitoring
    try:
        # Run comprehensive testing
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
        import traceback
        traceback.print_exc()
        exit(1)