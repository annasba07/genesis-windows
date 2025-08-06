"""
Resource Manager for Genesis Generative Engine

Handles resource tracking, cleanup, and monitoring to prevent resource leaks
and ensure proper cleanup of temporary files, processes, and memory.
"""

import os
import gc
import time
import tempfile
import threading
import weakref
import psutil
from typing import Dict, List, Set, Optional, Any, Union
from contextlib import contextmanager
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class ResourceLeak(Exception):
    """Raised when a resource leak is detected"""
    pass

class ResourceExhaustion(Exception):
    """Raised when system resources are exhausted"""
    pass

class ResourceTracker:
    """Tracks various types of resources during generation"""
    
    def __init__(self):
        self.temp_files: Set[str] = set()
        self.temp_directories: Set[str] = set()
        self.processes: Set[int] = set()
        self.scene_objects: Set[weakref.ref] = set()
        self.memory_snapshots: List[Dict[str, Any]] = []
        self.creation_time = time.time()
        self.lock = threading.Lock()
    
    def track_temp_file(self, file_path: str):
        """Track a temporary file for cleanup"""
        with self.lock:
            self.temp_files.add(os.path.abspath(file_path))
    
    def track_temp_directory(self, dir_path: str):
        """Track a temporary directory for cleanup"""
        with self.lock:
            self.temp_directories.add(os.path.abspath(dir_path))
    
    def track_process(self, pid: int):
        """Track a process for cleanup"""
        with self.lock:
            self.processes.add(pid)
    
    def track_scene_object(self, scene_obj):
        """Track a scene object using weak reference"""
        with self.lock:
            # Clean up dead references first
            self.scene_objects = {ref for ref in self.scene_objects if ref() is not None}
            # Add new reference
            self.scene_objects.add(weakref.ref(scene_obj))
    
    def take_memory_snapshot(self, label: str = ""):
        """Take a memory usage snapshot"""
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            snapshot = {
                "timestamp": time.time(),
                "label": label,
                "rss_mb": memory_info.rss / 1024 / 1024,
                "vms_mb": memory_info.vms / 1024 / 1024,
                "percent": process.memory_percent(),
                "available_mb": psutil.virtual_memory().available / 1024 / 1024
            }
            self.memory_snapshots.append(snapshot)
            return snapshot
        except Exception as e:
            logger.debug(f"Could not take memory snapshot: {e}")
            return None
    
    def cleanup_all(self):
        """Clean up all tracked resources"""
        cleanup_summary = {
            "temp_files_removed": 0,
            "temp_dirs_removed": 0,
            "processes_terminated": 0,
            "errors": []
        }
        
        with self.lock:
            # Clean up temporary files
            for file_path in self.temp_files.copy():
                try:
                    if os.path.exists(file_path):
                        os.unlink(file_path)
                        cleanup_summary["temp_files_removed"] += 1
                    self.temp_files.discard(file_path)
                except Exception as e:
                    cleanup_summary["errors"].append(f"Failed to remove file {file_path}: {e}")
            
            # Clean up temporary directories
            for dir_path in self.temp_directories.copy():
                try:
                    if os.path.exists(dir_path):
                        import shutil
                        shutil.rmtree(dir_path)
                        cleanup_summary["temp_dirs_removed"] += 1
                    self.temp_directories.discard(dir_path)
                except Exception as e:
                    cleanup_summary["errors"].append(f"Failed to remove directory {dir_path}: {e}")
            
            # Terminate processes
            for pid in self.processes.copy():
                try:
                    process = psutil.Process(pid)
                    if process.is_running():
                        process.terminate()
                        # Wait up to 5 seconds for graceful termination
                        try:
                            process.wait(timeout=5)
                        except psutil.TimeoutExpired:
                            process.kill()  # Force kill if needed
                        cleanup_summary["processes_terminated"] += 1
                    self.processes.discard(pid)
                except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                    # Process already gone or we don't have permission
                    self.processes.discard(pid)
                except Exception as e:
                    cleanup_summary["errors"].append(f"Failed to terminate process {pid}: {e}")
            
            # Clean up weak references (they clean themselves up automatically)
            self.scene_objects = {ref for ref in self.scene_objects if ref() is not None}
        
        return cleanup_summary
    
    def get_resource_summary(self) -> Dict[str, Any]:
        """Get summary of currently tracked resources"""
        with self.lock:
            # Clean up dead references
            self.scene_objects = {ref for ref in self.scene_objects if ref() is not None}
            
            return {
                "temp_files": len(self.temp_files),
                "temp_directories": len(self.temp_directories),
                "active_processes": len(self.processes),
                "scene_objects": len(self.scene_objects),
                "memory_snapshots": len(self.memory_snapshots),
                "age_seconds": time.time() - self.creation_time
            }

class ResourceManager:
    """Main resource manager for the generative engine"""
    
    def __init__(self, 
                 max_memory_mb: int = 2048,
                 max_temp_files: int = 100,
                 max_processes: int = 10,
                 cleanup_interval: int = 300):  # 5 minutes
        
        self.max_memory_mb = max_memory_mb
        self.max_temp_files = max_temp_files
        self.max_processes = max_processes
        self.cleanup_interval = cleanup_interval
        
        self.trackers: Dict[str, ResourceTracker] = {}
        self.global_tracker = ResourceTracker()
        self.cleanup_thread = None
        self.shutdown_event = threading.Event()
        self.lock = threading.Lock()
        
        # Start background cleanup thread
        self._start_cleanup_thread()
        
        logger.info(f"ResourceManager initialized with limits: {max_memory_mb}MB memory, "
                   f"{max_temp_files} temp files, {max_processes} processes")
    
    def create_tracker(self, session_id: str) -> ResourceTracker:
        """Create a new resource tracker for a generation session"""
        with self.lock:
            if session_id in self.trackers:
                logger.warning(f"Tracker for session {session_id} already exists, replacing")
                self.cleanup_tracker(session_id)
            
            tracker = ResourceTracker()
            self.trackers[session_id] = tracker
            tracker.take_memory_snapshot("session_start")
            return tracker
    
    def get_tracker(self, session_id: str) -> Optional[ResourceTracker]:
        """Get an existing resource tracker"""
        with self.lock:
            return self.trackers.get(session_id)
    
    def cleanup_tracker(self, session_id: str) -> Dict[str, Any]:
        """Clean up resources for a specific session"""
        with self.lock:
            tracker = self.trackers.get(session_id)
            if not tracker:
                return {"error": f"No tracker found for session {session_id}"}
            
            summary = tracker.cleanup_all()
            del self.trackers[session_id]
            
            logger.info(f"Cleaned up session {session_id}: {summary}")
            return summary
    
    @contextmanager
    def session(self, session_id: str):
        """Context manager for automatic resource tracking and cleanup"""
        tracker = self.create_tracker(session_id)
        try:
            yield tracker
        finally:
            self.cleanup_tracker(session_id)
    
    def check_resource_limits(self) -> Dict[str, Any]:
        """Check if resource limits are being approached or exceeded"""
        issues = []
        warnings = []
        
        try:
            # Check memory usage
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            if memory_mb > self.max_memory_mb:
                issues.append(f"Memory usage ({memory_mb:.1f}MB) exceeds limit ({self.max_memory_mb}MB)")
            elif memory_mb > self.max_memory_mb * 0.8:
                warnings.append(f"Memory usage ({memory_mb:.1f}MB) approaching limit ({self.max_memory_mb}MB)")
            
            # Check system memory
            system_memory = psutil.virtual_memory()
            if system_memory.percent > 90:
                issues.append(f"System memory usage is {system_memory.percent:.1f}%")
            elif system_memory.percent > 80:
                warnings.append(f"System memory usage is {system_memory.percent:.1f}%")
            
            # Check temporary files across all trackers
            total_temp_files = len(self.global_tracker.temp_files)
            with self.lock:
                for tracker in self.trackers.values():
                    total_temp_files += len(tracker.temp_files)
            
            if total_temp_files > self.max_temp_files:
                issues.append(f"Too many temporary files ({total_temp_files} > {self.max_temp_files})")
            elif total_temp_files > self.max_temp_files * 0.8:
                warnings.append(f"Temporary files approaching limit ({total_temp_files}/{self.max_temp_files})")
            
            # Check processes
            total_processes = len(self.global_tracker.processes)
            with self.lock:
                for tracker in self.trackers.values():
                    total_processes += len(tracker.processes)
            
            if total_processes > self.max_processes:
                issues.append(f"Too many processes ({total_processes} > {self.max_processes})")
            
        except Exception as e:
            issues.append(f"Error checking resource limits: {e}")
        
        return {
            "status": "critical" if issues else ("warning" if warnings else "ok"),
            "issues": issues,
            "warnings": warnings,
            "memory_mb": memory_mb if 'memory_mb' in locals() else 0,
            "temp_files": total_temp_files if 'total_temp_files' in locals() else 0,
            "processes": total_processes if 'total_processes' in locals() else 0
        }
    
    def force_cleanup(self) -> Dict[str, Any]:
        """Force cleanup of all resources"""
        logger.info("Forcing cleanup of all resources")
        
        summary = {
            "sessions_cleaned": 0,
            "total_temp_files": 0,
            "total_temp_dirs": 0,
            "total_processes": 0,
            "errors": []
        }
        
        # Clean up all session trackers
        with self.lock:
            session_ids = list(self.trackers.keys())
        
        for session_id in session_ids:
            try:
                cleanup_result = self.cleanup_tracker(session_id)
                summary["sessions_cleaned"] += 1
                summary["total_temp_files"] += cleanup_result.get("temp_files_removed", 0)
                summary["total_temp_dirs"] += cleanup_result.get("temp_dirs_removed", 0)
                summary["total_processes"] += cleanup_result.get("processes_terminated", 0)
                summary["errors"].extend(cleanup_result.get("errors", []))
            except Exception as e:
                summary["errors"].append(f"Failed to cleanup session {session_id}: {e}")
        
        # Clean up global tracker
        try:
            global_cleanup = self.global_tracker.cleanup_all()
            summary["total_temp_files"] += global_cleanup.get("temp_files_removed", 0)
            summary["total_temp_dirs"] += global_cleanup.get("temp_dirs_removed", 0)
            summary["total_processes"] += global_cleanup.get("processes_terminated", 0)
            summary["errors"].extend(global_cleanup.get("errors", []))
        except Exception as e:
            summary["errors"].append(f"Failed to cleanup global tracker: {e}")
        
        # Force garbage collection
        gc.collect()
        
        return summary
    
    def get_resource_report(self) -> Dict[str, Any]:
        """Get comprehensive resource usage report"""
        report = {
            "timestamp": time.time(),
            "active_sessions": len(self.trackers),
            "resource_limits": self.check_resource_limits(),
            "sessions": {},
            "global": self.global_tracker.get_resource_summary()
        }
        
        with self.lock:
            for session_id, tracker in self.trackers.items():
                report["sessions"][session_id] = tracker.get_resource_summary()
        
        return report
    
    def _start_cleanup_thread(self):
        """Start background cleanup thread"""
        def cleanup_worker():
            while not self.shutdown_event.wait(self.cleanup_interval):
                try:
                    self._periodic_cleanup()
                except Exception as e:
                    logger.error(f"Error in periodic cleanup: {e}")
        
        self.cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
        self.cleanup_thread.start()
    
    def _periodic_cleanup(self):
        """Perform periodic cleanup of old resources"""
        current_time = time.time()
        sessions_to_cleanup = []
        
        with self.lock:
            for session_id, tracker in self.trackers.items():
                # Clean up sessions older than 1 hour
                if current_time - tracker.creation_time > 3600:
                    sessions_to_cleanup.append(session_id)
        
        # Clean up old sessions
        for session_id in sessions_to_cleanup:
            try:
                self.cleanup_tracker(session_id)
                logger.info(f"Cleaned up expired session: {session_id}")
            except Exception as e:
                logger.error(f"Failed to cleanup expired session {session_id}: {e}")
        
        # Check resource limits and warn if needed
        limits_check = self.check_resource_limits()
        if limits_check["status"] != "ok":
            logger.warning(f"Resource limits check: {limits_check}")
    
    def shutdown(self):
        """Shutdown the resource manager and clean up all resources"""
        logger.info("Shutting down ResourceManager")
        
        # Stop cleanup thread
        self.shutdown_event.set()
        if self.cleanup_thread and self.cleanup_thread.is_alive():
            self.cleanup_thread.join(timeout=10)
        
        # Force cleanup of all resources
        summary = self.force_cleanup()
        logger.info(f"ResourceManager shutdown complete: {summary}")
        
        return summary

# Global resource manager instance
_global_resource_manager: Optional[ResourceManager] = None

def get_resource_manager() -> ResourceManager:
    """Get the global resource manager instance"""
    global _global_resource_manager
    if _global_resource_manager is None:
        _global_resource_manager = ResourceManager()
    return _global_resource_manager

def shutdown_resource_manager():
    """Shutdown the global resource manager"""
    global _global_resource_manager
    if _global_resource_manager is not None:
        summary = _global_resource_manager.shutdown()
        _global_resource_manager = None
        return summary
    return {"message": "No resource manager to shutdown"}