"""Performance monitoring"""

import time
import psutil
import os
from contextlib import contextmanager
from typing import Optional
from app.monitoring.metrics import metrics


class PerformanceMonitor:
    """Monitor performance metrics"""
    
    @staticmethod
    @contextmanager
    def track_operation(operation_name: str, tags: Optional[dict] = None):
        """Context manager to track operation performance"""
        start_time = time.time()
        start_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024  # MB
        
        try:
            yield
        finally:
            duration_ms = (time.time() - start_time) * 1000
            end_memory = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024  # MB
            memory_delta = end_memory - start_memory
            
            metrics.record_timing(f"{operation_name}.duration", duration_ms, tags)
            metrics.set_gauge(f"{operation_name}.memory_delta_mb", memory_delta, tags)
            metrics.increment(f"{operation_name}.count", tags=tags)
    
    @staticmethod
    def get_system_metrics() -> dict:
        """Get current system metrics"""
        process = psutil.Process(os.getpid())
        
        return {
            "cpu_percent": process.cpu_percent(),
            "memory_mb": process.memory_info().rss / 1024 / 1024,
            "memory_percent": process.memory_percent(),
            "open_files": len(process.open_files()),
        }

