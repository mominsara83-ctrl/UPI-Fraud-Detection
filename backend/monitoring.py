"""
Monitoring module for the UPI fraud detection system
"""

import json
import logging
import time
import os
from datetime import datetime, UTC
from collections import deque
from functools import wraps
from flask import request, jsonify
import numpy as np
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

# Set up JSON logging
class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            'timestamp': datetime.now(UTC).isoformat(),
            'level': record.levelname,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        if hasattr(record, 'extra_data'):
            log_entry.update(record.extra_data)
            
        return json.dumps(log_entry)

# Configure logger
logger = logging.getLogger('monitoring')
logger.setLevel(logging.INFO)

# Create console handler with JSON formatter
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.addHandler(handler)

# In-memory storage for metrics and logs (in production, use Redis or a database)
metrics_storage = {
    'transaction_count': 0,
    'transaction_rate': 0,
    'model_latency': [],
    'model_failures': 0,
    'feature_distributions': {},
    'last_logs': deque(maxlen=100)  # Store last 100 logs
}

# Prometheus metrics
TRANSACTION_COUNTER = Counter('upi_transactions_total', 'Total number of transactions processed')
MODEL_LATENCY = Histogram('model_latency_seconds', 'Model prediction latency')
MODEL_FAILURES = Counter('model_failures_total', 'Total number of model failures')
DATA_DRIFT_GAUGE = Gauge('feature_drift', 'Feature distribution drift', ['feature'])

def log_event(level, message, **kwargs):
    """
    Log an event with JSON formatting
    
    Args:
        level (str): Log level (info, warning, error)
        message (str): Log message
        **kwargs: Additional data to include in log
    """
    extra_data = {
        'extra_data': kwargs
    }
    
    if level == 'info':
        logger.info(message, extra=extra_data)
    elif level == 'warning':
        logger.warning(message, extra=extra_data)
    elif level == 'error':
        logger.error(message, extra=extra_data)
    
    # Store in last logs
    log_entry = {
        'timestamp': datetime.now(UTC).isoformat(),
        'level': level,
        'message': message,
        'data': kwargs
    }
    metrics_storage['last_logs'].append(log_entry)

def track_transaction_metrics(f):
    """
    Decorator to track transaction metrics
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = time.time()
        
        # Increment transaction counter
        metrics_storage['transaction_count'] += 1
        TRANSACTION_COUNTER.inc()
        
        try:
            result = f(*args, **kwargs)
            
            # Calculate latency
            latency = time.time() - start_time
            metrics_storage['model_latency'].append(latency)
            MODEL_LATENCY.observe(latency)
            
            log_event('info', 'Transaction processed successfully', 
                     latency=latency, endpoint=request.endpoint if hasattr(request, 'endpoint') else 'unknown')
            
            return result
        except Exception as e:
            # Track model failures
            metrics_storage['model_failures'] += 1
            MODEL_FAILURES.inc()
            
            log_event('error', f'Transaction failed: {str(e)}', 
                     endpoint=request.endpoint if hasattr(request, 'endpoint') else 'unknown')
            raise
    
    return decorated_function

def track_feature_drift(features_dict):
    """
    Track feature distribution changes for data drift detection
    
    Args:
        features_dict (dict): Dictionary of feature names and values
    """
    for feature_name, feature_value in features_dict.items():
        # Initialize feature list if not exists
        if feature_name not in metrics_storage['feature_distributions']:
            metrics_storage['feature_distributions'][feature_name] = []
        
        # Store feature values for distribution analysis
        metrics_storage['feature_distributions'][feature_name].append(feature_value)
        
        # Keep only last 1000 values to prevent memory issues
        if len(metrics_storage['feature_distributions'][feature_name]) > 1000:
            metrics_storage['feature_distributions'][feature_name] = \
                metrics_storage['feature_distributions'][feature_name][-1000:]
        
        # Calculate basic drift metrics (mean change)
        values = metrics_storage['feature_distributions'][feature_name]
        if len(values) > 10:  # Need minimum samples
            current_mean = np.mean(values[-100:])  # Last 100 values
            previous_mean = np.mean(values[-200:-100]) if len(values) > 200 else np.mean(values[:-100])
            
            # Update Prometheus gauge
            try:
                DATA_DRIFT_GAUGE.labels(feature=feature_name).set(abs(current_mean - previous_mean))
            except Exception:
                pass  # Ignore Prometheus errors in case it's not enabled

def get_transaction_metrics():
    """
    Get transaction throughput metrics
    
    Returns:
        dict: Transaction metrics
    """
    # Calculate transactions per second (last minute)
    # In a real implementation, you would track timestamps of transactions
    # For now, we'll return basic counts
    return {
        'total_transactions': metrics_storage['transaction_count'],
        'transactions_per_second': len(metrics_storage['model_latency']) / 60 if metrics_storage['model_latency'] else 0,
        'average_latency': np.mean(metrics_storage['model_latency']) if metrics_storage['model_latency'] else 0,
        'failure_rate': metrics_storage['model_failures'] / metrics_storage['transaction_count'] if metrics_storage['transaction_count'] > 0 else 0
    }

def get_model_metrics():
    """
    Get model performance metrics
    
    Returns:
        dict: Model metrics
    """
    latencies = metrics_storage['model_latency']
    return {
        'average_latency': np.mean(latencies) if latencies else 0,
        'latency_95th_percentile': np.percentile(latencies, 95) if len(latencies) > 10 else 0,
        'latency_99th_percentile': np.percentile(latencies, 99) if len(latencies) > 10 else 0,
        'total_failures': metrics_storage['model_failures'],
        'failure_rate': metrics_storage['model_failures'] / metrics_storage['transaction_count'] if metrics_storage['transaction_count'] > 0 else 0
    }

def get_data_drift_metrics():
    """
    Get data drift detection metrics
    
    Returns:
        dict: Data drift metrics
    """
    drift_metrics = {}
    for feature_name, values in metrics_storage['feature_distributions'].items():
        if len(values) > 100:
            # Calculate drift as change in mean
            current_mean = np.mean(values[-100:])
            previous_mean = np.mean(values[-200:-100]) if len(values) > 200 else np.mean(values[:-100])
            drift_metrics[feature_name] = {
                'current_mean': current_mean,
                'previous_mean': previous_mean,
                'drift': abs(current_mean - previous_mean),
                'sample_count': len(values)
            }
    
    return drift_metrics

def get_last_logs(count=100):
    """
    Get last N log entries
    
    Args:
        count (int): Number of log entries to return
        
    Returns:
        list: Last log entries
    """
    return list(metrics_storage['last_logs'])[-count:]

def get_health_status():
    """
    Get overall health status of the service
    
    Returns:
        dict: Health status information
    """
    return {
        'status': 'healthy',
        'timestamp': datetime.now(UTC).isoformat(),
        'uptime': 'N/A',  # Would need to track start time in production
        'transaction_metrics': get_transaction_metrics(),
        'model_metrics': get_model_metrics(),
        'data_drift_metrics': get_data_drift_metrics()
    }

def prometheus_metrics():
    """
    Generate Prometheus metrics endpoint response
    
    Returns:
        tuple: (metrics_content, content_type)
    """
    try:
        return generate_latest(), CONTENT_TYPE_LATEST
    except Exception as e:
        log_event('error', f'Failed to generate Prometheus metrics: {str(e)}')
        return '# Prometheus metrics not available', 'text/plain'

# Initialize monitoring
log_event('info', 'Monitoring module initialized')