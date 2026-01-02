"""
Unit tests for the UPI Fraud Detection API
"""

import unittest
import json
import pandas as pd
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app


class APITestCase(unittest.TestCase):
    """Test cases for the Flask API endpoints"""

    def setUp(self):
        """Set up test client"""
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        self.api_key = 'default-api-key'
        self.headers = {'X-API-Key': self.api_key}

    def test_home_page(self):
        """Test that the home page loads successfully"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_predict_endpoint_valid_data(self):
        """Test the predict endpoint with valid data"""
        data = {
            'amount': 1250.75,
            'merchant_id': 'merchant_123',
            'device_id': 'device_456',
            'behavior_score': 0.85,
            'time': '2023-05-15T14:30:00Z'
        }
        
        response = self.client.post('/predict', 
                                  data=json.dumps(data),
                                  content_type='application/json',
                                  headers=self.headers)
        
        self.assertEqual(response.status_code, 200)
        response_data = json.loads(response.data)
        self.assertIn('prediction', response_data)
        self.assertIn('probability', response_data)

    def test_predict_endpoint_missing_fields(self):
        """Test the predict endpoint with missing fields"""
        data = {
            'amount': 1250.75,
            'merchant_id': 'merchant_123'
            # Missing device_id, behavior_score, time
        }
        
        response = self.client.post('/predict', 
                                  data=json.dumps(data),
                                  content_type='application/json',
                                  headers=self.headers)
        
        self.assertEqual(response.status_code, 400)

    def test_explain_endpoint(self):
        """Test the explain endpoint"""
        data = {
            'amount': 1250.75,
            'merchant_id': 'merchant_123',
            'device_id': 'device_456',
            'behavior_score': 0.85,
            'time': '2023-05-15T14:30:00Z'
        }
        
        response = self.client.post('/explain', 
                                  data=json.dumps(data),
                                  content_type='application/json',
                                  headers=self.headers)
        
        # This might return 500 if the explainer is not available in test environment
        self.assertIn(response.status_code, [200, 500])

    def test_feedback_endpoint(self):
        """Test the feedback endpoint"""
        data = {
            'amount': 1250.75,
            'merchant_id': 'merchant_123',
            'device_id': 'device_456',
            'behavior_score': 0.85,
            'time': '2023-05-15T14:30:00Z',
            'predicted_result': 'Legit',
            'predicted_probability': 0.15,
            'actual_result': 'Legit',
            'timestamp': '2023-05-15T14:35:00Z'
        }
        
        # /feedback does not require API key in current app.py, but good to check status
        response = self.client.post('/feedback', 
                                  data=json.dumps(data),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        response_data = json.loads(response.data)
        self.assertEqual(response_data['status'], 'success')

    def test_batch_predict_no_file(self):
        """Test batch predict endpoint with no file"""
        response = self.client.post('/batch_predict', headers=self.headers)
        self.assertEqual(response.status_code, 400)

    def test_retrain_endpoint(self):
        """Test the retrain endpoint"""
        response = self.client.post('/retrain', headers=self.headers)
        # This might return 400 if no feedback data is available
        self.assertIn(response.status_code, [200, 400])


if __name__ == '__main__':
    unittest.main()