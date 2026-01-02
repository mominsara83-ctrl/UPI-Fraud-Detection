"""
Test cases for the monitoring system
"""

import unittest
import sys
import os
import numpy as np
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from backend.monitoring import (
    log_event, 
    track_feature_drift, 
    get_transaction_metrics, 
    get_model_metrics, 
    get_data_drift_metrics, 
    get_last_logs,
    metrics_storage
)

class TestMonitoring(unittest.TestCase):
    
    def setUp(self):
        """Reset metrics storage before each test"""
        metrics_storage['transaction_count'] = 0
        metrics_storage['model_latency'] = []
        metrics_storage['model_failures'] = 0
        metrics_storage['feature_distributions'] = {}
        metrics_storage['last_logs'] = []
    
    def test_log_event(self):
        """Test logging events"""
        log_event('info', 'Test message', test_data='value')
        
        logs = get_last_logs(10)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]['message'], 'Test message')
        self.assertEqual(logs[0]['level'], 'info')
        self.assertEqual(logs[0]['data']['test_data'], 'value')
    
    def test_track_feature_drift(self):
        """Test tracking feature drift"""
        # Add more data points for drift detection to work
        for i in range(150):
            features = {
                'amount': 1000.0 + (i * 10),  # Increasing values to create drift
                'behavior_score': 0.85 + (i * 0.001)  # Slightly increasing values
            }
            track_feature_drift(features)
        
        drift_metrics = get_data_drift_metrics()
        self.assertIn('amount', drift_metrics)
        self.assertIn('behavior_score', drift_metrics)
        self.assertGreater(drift_metrics['amount']['sample_count'], 100)
    
    def test_get_transaction_metrics(self):
        """Test getting transaction metrics"""
        metrics_storage['transaction_count'] = 100
        metrics_storage['model_latency'] = [0.1, 0.2, 0.15]
        
        metrics = get_transaction_metrics()
        self.assertEqual(metrics['total_transactions'], 100)
        self.assertGreater(metrics['average_latency'], 0)
    
    def test_get_model_metrics(self):
        """Test getting model metrics"""
        metrics_storage['model_latency'] = [0.1, 0.2, 0.15, 0.18, 0.12]
        metrics_storage['model_failures'] = 2
        metrics_storage['transaction_count'] = 100
        
        metrics = get_model_metrics()
        self.assertEqual(metrics['total_failures'], 2)
        self.assertGreater(metrics['average_latency'], 0)
        self.assertGreater(metrics['failure_rate'], 0)
    
    def test_get_last_logs(self):
        """Test getting last logs"""
        # Add 50 log entries
        for i in range(50):
            log_event('info', f'Log entry {i}')
        
        logs = get_last_logs(25)
        self.assertEqual(len(logs), 25)
        self.assertEqual(logs[0]['message'], 'Log entry 25')

if __name__ == '__main__':
    unittest.main()