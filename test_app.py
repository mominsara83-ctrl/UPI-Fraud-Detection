import unittest
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__))))

from app import app

class FlaskAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_home_page(self):
        """Test that the home page loads correctly"""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)

    def test_predict_endpoint_exists(self):
        """Test that the predict endpoint exists"""
        response = self.app.post('/predict', json={})
        # We expect this to return an error since no data is provided,
        # but the endpoint should exist
        self.assertIn(response.status_code, [200, 400, 500])

    def test_batch_predict_endpoint_exists(self):
        """Test that the batch_predict endpoint exists"""
        response = self.app.post('/batch_predict')
        # We expect this to return an error since no file is provided,
        # but the endpoint should exist
        self.assertIn(response.status_code, [200, 400, 500])

    def test_explain_endpoint_exists(self):
        """Test that the explain endpoint exists"""
        response = self.app.post('/explain', json={})
        # We expect this to return an error since no data is provided,
        # but the endpoint should exist
        self.assertIn(response.status_code, [200, 400, 500])

if __name__ == '__main__':
    unittest.main()