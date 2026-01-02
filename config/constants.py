"""
Configuration constants for the UPI Fraud Detection system
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Flask Configuration
FLASK_ENV = os.getenv('FLASK_ENV', 'development')
FLASK_APP = os.getenv('FLASK_APP', 'app.py')
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')

# Database Configuration
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///database.db')
DATABASE_URL_PROD = os.getenv('DATABASE_URL_PROD', 'postgresql://user:password@localhost/upi_fraud_detection')

# Model Configuration
MODEL_PATH = os.getenv('MODEL_PATH', 'models/model.pkl')
EXPLAINER_PATH = os.getenv('EXPLAINER_PATH', 'models/explainer_xgboost.pkl')

# Feature Engineering Constants
TIME_OF_DAY_CATEGORIES = {
    'morning': (6, 12),
    'afternoon': (12, 18),
    'evening': (18, 24),
    'night': (0, 6)
}

# Risk Thresholds
FRAUD_THRESHOLD = 0.5
HIGH_RISK_THRESHOLD = 0.7
LOW_RISK_THRESHOLD = 0.3

# API Configuration
API_KEY = os.getenv('API_KEY', 'dev-api-key')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# Feature Names
FEATURE_NAMES = [
    'amount', 'amount_log', 'behavior_score', 'merchant_id_encoded', 
    'device_id_encoded', 'transaction_hour', 'transaction_dayofweek',
    'transaction_day', 'transaction_month', 'time_of_day_encoded',
    'merchant_risk_score', 'device_frequency', 'behavior_category_encoded'
]