# metrics.py - Metrics collection for LLM operations
"""
Metrics collection for LLM operations including counters and latency tracking.
Provides structured metrics for observability and monitoring.
"""

import time
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


@dataclass
class LLMMetrics:
    """LLM operation metrics"""
    llm_calls_total: int = 0
    llm_errors_total: int = 0
    llm_latency_ms: float = 0.0
    intent_classifications_total: int = 0
    intent_fallback_total: int = 0
    chat_requests_total: int = 0
    chat_errors_total: int = 0


class MetricsCollector:
    """Metrics collector for LLM and chat operations"""
    
    def __init__(self):
        self.metrics = LLMMetrics()
        self._lock = None  # Could add threading.Lock() if needed for thread safety
    
    def increment_llm_calls(self, request_id: str, model: str, operation: str):
        """Increment LLM calls counter"""
        self.metrics.llm_calls_total += 1
        self._log_metric("llm_calls_total", {
            "request_id": request_id,
            "model": model,
            "operation": operation,
            "count": self.metrics.llm_calls_total
        })
    
    def increment_llm_errors(self, request_id: str, model: str, operation: str, error_type: str):
        """Increment LLM errors counter"""
        self.metrics.llm_errors_total += 1
        self._log_metric("llm_errors_total", {
            "request_id": request_id,
            "model": model,
            "operation": operation,
            "error_type": error_type,
            "count": self.metrics.llm_errors_total
        })
    
    def record_llm_latency(self, request_id: str, model: str, operation: str, latency_ms: float):
        """Record LLM operation latency"""
        # Update average latency (simple moving average)
        if self.metrics.llm_calls_total == 0:
            self.metrics.llm_latency_ms = latency_ms
        else:
            # Simple exponential moving average
            alpha = 0.1
            self.metrics.llm_latency_ms = (alpha * latency_ms) + ((1 - alpha) * self.metrics.llm_latency_ms)
        
        self._log_metric("llm_latency_ms", {
            "request_id": request_id,
            "model": model,
            "operation": operation,
            "latency_ms": latency_ms,
            "avg_latency_ms": self.metrics.llm_latency_ms
        })
    
    def increment_intent_classifications(self, request_id: str, method: str):
        """Increment intent classification counter"""
        self.metrics.intent_classifications_total += 1
        self._log_metric("intent_classifications_total", {
            "request_id": request_id,
            "method": method,  # "llm" or "fallback"
            "count": self.metrics.intent_classifications_total
        })
    
    def increment_intent_fallback(self, request_id: str):
        """Increment intent fallback counter"""
        self.metrics.intent_fallback_total += 1
        self._log_metric("intent_fallback_total", {
            "request_id": request_id,
            "count": self.metrics.intent_fallback_total
        })
    
    def increment_chat_requests(self, request_id: str, intent_category: str):
        """Increment chat requests counter"""
        self.metrics.chat_requests_total += 1
        self._log_metric("chat_requests_total", {
            "request_id": request_id,
            "intent_category": intent_category,
            "count": self.metrics.chat_requests_total
        })
    
    def increment_chat_errors(self, request_id: str, error_type: str):
        """Increment chat errors counter"""
        self.metrics.chat_errors_total += 1
        self._log_metric("chat_errors_total", {
            "request_id": request_id,
            "error_type": error_type,
            "count": self.metrics.chat_errors_total
        })
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics as dictionary"""
        return asdict(self.metrics)
    
    def reset_metrics(self):
        """Reset all metrics (useful for testing)"""
        self.metrics = LLMMetrics()
        logger.info("Metrics reset")
    
    def _log_metric(self, metric_name: str, data: Dict[str, Any]):
        """Log metric in structured JSON format"""
        log_data = {
            "metric": metric_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **data
        }
        logger.info(json.dumps(log_data))


class MetricsTimer:
    """Context manager for timing operations"""
    
    def __init__(self, metrics_collector: MetricsCollector, request_id: str, model: str, operation: str):
        self.metrics_collector = metrics_collector
        self.request_id = request_id
        self.model = model
        self.operation = operation
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            latency_ms = (time.time() - self.start_time) * 1000
            
            if exc_type is None:
                # Success
                self.metrics_collector.increment_llm_calls(
                    self.request_id, self.model, self.operation
                )
                self.metrics_collector.record_llm_latency(
                    self.request_id, self.model, self.operation, latency_ms
                )
            else:
                # Error
                error_type = exc_type.__name__ if exc_type else "UnknownError"
                self.metrics_collector.increment_llm_errors(
                    self.request_id, self.model, self.operation, error_type
                )


# Global metrics collector instance
metrics_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector instance"""
    return metrics_collector


# Convenience functions for common operations
def record_llm_call(request_id: str, model: str, operation: str, latency_ms: float, success: bool = True):
    """Record LLM call with metrics"""
    if success:
        metrics_collector.increment_llm_calls(request_id, model, operation)
    else:
        metrics_collector.increment_llm_errors(request_id, model, operation, "UnknownError")
    
    metrics_collector.record_llm_latency(request_id, model, operation, latency_ms)


def record_intent_classification(request_id: str, method: str, used_fallback: bool = False):
    """Record intent classification metrics"""
    metrics_collector.increment_intent_classifications(request_id, method)
    if used_fallback:
        metrics_collector.increment_intent_fallback(request_id)


def record_chat_request(request_id: str, intent_category: str, success: bool = True, error_type: Optional[str] = None):
    """Record chat request metrics"""
    if success:
        metrics_collector.increment_chat_requests(request_id, intent_category)
    else:
        metrics_collector.increment_chat_errors(request_id, error_type or "UnknownError")


# Import json at module level for logging
import json
