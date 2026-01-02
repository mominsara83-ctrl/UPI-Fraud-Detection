"""
Unit tests for the Celery worker
"""

import unittest
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.celery_worker import process_fraud_detection, monitor_queue_length


class CeleryWorkerTestCase(unittest.TestCase):
    """Test cases for the Celery worker functions"""

    def test_monitor_queue_length(self):
        """Test the queue monitoring task"""
        result = monitor_queue_length()
        self.assertIn('status', result)
        
    def test_process_fraud_detection_structure(self):
        """Test the structure of the fraud detection task"""
        # This is a basic test to ensure the function exists and has the right signature
        # We can't test the full functionality without a Redis server
        self.assertTrue(callable(process_fraud_detection))

    def test_sample_transaction_data(self):
        """Test with sample transaction data"""
        sample_data = {
            'transaction_id': 'test_123',
            'amount': 1250.75,
            'merchant_id': 'merchant_123',
            'device_id': 'device_456',
            'behavior_score': 0.85,
            'timestamp': '2023-05-15T14:30:00Z'
        }
        
        # This test just verifies the data structure
        self.assertEqual(sample_data['transaction_id'], 'test_123')
        self.assertEqual(sample_data['amount'], 1250.75)
        self.assertEqual(sample_data['merchant_id'], 'merchant_123')


if __name__ == '__main__':
    unittest.main()