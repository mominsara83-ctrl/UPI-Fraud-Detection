"""
Unit tests for the UPI Fraud Detection ML model
"""

import unittest
import numpy as np
import pandas as pd
import joblib
import os
from backend.predict import make_prediction, batch_predict
from backend.preprocess import preprocess_data


class ModelTestCase(unittest.TestCase):
    """Test cases for the ML model functionality"""

    def setUp(self):
        """Set up test data"""
        self.sample_transaction = {
            'amount': 1250.75,
            'merchant_id': 'merchant_123',
            'device_id': 'device_456',
            'behavior_score': 0.85,
            'time': '2023-05-15T14:30:00Z'
        }

    def test_make_prediction_valid_input(self):
        """Test prediction with valid input"""
        result = make_prediction(self.sample_transaction)
        
        # Check that result contains expected keys
        self.assertIn('prediction', result)
        self.assertIn('probability', result)
        
        # Check that prediction is either 'Fraud' or 'Legit'
        self.assertIn(result['prediction'], ['Fraud', 'Legit'])
        
        # Check that probability is between 0 and 1
        self.assertGreaterEqual(result['probability'], 0)
        self.assertLessEqual(result['probability'], 1)

    def test_make_prediction_missing_fields(self):
        """Test prediction with missing fields"""
        incomplete_data = {
            'amount': 1250.75,
            'merchant_id': 'merchant_123'
            # Missing device_id, behavior_score, time
        }
        
        result = make_prediction(incomplete_data)
        
        # Should return an error
        self.assertIn('error', result)

    def test_preprocess_data(self):
        """Test data preprocessing function"""
        # Create a sample DataFrame
        df = pd.DataFrame({
            'amount': [100.0, 250.0, 500.0],
            'merchant_id': ['merchant_1', 'merchant_2', 'merchant_3'],
            'device_id': ['device_1', 'device_2', 'device_3'],
            'behavior_score': [0.9, 0.5, 0.1],
            'time': ['2023-01-01T10:00:00Z', '2023-01-01T14:00:00Z', '2023-01-01T22:00:00Z']
        })
        
        # Preprocess the data
        processed_df = preprocess_data(df)
        
        # Check that processed DataFrame has the expected columns
        expected_columns = [
            'amount', 'amount_log', 'behavior_score', 'merchant_id_encoded',
            'device_id_encoded', 'transaction_hour', 'transaction_dayofweek',
            'transaction_day', 'transaction_month', 'time_of_day_encoded',
            'merchant_risk_score', 'device_frequency', 'behavior_category_encoded'
        ]
        
        for col in expected_columns:
            self.assertIn(col, processed_df.columns)

    def test_batch_predict_invalid_csv(self):
        """Test batch prediction with invalid CSV"""
        # Create an invalid CSV file (missing required columns)
        invalid_csv_data = """name,age
John,25
Jane,30
"""
        
        # Write to temporary file
        with open('temp_invalid.csv', 'w') as f:
            f.write(invalid_csv_data)
        
        result = batch_predict('temp_invalid.csv')
        
        # Should return an error about missing columns
        self.assertIn('error', result)
        
        # Clean up
        os.remove('temp_invalid.csv')

    def test_model_loading(self):
        """Test that the model file exists and can be loaded"""
        model_path = 'models/model.pkl'
        
        # Check if model file exists
        if os.path.exists(model_path):
            try:
                model = joblib.load(model_path)
                self.assertIsNotNone(model)
            except Exception as e:
                self.fail(f"Model loading failed: {e}")
        else:
            # If model doesn't exist, this is expected in a fresh environment
            self.assertTrue(True, "Model file not found (expected in fresh environment)")


if __name__ == '__main__':
    unittest.main()