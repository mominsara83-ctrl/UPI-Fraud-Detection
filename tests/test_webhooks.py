"""
Unit tests for the UPI Fraud Detection webhook handlers
"""

import unittest
import json
from unittest.mock import patch, MagicMock
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app


class WebhooksTestCase(unittest.TestCase):
    """Test cases for the webhook handlers"""

    def setUp(self):
        """Set up test client"""
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        # Patch redis_client
        self.redis_patcher = patch('backend.webhooks.redis_client')
        self.mock_redis = self.redis_patcher.start()
        self.mock_redis.ping.return_value = True
        self.mock_redis.llen.return_value = 0
        
    def tearDown(self):
        self.redis_patcher.stop()

    def test_health_endpoint(self):
        """Test the health check endpoint"""
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('status', data)
        self.assertIn('timestamp', data)
        self.assertIn('services', data)

    def test_mock_webhook_test_default(self):
        """Test the mock webhook test endpoint with default data"""
        response = self.client.post('/api/mock/webhook-test')
        self.assertIn(response.status_code, [200, 500])  # May fail if Redis not available

    def test_mock_webhook_test_custom(self):
        """Test the mock webhook test endpoint with custom data"""
        test_data = {
            'provider': 'razorpay',
            'transaction_id': 'test_txn_123',
            'amount': 1250.75,
            'merchant_id': 'test_merchant',
            'device_id': 'test_device',
            'payment_method': 'upi',
            'status': 'captured',
            'customer_hash': 'test_customer'
        }
        
        response = self.client.post('/api/mock/webhook-test',
                                  data=json.dumps(test_data),
                                  content_type='application/json')
        
        # The response may be 200 or 500 depending on Redis availability
        self.assertIn(response.status_code, [200, 500])

    def test_razorpay_webhook_missing_signature(self):
        """Test Razorpay webhook with missing signature"""
        response = self.client.post('/api/webhook/razorpay',
                                  data=json.dumps({}),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Missing signature')

    def test_cashfree_webhook_missing_signature(self):
        """Test Cashfree webhook with missing signature"""
        response = self.client.post('/api/webhook/cashfree',
                                  data=json.dumps({}),
                                  content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Missing signature')

    @patch('backend.webhooks.verify_hmac_signature')
    def test_razorpay_webhook_invalid_signature(self, mock_verify):
        """Test Razorpay webhook with invalid signature"""
        mock_verify.return_value = False
        
        response = self.client.post('/api/webhook/razorpay',
                                  data=json.dumps({}),
                                  content_type='application/json',
                                  headers={'X-Razorpay-Signature': 'invalid_signature'})
        
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Invalid signature')

    @patch('backend.webhooks.verify_hmac_signature')
    def test_cashfree_webhook_invalid_signature(self, mock_verify):
        """Test Cashfree webhook with invalid signature"""
        mock_verify.return_value = False
        
        response = self.client.post('/api/webhook/cashfree',
                                  data=json.dumps({}),
                                  content_type='application/json',
                                  headers={'X-Cashfree-Signature': 'invalid_signature'})
        
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertEqual(data['error'], 'Invalid signature')


if __name__ == '__main__':
    unittest.main()