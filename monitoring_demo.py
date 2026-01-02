"""
Demo script to show monitoring functionality
"""

import time
import random
from backend.monitoring import (
    log_event, 
    track_feature_drift, 
    get_health_status, 
    get_last_logs
)

def demo_monitoring():
    """Demonstrate monitoring functionality"""
    print("Starting monitoring demo...")
    
    # Log some events
    log_event('info', 'Application started')
    log_event('warning', 'High memory usage detected', memory_usage='85%')
    log_event('error', 'Database connection failed', retry_count=3)
    
    # Simulate feature drift tracking
    for i in range(200):
        features = {
            'amount': random.uniform(100, 5000) + (i * 5),  # Gradually increasing
            'behavior_score': random.uniform(0.5, 1.0),
            'merchant_id': random.randint(1, 100),
            'device_id': random.randint(1, 500)
        }
        track_feature_drift(features)
        
        # Add some delay to simulate real processing
        if i % 50 == 0:
            print(f"Processed {i} transactions...")
            time.sleep(0.1)
    
    # Get health status
    print("\n=== Health Status ===")
    health = get_health_status()
    print(f"Status: {health['status']}")
    print(f"Timestamp: {health['timestamp']}")
    
    print("\n=== Transaction Metrics ===")
    tx_metrics = health['transaction_metrics']
    for key, value in tx_metrics.items():
        print(f"{key}: {value}")
    
    print("\n=== Model Metrics ===")
    model_metrics = health['model_metrics']
    for key, value in model_metrics.items():
        print(f"{key}: {value}")
    
    print("\n=== Data Drift Metrics ===")
    drift_metrics = health['data_drift_metrics']
    for feature, metrics in drift_metrics.items():
        print(f"{feature}:")
        for key, value in metrics.items():
            print(f"  {key}: {value}")
    
    # Get last logs
    print("\n=== Last 5 Logs ===")
    logs = get_last_logs(5)
    for log in logs:
        print(f"[{log['timestamp']}] {log['level'].upper()}: {log['message']}")
        if log['data']:
            print(f"  Data: {log['data']}")

if __name__ == "__main__":
    demo_monitoring()