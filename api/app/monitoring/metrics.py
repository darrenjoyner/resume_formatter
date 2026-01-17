"""Metrics collection for observability"""

from typing import Dict, Any
from datetime import datetime
from collections import defaultdict
import json
from pathlib import Path

from app.config import settings


class MetricsCollector:
    """Collect performance and operational metrics"""
    
    def __init__(self):
        self.counters = defaultdict(int)
        self.timers = defaultdict(list)
        self.gauges = defaultdict(float)
        self.metrics_file = Path(settings.storage_path) / "metrics.json"
    
    def increment(self, metric_name: str, value: int = 1, tags: Dict[str, str] = None):
        """Increment a counter metric"""
        key = self._build_key(metric_name, tags)
        self.counters[key] += value
    
    def record_timing(self, metric_name: str, duration_ms: float, tags: Dict[str, str] = None):
        """Record a timing metric"""
        key = self._build_key(metric_name, tags)
        self.timers[key].append(duration_ms)
    
    def set_gauge(self, metric_name: str, value: float, tags: Dict[str, str] = None):
        """Set a gauge metric"""
        key = self._build_key(metric_name, tags)
        self.gauges[key] = value
    
    def _build_key(self, metric_name: str, tags: Dict[str, str] = None) -> str:
        """Build metric key with tags"""
        if tags:
            tag_str = ",".join(f"{k}={v}" for k, v in sorted(tags.items()))
            return f"{metric_name}[{tag_str}]"
        return metric_name
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get all metrics as dictionary"""
        return {
            "counters": dict(self.counters),
            "timers": {k: self._calculate_timer_stats(v) for k, v in self.timers.items()},
            "gauges": dict(self.gauges),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _calculate_timer_stats(self, values: list) -> Dict[str, float]:
        """Calculate statistics for timer values"""
        if not values:
            return {}
        
        sorted_values = sorted(values)
        count = len(values)
        
        return {
            "count": count,
            "min": sorted_values[0],
            "max": sorted_values[-1],
            "avg": sum(values) / count,
            "p50": sorted_values[count // 2] if count > 0 else 0,
            "p95": sorted_values[int(count * 0.95)] if count > 1 else sorted_values[0],
            "p99": sorted_values[int(count * 0.99)] if count > 1 else sorted_values[0],
        }
    
    def export_metrics(self):
        """Export metrics to file"""
        metrics = self.get_metrics()
        with open(self.metrics_file, 'w') as f:
            json.dump(metrics, f, indent=2)
    
    def reset(self):
        """Reset all metrics"""
        self.counters.clear()
        self.timers.clear()
        self.gauges.clear()


# Global metrics collector instance
metrics = MetricsCollector()

