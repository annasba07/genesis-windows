"""
Performance Optimizations for Genesis Generative Engine

Implements caching, batch processing, and performance monitoring
to significantly improve generation speed and efficiency.
"""

import time
import hashlib
import pickle
import threading
import asyncio
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from typing import Dict, List, Optional, Any, Tuple, Union, Callable, Awaitable
from dataclasses import dataclass, field
from functools import lru_cache, wraps
import logging

import genesis as gs

logger = logging.getLogger(__name__)

@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    result: Any
    timestamp: float
    access_count: int = 0
    generation_time: float = 0.0
    description_hash: str = ""
    similarity_score: float = 1.0

@dataclass
class BatchResult:
    """Result of batch generation"""
    index: int  
    description: str
    scene: Optional[Any] = None
    success: bool = False
    error: Optional[str] = None
    generation_time: float = 0.0
    cache_hit: bool = False

@dataclass 
class PerformanceMetrics:
    """Performance tracking metrics"""
    total_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    avg_generation_time: float = 0.0
    total_generation_time: float = 0.0
    concurrent_requests: int = 0
    peak_concurrent_requests: int = 0
    errors: int = 0
    
    @property
    def cache_hit_rate(self) -> float:
        total = self.cache_hits + self.cache_misses
        return self.cache_hits / total if total > 0 else 0.0

class SimilarityCache:
    """Advanced caching system with similarity detection"""
    
    def __init__(self, 
                 max_size: int = 1000,
                 ttl_hours: float = 24,
                 similarity_threshold: float = 0.8,
                 enable_semantic_matching: bool = True):
        
        self.max_size = max_size
        self.ttl_seconds = ttl_hours * 3600
        self.similarity_threshold = similarity_threshold
        self.enable_semantic_matching = enable_semantic_matching
        
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = threading.RLock()
        self._access_order: List[str] = []  # For LRU eviction
        
        # For semantic similarity (would need sentence-transformers)
        self._embeddings_cache: Dict[str, Any] = {}
        
        logger.info(f"SimilarityCache initialized: max_size={max_size}, ttl={ttl_hours}h, threshold={similarity_threshold}")
    
    def _generate_key(self, description: str, **kwargs) -> str:
        """Generate cache key from description and parameters"""
        # Normalize description
        normalized = description.strip().lower()
        
        # Include relevant parameters in key
        params_str = "|".join(f"{k}:{v}" for k, v in sorted(kwargs.items()) 
                             if k in ['show_viewer', 'simulation_steps', 'auto_run'])
        
        key_string = f"{normalized}|{params_str}"
        return hashlib.sha256(key_string.encode()).hexdigest()[:16]
    
    def _is_expired(self, entry: CacheEntry) -> bool:
        """Check if cache entry has expired"""
        return time.time() - entry.timestamp > self.ttl_seconds
    
    def _evict_expired(self):
        """Remove expired entries"""
        current_time = time.time()
        expired_keys = [
            key for key, entry in self._cache.items()
            if current_time - entry.timestamp > self.ttl_seconds
        ]
        
        for key in expired_keys:
            del self._cache[key]
            if key in self._access_order:
                self._access_order.remove(key)
        
        if expired_keys:
            logger.debug(f"Evicted {len(expired_keys)} expired cache entries")
    
    def _evict_lru(self):
        """Evict least recently used entries to maintain size limit"""
        while len(self._cache) >= self.max_size and self._access_order:
            lru_key = self._access_order.pop(0)
            if lru_key in self._cache:
                del self._cache[lru_key]
    
    def _compute_similarity(self, desc1: str, desc2: str) -> float:
        """Compute similarity between two descriptions"""
        # Simple token-based similarity (could be enhanced with embeddings)
        words1 = set(desc1.lower().split())
        words2 = set(desc2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def get(self, description: str, **kwargs) -> Optional[Tuple[Any, bool]]:
        """Get from cache, returns (result, is_exact_match)"""
        with self._lock:
            # Clean up expired entries
            self._evict_expired()
            
            # Try exact match first
            key = self._generate_key(description, **kwargs)
            if key in self._cache:
                entry = self._cache[key]
                if not self._is_expired(entry):
                    # Move to end for LRU
                    if key in self._access_order:
                        self._access_order.remove(key)
                    self._access_order.append(key)
                    
                    entry.access_count += 1
                    logger.debug(f"Cache hit (exact): {key}")
                    return entry.result, True
            
            # Try similarity matching if enabled
            if self.enable_semantic_matching:
                best_match = None
                best_similarity = 0.0
                
                for cached_key, entry in self._cache.items():
                    if self._is_expired(entry):
                        continue
                    
                    # Extract original description from cache entry
                    similarity = self._compute_similarity(description, entry.description_hash)
                    
                    if similarity > best_similarity and similarity >= self.similarity_threshold:
                        best_similarity = similarity
                        best_match = (cached_key, entry)
                
                if best_match:
                    cached_key, entry = best_match
                    # Move to end for LRU
                    if cached_key in self._access_order:
                        self._access_order.remove(cached_key)
                    self._access_order.append(cached_key)
                    
                    entry.access_count += 1
                    entry.similarity_score = best_similarity
                    logger.debug(f"Cache hit (similar): {cached_key}, similarity={best_similarity:.2f}")
                    return entry.result, False
            
            return None
    
    def put(self, description: str, result: Any, generation_time: float = 0.0, **kwargs):
        """Store result in cache"""
        with self._lock:
            key = self._generate_key(description, **kwargs)
            
            # Evict if necessary
            self._evict_lru()
            
            entry = CacheEntry(
                result=result,
                timestamp=time.time(),
                generation_time=generation_time,
                description_hash=description  # Store original for similarity matching
            )
            
            self._cache[key] = entry
            
            # Add to access order
            if key in self._access_order:
                self._access_order.remove(key)
            self._access_order.append(key)
            
            logger.debug(f"Cache put: {key}")
    
    def clear(self):
        """Clear all cache entries"""
        with self._lock:
            self._cache.clear()
            self._access_order.clear()
            logger.info("Cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            total_size = sum(len(pickle.dumps(entry.result)) for entry in self._cache.values()) / 1024 / 1024  # MB
            
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "total_size_mb": round(total_size, 2),
                "hit_rate": sum(entry.access_count for entry in self._cache.values()) / len(self._cache) if self._cache else 0,
                "avg_generation_time": sum(entry.generation_time for entry in self._cache.values()) / len(self._cache) if self._cache else 0,
                "oldest_entry_age_hours": (time.time() - min(entry.timestamp for entry in self._cache.values())) / 3600 if self._cache else 0
            }

class BatchProcessor:
    """Handles batch processing of multiple generation requests"""
    
    def __init__(self, max_workers: int = 4, max_concurrent_llm: int = 2):
        self.max_workers = max_workers
        self.max_concurrent_llm = max_concurrent_llm
        self._semaphore = threading.Semaphore(max_concurrent_llm)
        
    def process_batch(self, 
                     descriptions: List[str],
                     engine_factory: Callable,
                     progress_callback: Optional[Callable[[int, int, str], None]] = None,
                     **generation_kwargs) -> List[BatchResult]:
        """Process multiple descriptions in parallel"""
        
        results = [None] * len(descriptions)
        
        def generate_single(index: int, description: str) -> BatchResult:
            """Generate single simulation with resource management"""
            result = BatchResult(index=index, description=description)
            
            try:
                # Limit concurrent LLM requests
                with self._semaphore:
                    start_time = time.time()
                    
                    # Create engine instance for this worker
                    engine = engine_factory()
                    
                    # Generate simulation
                    scene = engine.generate_simulation(description, **generation_kwargs)
                    
                    result.scene = scene
                    result.success = True
                    result.generation_time = time.time() - start_time
                    
                    if progress_callback:
                        progress_callback(index + 1, len(descriptions), f"Completed: {description[:50]}")
                    
            except Exception as e:
                result.error = str(e)
                result.generation_time = time.time() - start_time
                logger.error(f"Batch generation failed for index {index}: {e}")
                
                if progress_callback:
                    progress_callback(index + 1, len(descriptions), f"Failed: {description[:50]}")
            
            return result
        
        # Execute in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_index = {
                executor.submit(generate_single, i, desc): i 
                for i, desc in enumerate(descriptions)
            }
            
            for future in as_completed(future_to_index):
                result = future.result()
                results[result.index] = result
        
        return results

class PerformanceOptimizedEngine:
    """Enhanced GenerativeEngine with performance optimizations"""
    
    def __init__(self,
                 base_engine,
                 enable_caching: bool = True,
                 cache_config: Optional[Dict] = None,
                 enable_batch_processing: bool = True,
                 batch_config: Optional[Dict] = None):
        
        self.base_engine = base_engine
        self.enable_caching = enable_caching
        self.enable_batch_processing = enable_batch_processing
        
        # Initialize cache
        if enable_caching:
            cache_config = cache_config or {}
            self.cache = SimilarityCache(**cache_config)
        else:
            self.cache = None
        
        # Initialize batch processor
        if enable_batch_processing:
            batch_config = batch_config or {}
            self.batch_processor = BatchProcessor(**batch_config)
        else:
            self.batch_processor = None
        
        # Performance metrics
        self.metrics = PerformanceMetrics()
        self._metrics_lock = threading.Lock()
        
        logger.info("PerformanceOptimizedEngine initialized")
    
    def _update_metrics(self, cache_hit: bool = False, generation_time: float = 0.0, error: bool = False):
        """Update performance metrics"""
        with self._metrics_lock:
            self.metrics.total_requests += 1
            
            if cache_hit:
                self.metrics.cache_hits += 1
            else:
                self.metrics.cache_misses += 1
                
            if error:
                self.metrics.errors += 1
            
            if generation_time > 0:
                # Update running average
                total_time = self.metrics.avg_generation_time * (self.metrics.total_requests - 1)
                self.metrics.avg_generation_time = (total_time + generation_time) / self.metrics.total_requests
                self.metrics.total_generation_time += generation_time
    
    def generate_simulation(self, description: str, **kwargs):
        """Generate simulation with caching and performance tracking"""
        start_time = time.time()
        
        try:
            # Try cache first
            if self.cache:
                cached_result = self.cache.get(description, **kwargs)
                if cached_result:
                    result, is_exact = cached_result
                    generation_time = time.time() - start_time
                    self._update_metrics(cache_hit=True, generation_time=generation_time)
                    
                    logger.info(f"Cache hit ({'exact' if is_exact else 'similar'}) for: {description[:50]}")
                    return result
            
            # Generate new simulation
            result = self.base_engine.generate_simulation(description, **kwargs)
            generation_time = time.time() - start_time
            
            # Cache the result
            if self.cache and result and not isinstance(result, dict) or result.get("success", False):
                self.cache.put(description, result, generation_time, **kwargs)
            
            self._update_metrics(cache_hit=False, generation_time=generation_time)
            
            logger.info(f"Generated simulation in {generation_time:.2f}s: {description[:50]}")
            return result
            
        except Exception as e:
            generation_time = time.time() - start_time
            self._update_metrics(cache_hit=False, generation_time=generation_time, error=True)
            raise
    
    def generate_batch(self, 
                       descriptions: List[str],
                       progress_callback: Optional[Callable[[int, int, str], None]] = None,
                       **kwargs) -> List[BatchResult]:
        """Generate multiple simulations in parallel"""
        
        if not self.batch_processor:
            raise RuntimeError("Batch processing not enabled")
        
        logger.info(f"Starting batch generation for {len(descriptions)} descriptions")
        
        def engine_factory():
            # Create engine instance for worker
            return PerformanceOptimizedEngine(
                base_engine=type(self.base_engine)(self.base_engine.llm_interface.config),
                enable_caching=False,  # Disable caching in workers to avoid conflicts
                enable_batch_processing=False
            )
        
        start_time = time.time()
        results = self.batch_processor.process_batch(
            descriptions, engine_factory, progress_callback, **kwargs
        )
        total_time = time.time() - start_time
        
        # Update metrics
        successful = sum(1 for r in results if r.success)
        failed = len(results) - successful
        
        logger.info(f"Batch generation completed: {successful}/{len(results)} successful in {total_time:.2f}s")
        
        return results
    
    async def generate_simulation_async(self, description: str, **kwargs):
        """Async version of generate_simulation"""
        loop = asyncio.get_event_loop()
        
        # Run in thread pool to avoid blocking
        result = await loop.run_in_executor(
            None, 
            lambda: self.generate_simulation(description, **kwargs)
        )
        
        return result
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report"""
        with self._metrics_lock:
            report = {
                "metrics": {
                    "total_requests": self.metrics.total_requests,
                    "cache_hit_rate": self.metrics.cache_hit_rate,
                    "avg_generation_time": self.metrics.avg_generation_time,
                    "total_generation_time": self.metrics.total_generation_time,
                    "error_rate": self.metrics.errors / self.metrics.total_requests if self.metrics.total_requests > 0 else 0,
                },
                "cache_stats": self.cache.get_stats() if self.cache else None,
                "recommendations": self._get_performance_recommendations()
            }
        
        return report
    
    def _get_performance_recommendations(self) -> List[str]:
        """Generate performance optimization recommendations"""
        recommendations = []
        
        if self.cache and self.metrics.cache_hit_rate < 0.3:
            recommendations.append("Low cache hit rate - consider increasing cache size or TTL")
        
        if self.metrics.avg_generation_time > 30:
            recommendations.append("High average generation time - consider using faster LLM models or reducing complexity")
        
        if self.metrics.error_rate > 0.1:
            recommendations.append("High error rate - review input validation and error handling")
        
        if not recommendations:
            recommendations.append("Performance looks good! No specific recommendations.")
        
        return recommendations
    
    def clear_cache(self):
        """Clear performance cache"""
        if self.cache:
            self.cache.clear()
    
    def reset_metrics(self):
        """Reset performance metrics"""
        with self._metrics_lock:
            self.metrics = PerformanceMetrics()

def performance_monitor(func):
    """Decorator to monitor function performance"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.debug(f"{func.__name__} completed in {execution_time:.2f}s")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.warning(f"{func.__name__} failed after {execution_time:.2f}s: {e}")
            raise
    return wrapper

# Convenience functions for easy integration
def create_performance_engine(base_engine, **config):
    """Create a performance-optimized engine with sensible defaults"""
    return PerformanceOptimizedEngine(
        base_engine=base_engine,
        enable_caching=True,
        cache_config={
            "max_size": config.get("cache_size", 1000),
            "ttl_hours": config.get("cache_ttl_hours", 24),
            "similarity_threshold": config.get("similarity_threshold", 0.8)
        },
        enable_batch_processing=True,
        batch_config={
            "max_workers": config.get("max_workers", 4),
            "max_concurrent_llm": config.get("max_concurrent_llm", 2)
        }
    )