"""
Unit tests for the feedback API endpoints
"""

import unittest
import json
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app


class FeedbackAPITestCase(unittest.TestCase):
    """Test cases for the feedback API endpoints"""

    def setUp(self):
        """Set up test client"""
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        self.api_key = 'default-api-key'
        self.headers = {'X-API-Key': self.api_key}

    def test_feedback_endpoint_missing_data(self):
        """Test feedback endpoint with missing data"""
        response = self.client.post('/api/feedback',
                                  data=json.dumps({}),
                                  content_type='application/json',
                                  headers=self.headers)
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'No JSON data provided')

    def test_feedback_endpoint_missing_fields(self):
        """Test feedback endpoint with missing required fields"""
        response = self.client.post('/api/feedback',
                                  data=json.dumps({'transaction_id': 'test_123'}),
                                  content_type='application/json',
                                  headers=self.headers)
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Missing required field: true_label')

    def test_feedback_endpoint_invalid_label(self):
        """Test feedback endpoint with invalid true_label"""
        response = self.client.post('/api/feedback',
                                  data=json.dumps({
                                      'transaction_id': 'test_123',
                                      'true_label': 'Invalid'
                                  }),
                                  content_type='application/json',
                                  headers=self.headers)
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['error'], "true_label must be 'Fraud' or 'Legit'")

    def test_stats_endpoint(self):
        """Test stats endpoint"""
        response = self.client.get('/api/stats', headers=self.headers)
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('feedback_stats', data)
        self.assertIn('model_stats', data)
        
        # Check feedback stats structure
        feedback_stats = data['feedback_stats']
        self.assertIn('total_feedback', feedback_stats)
        self.assertIn('fraud_feedback', feedback_stats)
        self.assertIn('legit_feedback', feedback_stats)
        self.assertIn('fraud_percentage', feedback_stats)
        
        # Check model stats structure
        model_stats = data['model_stats']
        self.assertIn('model_version', model_stats)
        self.assertIn('accuracy', model_stats)


if __name__ == '__main__':
    unittest.main()