"""
Unit tests for the model server
"""

import unittest
import json
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model_server import app, ScoreRequest, PredictionResponse


class ModelServerTestCase(unittest.TestCase):
    """Test cases for the model server"""

    def setUp(self):
        """Set up test client"""
        self.app = app.test_client()
        self.app.testing = True

    def test_health_endpoint(self):
        """Test the health check endpoint"""
        response = self.app.get('/health')
        self.assertIn(response.status_code, [200, 503])  # May be 503 if model not loaded
        
        data = json.loads(response.data)
        self.assertIn('status', data)
        self.assertIn('model_status', data)
        self.assertIn('explainer_status', data)

    def test_score_endpoint_invalid_data(self):
        """Test the score endpoint with invalid data"""
        # Test with no data
        response = self.app.post('/score', 
                               data=json.dumps({}),
                               content_type='application/json')
        self.assertEqual(response.status_code, 422)  # Pydantic validation error
        
        # Test with empty features
        response = self.app.post('/score',
                               data=json.dumps({"features": []}),
                               content_type='application/json')
        self.assertEqual(response.status_code, 422)  # Pydantic validation error

    def test_explain_endpoint_invalid_data(self):
        """Test the explain endpoint with invalid data"""
        # Test with no data
        response = self.app.post('/explain',
                               data=json.dumps({}),
                               content_type='application/json')
        self.assertEqual(response.status_code, 422)  # Pydantic validation error

    def test_pydantic_models(self):
        """Test Pydantic models"""
        # Test ScoreRequest model
        request_data = {
            "features": [1.0, 2.0, 3.0],
            "transaction_id": "test_123"
        }
        
        score_request = ScoreRequest(**request_data)
        self.assertEqual(score_request.features, [1.0, 2.0, 3.0])
        self.assertEqual(score_request.transaction_id, "test_123")
        
        # Test PredictionResponse model
        response_data = {
            "prediction": "Fraud",
            "probability": 0.85,
            "top_features": [
                {"feature": "amount", "contribution": 0.4, "impact": "positive"}
            ],
            "model_version": "1.0.0"
        }
        
        prediction_response = PredictionResponse(**response_data)
        self.assertEqual(prediction_response.prediction, "Fraud")
        self.assertEqual(prediction_response.probability, 0.85)
        self.assertEqual(len(prediction_response.top_features), 1)


if __name__ == '__main__':
    unittest.main()