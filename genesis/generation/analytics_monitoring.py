"""
Analytics and Monitoring for Genesis Generative Engine

Comprehensive analytics, monitoring, A/B testing, and insights platform
for understanding usage patterns, performance, and continuous improvement.
"""

import time
import json
import hashlib
import threading
import statistics
from typing import Dict, List, Optional, Any, Tuple, Callable, Union
from dataclasses import dataclass, field, asdict
from collections import defaultdict, deque
from datetime import datetime, timedelta
import logging

try:
    import sqlite3
    SQLITE_AVAILABLE = True
except ImportError:
    SQLITE_AVAILABLE = False

try:
    import matplotlib.pyplot as plt
    import seaborn as sns
    PLOTTING_AVAILABLE = True
except ImportError:
    PLOTTING_AVAILABLE = False

import genesis as gs

logger = logging.getLogger(__name__)

@dataclass
class GenerationEvent:
    """Single generation event for analytics"""
    event_id: str
    timestamp: float
    user_id: Optional[str]
    session_id: str
    description: str
    description_hash: str
    success: bool
    generation_time: float
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    cache_hit: bool = False
    physics_types: List[str] = field(default_factory=list)
    entity_count: int = 0
    complexity_score: float = 0.0
    user_satisfaction: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class PerformanceMetrics:
    """Performance metrics aggregation"""
    total_generations: int = 0
    successful_generations: int = 0
    failed_generations: int = 0
    avg_generation_time: float = 0.0
    median_generation_time: float = 0.0
    p95_generation_time: float = 0.0
    cache_hit_rate: float = 0.0
    error_rate: float = 0.0
    unique_users: int = 0
    unique_sessions: int = 0
    
    @property
    def success_rate(self) -> float:
        return self.successful_generations / self.total_generations if self.total_generations > 0 else 0.0

@dataclass
class UsageStats:
    """Usage statistics aggregation"""
    daily_active_users: int = 0
    weekly_active_users: int = 0
    monthly_active_users: int = 0
    avg_generations_per_user: float = 0.0
    avg_session_duration: float = 0.0
    popular_descriptions: List[Tuple[str, int]] = field(default_factory=list)
    popular_physics_types: List[Tuple[str, int]] = field(default_factory=list)
    peak_usage_hours: List[int] = field(default_factory=list)

@dataclass
class QualityMetrics:
    """Quality and satisfaction metrics"""
    avg_user_satisfaction: float = 0.0
    satisfaction_distribution: Dict[int, int] = field(default_factory=dict)
    avg_complexity_score: float = 0.0
    physics_accuracy_score: float = 0.0
    code_quality_score: float = 0.0
    user_retention_rate: float = 0.0

class EventCollector:
    """Collects and stores analytics events"""
    
    def __init__(self, db_path: Optional[str] = None, max_memory_events: int = 10000):
        self.db_path = db_path
        self.max_memory_events = max_memory_events
        self.memory_events = deque(maxlen=max_memory_events)
        self.lock = threading.RLock()
        
        # Initialize database if path provided
        if db_path and SQLITE_AVAILABLE:
            self._init_database()
        elif db_path and not SQLITE_AVAILABLE:
            logger.warning("SQLite not available - using in-memory storage only")
    
    def _init_database(self):
        """Initialize SQLite database for persistent storage"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create events table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS generation_events (
                    event_id TEXT PRIMARY KEY,
                    timestamp REAL,
                    user_id TEXT,
                    session_id TEXT,
                    description TEXT,
                    description_hash TEXT,
                    success BOOLEAN,
                    generation_time REAL,
                    error_type TEXT,
                    error_message TEXT,
                    cache_hit BOOLEAN,
                    physics_types TEXT,
                    entity_count INTEGER,
                    complexity_score REAL,
                    user_satisfaction REAL,
                    metadata TEXT
                )
            ''')
            
            # Create indexes
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON generation_events(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_user_id ON generation_events(user_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_session_id ON generation_events(session_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_success ON generation_events(success)')
            
            conn.commit()
            conn.close()
            
            logger.info(f"Analytics database initialized: {self.db_path}")
            
        except Exception as e:
            logger.error(f"Failed to initialize analytics database: {e}")
    
    def record_event(self, event: GenerationEvent):
        """Record a generation event"""
        with self.lock:
            # Add to memory storage
            self.memory_events.append(event)
            
            # Add to persistent storage if available
            if self.db_path and SQLITE_AVAILABLE:
                self._store_event_to_db(event)
    
    def _store_event_to_db(self, event: GenerationEvent):
        """Store event to SQLite database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO generation_events 
                (event_id, timestamp, user_id, session_id, description, description_hash,
                 success, generation_time, error_type, error_message, cache_hit,
                 physics_types, entity_count, complexity_score, user_satisfaction, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                event.event_id,
                event.timestamp,
                event.user_id,
                event.session_id,
                event.description,
                event.description_hash,
                event.success,
                event.generation_time,
                event.error_type,
                event.error_message,
                event.cache_hit,
                json.dumps(event.physics_types),
                event.entity_count,
                event.complexity_score,
                event.user_satisfaction,
                json.dumps(event.metadata)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to store event to database: {e}")
    
    def get_events(self, 
                   start_time: Optional[float] = None,
                   end_time: Optional[float] = None,
                   user_id: Optional[str] = None,
                   success_only: Optional[bool] = None,
                   limit: Optional[int] = None) -> List[GenerationEvent]:
        """Retrieve events with filtering"""
        
        with self.lock:
            # Try database first
            if self.db_path and SQLITE_AVAILABLE:
                return self._get_events_from_db(start_time, end_time, user_id, success_only, limit)
            else:
                # Use memory storage
                events = list(self.memory_events)
                
                # Apply filters
                if start_time:
                    events = [e for e in events if e.timestamp >= start_time]
                if end_time:
                    events = [e for e in events if e.timestamp <= end_time]
                if user_id:
                    events = [e for e in events if e.user_id == user_id]
                if success_only is not None:
                    events = [e for e in events if e.success == success_only]
                
                # Apply limit
                if limit:
                    events = events[-limit:]
                
                return events
    
    def _get_events_from_db(self, 
                           start_time: Optional[float],
                           end_time: Optional[float],
                           user_id: Optional[str],
                           success_only: Optional[bool],
                           limit: Optional[int]) -> List[GenerationEvent]:
        """Retrieve events from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build query
            query = "SELECT * FROM generation_events WHERE 1=1"
            params = []
            
            if start_time:
                query += " AND timestamp >= ?"
                params.append(start_time)
            if end_time:
                query += " AND timestamp <= ?"
                params.append(end_time)
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            if success_only is not None:
                query += " AND success = ?"
                params.append(success_only)
            
            query += " ORDER BY timestamp DESC"
            
            if limit:
                query += " LIMIT ?"
                params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            # Convert to GenerationEvent objects
            events = []
            for row in rows:
                event = GenerationEvent(
                    event_id=row[0],
                    timestamp=row[1],
                    user_id=row[2],
                    session_id=row[3],
                    description=row[4],
                    description_hash=row[5],
                    success=bool(row[6]),
                    generation_time=row[7],
                    error_type=row[8],
                    error_message=row[9],
                    cache_hit=bool(row[10]),
                    physics_types=json.loads(row[11]) if row[11] else [],
                    entity_count=row[12] or 0,
                    complexity_score=row[13] or 0.0,
                    user_satisfaction=row[14],
                    metadata=json.loads(row[15]) if row[15] else {}
                )
                events.append(event)
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to retrieve events from database: {e}")
            return []

class AnalyticsDashboard:
    """Main analytics dashboard for generation insights"""
    
    def __init__(self, event_collector: EventCollector):
        self.collector = event_collector
        self.cache = {}
        self.cache_ttl = 300  # 5 minutes
        self.cache_timestamps = {}
    
    def _get_cached_or_compute(self, key: str, compute_func: Callable) -> Any:
        """Get cached result or compute and cache"""
        current_time = time.time()
        
        # Check if cache is valid
        if (key in self.cache and 
            key in self.cache_timestamps and 
            current_time - self.cache_timestamps[key] < self.cache_ttl):
            return self.cache[key]
        
        # Compute and cache
        result = compute_func()
        self.cache[key] = result
        self.cache_timestamps[key] = current_time
        
        return result
    
    def get_performance_metrics(self, 
                               timeframe_hours: int = 24) -> PerformanceMetrics:
        """Get performance metrics for specified timeframe"""
        
        def compute():
            start_time = time.time() - (timeframe_hours * 3600)
            events = self.collector.get_events(start_time=start_time)
            
            if not events:
                return PerformanceMetrics()
            
            # Calculate metrics
            total = len(events)
            successful = sum(1 for e in events if e.success)
            failed = total - successful
            
            generation_times = [e.generation_time for e in events if e.generation_time > 0]
            avg_time = statistics.mean(generation_times) if generation_times else 0.0
            median_time = statistics.median(generation_times) if generation_times else 0.0
            
            # Calculate 95th percentile
            p95_time = 0.0
            if generation_times:
                sorted_times = sorted(generation_times)
                p95_index = int(0.95 * len(sorted_times))
                p95_time = sorted_times[p95_index] if p95_index < len(sorted_times) else sorted_times[-1]
            
            cache_hits = sum(1 for e in events if e.cache_hit)
            cache_hit_rate = cache_hits / total if total > 0 else 0.0
            
            unique_users = len(set(e.user_id for e in events if e.user_id))
            unique_sessions = len(set(e.session_id for e in events))
            
            return PerformanceMetrics(
                total_generations=total,
                successful_generations=successful,
                failed_generations=failed,
                avg_generation_time=avg_time,
                median_generation_time=median_time,
                p95_generation_time=p95_time,
                cache_hit_rate=cache_hit_rate,
                error_rate=failed / total if total > 0 else 0.0,
                unique_users=unique_users,
                unique_sessions=unique_sessions
            )
        
        return self._get_cached_or_compute(f"perf_metrics_{timeframe_hours}", compute)
    
    def get_usage_stats(self, timeframe_days: int = 7) -> UsageStats:
        """Get usage statistics for specified timeframe"""
        
        def compute():
            start_time = time.time() - (timeframe_days * 24 * 3600)
            events = self.collector.get_events(start_time=start_time)
            
            if not events:
                return UsageStats()
            
            # Calculate daily, weekly, monthly active users
            now = time.time()
            day_ago = now - (24 * 3600)
            week_ago = now - (7 * 24 * 3600)
            month_ago = now - (30 * 24 * 3600)
            
            dau = len(set(e.user_id for e in events if e.user_id and e.timestamp >= day_ago))
            wau = len(set(e.user_id for e in events if e.user_id and e.timestamp >= week_ago))
            mau = len(set(e.user_id for e in events if e.user_id and e.timestamp >= month_ago))
            
            # Calculate average generations per user
            user_generation_counts = defaultdict(int)
            for event in events:
                if event.user_id:
                    user_generation_counts[event.user_id] += 1
            
            avg_gens_per_user = (statistics.mean(user_generation_counts.values()) 
                                if user_generation_counts else 0.0)
            
            # Calculate session durations
            session_durations = self._calculate_session_durations(events)
            avg_session_duration = statistics.mean(session_durations) if session_durations else 0.0
            
            # Popular descriptions (top 10)
            description_counts = defaultdict(int)
            for event in events:
                # Use first 50 chars as key to group similar descriptions
                key = event.description[:50]
                description_counts[key] += 1
            
            popular_descriptions = sorted(description_counts.items(), 
                                        key=lambda x: x[1], reverse=True)[:10]
            
            # Popular physics types
            physics_counts = defaultdict(int)
            for event in events:
                for physics_type in event.physics_types:
                    physics_counts[physics_type] += 1
            
            popular_physics = sorted(physics_counts.items(), 
                                   key=lambda x: x[1], reverse=True)[:10]
            
            # Peak usage hours
            hour_counts = defaultdict(int)
            for event in events:
                hour = datetime.fromtimestamp(event.timestamp).hour
                hour_counts[hour] += 1
            
            peak_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            peak_hours = [hour for hour, _ in peak_hours]
            
            return UsageStats(
                daily_active_users=dau,
                weekly_active_users=wau,
                monthly_active_users=mau,
                avg_generations_per_user=avg_gens_per_user,
                avg_session_duration=avg_session_duration,
                popular_descriptions=popular_descriptions,
                popular_physics_types=popular_physics,
                peak_usage_hours=peak_hours
            )
        
        return self._get_cached_or_compute(f"usage_stats_{timeframe_days}", compute)
    
    def get_quality_metrics(self, timeframe_hours: int = 24) -> QualityMetrics:
        """Get quality and satisfaction metrics"""
        
        def compute():
            start_time = time.time() - (timeframe_hours * 3600)
            events = self.collector.get_events(start_time=start_time)
            
            if not events:
                return QualityMetrics()
            
            # User satisfaction metrics
            satisfaction_scores = [e.user_satisfaction for e in events 
                                 if e.user_satisfaction is not None]
            
            avg_satisfaction = statistics.mean(satisfaction_scores) if satisfaction_scores else 0.0
            
            # Satisfaction distribution
            satisfaction_dist = defaultdict(int)
            for score in satisfaction_scores:
                satisfaction_dist[int(score)] += 1
            
            # Complexity scores
            complexity_scores = [e.complexity_score for e in events if e.complexity_score > 0]
            avg_complexity = statistics.mean(complexity_scores) if complexity_scores else 0.0
            
            # Calculate physics accuracy (based on success rate for physics-heavy simulations)
            physics_events = [e for e in events if e.physics_types]
            physics_success_rate = (sum(1 for e in physics_events if e.success) / len(physics_events) 
                                  if physics_events else 0.0)
            
            # Code quality score (based on generation time and error rates)
            successful_events = [e for e in events if e.success]
            avg_gen_time = statistics.mean([e.generation_time for e in successful_events]) if successful_events else 0.0
            
            # Lower generation time = higher quality (normalized to 0-1)
            code_quality = max(0, 1 - (avg_gen_time / 60))  # Assume 60s is poor quality
            
            # User retention (users who generated more than once)
            user_counts = defaultdict(int)
            for event in events:
                if event.user_id:
                    user_counts[event.user_id] += 1
            
            returning_users = sum(1 for count in user_counts.values() if count > 1)
            retention_rate = returning_users / len(user_counts) if user_counts else 0.0
            
            return QualityMetrics(
                avg_user_satisfaction=avg_satisfaction,
                satisfaction_distribution=dict(satisfaction_dist),
                avg_complexity_score=avg_complexity,
                physics_accuracy_score=physics_success_rate,
                code_quality_score=code_quality,
                user_retention_rate=retention_rate
            )
        
        return self._get_cached_or_compute(f"quality_metrics_{timeframe_hours}", compute)
    
    def _calculate_session_durations(self, events: List[GenerationEvent]) -> List[float]:
        """Calculate session durations from events"""
        session_events = defaultdict(list)
        
        # Group events by session
        for event in events:
            session_events[event.session_id].append(event)
        
        durations = []
        for session_id, session_event_list in session_events.items():
            if len(session_event_list) > 1:
                # Sort by timestamp
                session_event_list.sort(key=lambda x: x.timestamp)
                duration = session_event_list[-1].timestamp - session_event_list[0].timestamp
                durations.append(duration)
        
        return durations
    
    def get_error_analysis(self, timeframe_hours: int = 24) -> Dict[str, Any]:
        """Get detailed error analysis"""
        start_time = time.time() - (timeframe_hours * 3600)
        events = self.collector.get_events(start_time=start_time, success_only=False)
        
        failed_events = [e for e in events if not e.success]
        
        if not failed_events:
            return {"total_errors": 0, "error_types": {}, "error_trends": []}
        
        # Error type distribution
        error_types = defaultdict(int)
        for event in failed_events:
            error_type = event.error_type or "unknown"
            error_types[error_type] += 1
        
        # Error trends over time (hourly buckets)
        error_trends = []
        for hour_offset in range(timeframe_hours):
            hour_start = start_time + (hour_offset * 3600)
            hour_end = hour_start + 3600
            
            hour_errors = sum(1 for e in failed_events 
                            if hour_start <= e.timestamp < hour_end)
            
            error_trends.append({
                "hour": hour_offset,
                "errors": hour_errors,
                "timestamp": hour_start
            })
        
        return {
            "total_errors": len(failed_events),
            "error_rate": len(failed_events) / len(events) if events else 0,
            "error_types": dict(error_types),
            "error_trends": error_trends,
            "most_common_error": max(error_types.items(), key=lambda x: x[1])[0] if error_types else None
        }
    
    def generate_insights(self) -> List[str]:
        """Generate actionable insights from analytics data"""
        insights = []
        
        # Get recent metrics
        perf = self.get_performance_metrics(24)
        usage = self.get_usage_stats(7)
        quality = self.get_quality_metrics(24)
        
        # Performance insights
        if perf.error_rate > 0.1:
            insights.append(f"High error rate ({perf.error_rate:.1%}). Review error patterns and improve input validation.")
        
        if perf.avg_generation_time > 30:
            insights.append(f"Slow average generation time ({perf.avg_generation_time:.1f}s). Consider optimizing LLM calls or enabling caching.")
        
        if perf.cache_hit_rate < 0.3:
            insights.append(f"Low cache hit rate ({perf.cache_hit_rate:.1%}). Increase cache size or TTL.")
        
        # Usage insights
        if usage.avg_generations_per_user < 2:
            insights.append("Low user engagement. Consider improving onboarding or adding examples.")
        
        if quality.user_retention_rate < 0.5:
            insights.append(f"Low user retention ({quality.user_retention_rate:.1%}). Improve first-time user experience.")
        
        # Quality insights
        if quality.avg_user_satisfaction < 3.5:
            insights.append(f"Low user satisfaction ({quality.avg_user_satisfaction:.1f}/5). Focus on generation quality improvements.")
        
        if not insights:
            insights.append("System performing well! No critical issues detected.")
        
        return insights
    
    def export_report(self, format: str = "json") -> Union[str, Dict]:
        """Export comprehensive analytics report"""
        report = {
            "timestamp": time.time(),
            "performance_metrics": asdict(self.get_performance_metrics()),
            "usage_stats": asdict(self.get_usage_stats()),
            "quality_metrics": asdict(self.get_quality_metrics()),
            "error_analysis": self.get_error_analysis(),
            "insights": self.generate_insights()
        }
        
        if format == "json":
            return json.dumps(report, indent=2)
        else:
            return report

class ABTesting:
    """A/B testing framework for continuous improvement"""
    
    def __init__(self, event_collector: EventCollector):
        self.collector = event_collector
        self.experiments = {}
        self.user_assignments = {}  # user_id -> experiment_variant mapping
    
    def create_experiment(self, 
                         name: str,
                         variants: List[str],
                         traffic_split: Optional[List[float]] = None,
                         metric: str = "user_satisfaction") -> bool:
        """Create new A/B test experiment"""
        
        if len(variants) < 2:
            raise ValueError("Experiment must have at least 2 variants")
        
        # Default to equal traffic split
        if not traffic_split:
            traffic_split = [1.0 / len(variants)] * len(variants)
        
        if len(traffic_split) != len(variants):
            raise ValueError("Traffic split must match number of variants")
        
        if abs(sum(traffic_split) - 1.0) > 0.001:
            raise ValueError("Traffic split must sum to 1.0")
        
        self.experiments[name] = {
            "variants": variants,
            "traffic_split": traffic_split,
            "metric": metric,
            "start_time": time.time(),
            "active": True,
            "results": defaultdict(list)  # variant -> list of metric values
        }
        
        logger.info(f"Created A/B test experiment: {name} with variants {variants}")
        return True
    
    def assign_user_to_variant(self, experiment_name: str, user_id: str) -> str:
        """Assign user to experiment variant"""
        
        if experiment_name not in self.experiments:
            raise ValueError(f"Experiment {experiment_name} not found")
        
        experiment = self.experiments[experiment_name]
        if not experiment["active"]:
            # Return first variant for inactive experiments
            return experiment["variants"][0]
        
        # Check if user already assigned
        assignment_key = f"{experiment_name}:{user_id}"
        if assignment_key in self.user_assignments:
            return self.user_assignments[assignment_key]
        
        # Assign based on user hash and traffic split
        user_hash = int(hashlib.md5(f"{experiment_name}:{user_id}".encode()).hexdigest(), 16)
        user_bucket = (user_hash % 1000) / 1000.0  # 0.0 to 1.0
        
        cumulative_split = 0.0
        for i, (variant, split) in enumerate(zip(experiment["variants"], experiment["traffic_split"])):
            cumulative_split += split
            if user_bucket <= cumulative_split:
                self.user_assignments[assignment_key] = variant
                return variant
        
        # Fallback to last variant
        variant = experiment["variants"][-1]
        self.user_assignments[assignment_key] = variant
        return variant
    
    def record_experiment_result(self, 
                                experiment_name: str, 
                                user_id: str, 
                                metric_value: float):
        """Record experiment result for analysis"""
        
        if experiment_name not in self.experiments:
            return
        
        assignment_key = f"{experiment_name}:{user_id}"
        if assignment_key not in self.user_assignments:
            return
        
        variant = self.user_assignments[assignment_key]
        self.experiments[experiment_name]["results"][variant].append(metric_value)
    
    def get_experiment_results(self, experiment_name: str) -> Dict[str, Any]:
        """Get experiment results with statistical analysis"""
        
        if experiment_name not in self.experiments:
            return {"error": "Experiment not found"}
        
        experiment = self.experiments[experiment_name]
        results = experiment["results"]
        
        # Calculate statistics for each variant
        variant_stats = {}
        for variant in experiment["variants"]:
            values = results.get(variant, [])
            
            if values:
                variant_stats[variant] = {
                    "count": len(values),
                    "mean": statistics.mean(values),
                    "median": statistics.median(values),
                    "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
                    "min": min(values),
                    "max": max(values)
                }
            else:
                variant_stats[variant] = {
                    "count": 0,
                    "mean": 0.0,
                    "median": 0.0,
                    "std_dev": 0.0,
                    "min": 0.0,
                    "max": 0.0
                }
        
        # Determine winner (highest mean)
        winner = max(variant_stats.keys(), 
                    key=lambda v: variant_stats[v]["mean"]) if variant_stats else None
        
        # Calculate statistical significance (simplified)
        significance = self._calculate_significance(variant_stats)
        
        return {
            "experiment": experiment_name,
            "variants": experiment["variants"],
            "metric": experiment["metric"],
            "variant_stats": variant_stats,
            "winner": winner,
            "statistical_significance": significance,
            "recommendation": self._get_experiment_recommendation(variant_stats, significance)
        }
    
    def _calculate_significance(self, variant_stats: Dict) -> float:
        """Calculate statistical significance (simplified t-test)"""
        # This is a simplified implementation
        # In production, you'd want proper statistical testing
        
        variants = list(variant_stats.keys())
        if len(variants) != 2:
            return 0.0  # Only works for 2-variant tests
        
        stats_a = variant_stats[variants[0]]
        stats_b = variant_stats[variants[1]]
        
        if stats_a["count"] < 30 or stats_b["count"] < 30:
            return 0.0  # Need sufficient sample size
        
        # Simple significance calculation
        mean_diff = abs(stats_a["mean"] - stats_b["mean"])
        pooled_std = (stats_a["std_dev"] + stats_b["std_dev"]) / 2
        
        if pooled_std == 0:
            return 1.0 if mean_diff > 0 else 0.0
        
        # Rough approximation of statistical significance
        effect_size = mean_diff / pooled_std
        
        if effect_size > 0.8:
            return 0.95  # Strong significance
        elif effect_size > 0.5:
            return 0.80  # Moderate significance
        elif effect_size > 0.2:
            return 0.60  # Weak significance
        else:
            return 0.40  # No significance
    
    def _get_experiment_recommendation(self, 
                                     variant_stats: Dict, 
                                     significance: float) -> str:
        """Get recommendation based on experiment results"""
        
        if significance < 0.80:
            return "Continue experiment - not statistically significant yet"
        
        # Find best performing variant
        best_variant = max(variant_stats.keys(), 
                          key=lambda v: variant_stats[v]["mean"])
        
        best_mean = variant_stats[best_variant]["mean"]
        
        if significance >= 0.95:
            return f"Strong winner: {best_variant} (mean: {best_mean:.2f}) - implement immediately"
        elif significance >= 0.90:
            return f"Clear winner: {best_variant} (mean: {best_mean:.2f}) - safe to implement"
        else:
            return f"Likely winner: {best_variant} (mean: {best_mean:.2f}) - consider implementing with monitoring"

class AnalyticsReporter:
    """Generates formatted reports and visualizations"""
    
    def __init__(self, dashboard: AnalyticsDashboard):
        self.dashboard = dashboard
    
    def generate_daily_report(self) -> str:
        """Generate daily analytics report"""
        perf = self.dashboard.get_performance_metrics(24)
        usage = self.dashboard.get_usage_stats(1)
        quality = self.dashboard.get_quality_metrics(24)
        insights = self.dashboard.generate_insights()
        
        report = f"""
# Daily Analytics Report - {datetime.now().strftime('%Y-%m-%d')}

## Performance Metrics (Last 24 Hours)
- Total Generations: {perf.total_generations}
- Success Rate: {perf.success_rate:.1%}
- Average Generation Time: {perf.avg_generation_time:.1f}s
- Cache Hit Rate: {perf.cache_hit_rate:.1%}
- Unique Users: {perf.unique_users}

## Usage Statistics
- Daily Active Users: {usage.daily_active_users}
- Average Generations per User: {usage.avg_generations_per_user:.1f}
- Average Session Duration: {usage.avg_session_duration/60:.1f} minutes

## Quality Metrics
- User Satisfaction: {quality.avg_user_satisfaction:.1f}/5.0
- Physics Accuracy: {quality.physics_accuracy_score:.1%}
- User Retention: {quality.user_retention_rate:.1%}

## Key Insights
"""
        for insight in insights:
            report += f"- {insight}\n"
        
        return report
    
    def create_performance_chart(self, hours: int = 24) -> Optional[str]:
        """Create performance visualization chart"""
        if not PLOTTING_AVAILABLE:
            return None
        
        # Get hourly performance data
        end_time = time.time()
        start_time = end_time - (hours * 3600)
        
        hourly_data = []
        for hour in range(hours):
            hour_start = start_time + (hour * 3600)
            hour_end = hour_start + 3600
            
            events = self.dashboard.collector.get_events(
                start_time=hour_start,
                end_time=hour_end
            )
            
            total = len(events)
            successful = sum(1 for e in events if e.success)
            avg_time = statistics.mean([e.generation_time for e in events]) if events else 0
            
            hourly_data.append({
                "hour": hour,
                "total": total,
                "success_rate": successful / total if total > 0 else 0,
                "avg_time": avg_time
            })
        
        # Create chart
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
        
        hours_list = [d["hour"] for d in hourly_data]
        success_rates = [d["success_rate"] for d in hourly_data]
        avg_times = [d["avg_time"] for d in hourly_data]
        
        # Success rate chart
        ax1.plot(hours_list, success_rates, marker='o', color='green')
        ax1.set_title('Success Rate Over Time')
        ax1.set_ylabel('Success Rate')
        ax1.set_ylim(0, 1)
        ax1.grid(True)
        
        # Average time chart
        ax2.plot(hours_list, avg_times, marker='o', color='blue')
        ax2.set_title('Average Generation Time Over Time')
        ax2.set_xlabel('Hours Ago')
        ax2.set_ylabel('Time (seconds)')
        ax2.grid(True)
        
        plt.tight_layout()
        
        # Save chart
        chart_path = f"/tmp/performance_chart_{int(time.time())}.png"
        plt.savefig(chart_path)
        plt.close()
        
        return chart_path

# Factory functions
def create_analytics_system(db_path: Optional[str] = None):
    """Create complete analytics system"""
    collector = EventCollector(db_path)
    dashboard = AnalyticsDashboard(collector)
    ab_testing = ABTesting(collector)
    reporter = AnalyticsReporter(dashboard)
    
    return {
        "collector": collector,
        "dashboard": dashboard,
        "ab_testing": ab_testing,
        "reporter": reporter
    }

def create_generation_event(description: str, 
                           success: bool,
                           generation_time: float,
                           user_id: Optional[str] = None,
                           session_id: Optional[str] = None,
                           **kwargs) -> GenerationEvent:
    """Create analytics event for generation"""
    
    event_id = hashlib.sha256(f"{time.time()}:{description}".encode()).hexdigest()[:16]
    description_hash = hashlib.md5(description.encode()).hexdigest()[:16]
    
    return GenerationEvent(
        event_id=event_id,
        timestamp=time.time(),
        user_id=user_id,
        session_id=session_id or event_id,
        description=description,
        description_hash=description_hash,
        success=success,
        generation_time=generation_time,
        **kwargs
    )