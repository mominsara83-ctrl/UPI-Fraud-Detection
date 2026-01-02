"""
Model server microservice for fraud detection predictions
"""

import os
import logging
import joblib
import numpy as np
import pandas as pd
import json
from flask import Flask, request, jsonify
from pydantic import BaseModel, field_validator, ValidationError
from typing import List, Optional, Dict, Any
import shap
import hashlib
import time
from functools import wraps

# Add monitoring imports
from backend.monitoring import track_transaction_metrics, track_feature_drift, get_health_status, get_last_logs, prometheus_metrics, log_event

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pydantic models for request validation
class ScoreRequest(BaseModel):
    """Request model for scoring endpoint"""
    features: List[float]
    transaction_id: Optional[str] = None
    
    @field_validator('features')
    def features_must_not_be_empty(cls, v):
        if len(v) == 0:
            raise ValueError('Features list cannot be empty')
        return v

class PredictionResponse(BaseModel):
    """Response model for prediction results"""
    prediction: str
    probability: float
    top_features: List[Dict[str, Any]]
    model_version: str

# Flask app
app = Flask(__name__)

# Global variables for model and explainer
model = None
explainer = None
model_version = "1.0.0"
last_loaded = 0
model_hash = None

# Feature names (must match training features)
FEATURE_NAMES = [
    'amount', 'amount_log', 'behavior_score', 'merchant_id_encoded', 
    'device_id_encoded', 'transaction_hour', 'transaction_dayofweek',
    'transaction_day', 'transaction_month', 'time_of_day_encoded',
    'merchant_risk_score', 'device_frequency', 'behavior_category_encoded'
]

def get_model_hash(model_path):
    """Calculate MD5 hash of model file for version tracking"""
    try:
        with open(model_path, 'rb') as f:
            file_hash = hashlib.md5()
            while chunk := f.read(8192):
                file_hash.update(chunk)
        return file_hash.hexdigest()
    except Exception as e:
        logger.error(f"Error calculating model hash: {str(e)}")
        return None

def load_model():
    """Load model and explainer with caching and auto-reload"""
    global model, explainer, model_version, last_loaded, model_hash
    
    model_path = os.getenv('MODEL_PATH', 'models/model.pkl')
    explainer_path = os.getenv('EXPLAINER_PATH', 'models/explainer_xgboost.pkl')
    
    # Check if model file exists
    if not os.path.exists(model_path):
        logger.error(f"Model file not found: {model_path}")
        return False
    
    # Check if model has been updated
    current_hash = get_model_hash(model_path)
    current_time = time.time()
    
    # Load model if not loaded or if file has changed or if 1 hour has passed
    if (model is None or 
        model_hash != current_hash or 
        (current_time - last_loaded) > 3600):  # Auto-reload every hour
        
        try:
            logger.info("Loading model and explainer...")
            
            # Load model
            model = joblib.load(model_path)
            logger.info("Model loaded successfully")
            
            # Load explainer
            if os.path.exists(explainer_path):
                explainer = joblib.load(explainer_path)
                logger.info("SHAP explainer loaded successfully")
            else:
                logger.warning(f"SHAP explainer not found: {explainer_path}")
                explainer = None
            
            # Update tracking variables
            model_hash = current_hash
            last_loaded = current_time
            model_version = "1.0.0"  # In a real system, this would come from model metadata
            
            logger.info("Model and explainer loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error loading model or explainer: {str(e)}")
            return False
    
    return True

def require_model(f):
    """Decorator to ensure model is loaded before processing requests"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not load_model():
            return jsonify({"error": "Model not available"}), 500
        return f(*args, **kwargs)
    return decorated_function

@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint
    Returns status of model server
    """
    try:
        model_status = "loaded" if model is not None else "not loaded"
        explainer_status = "loaded" if explainer is not None else "not loaded"
        
        health_info = {
            "status": "healthy",
            "model_status": model_status,
            "explainer_status": explainer_status,
            "model_version": model_version,
            "last_loaded": last_loaded,
            "timestamp": time.time()
        }
        
        # If model is not loaded, return 503
        status_code = 200 if model is not None else 503
        return jsonify(health_info), status_code
        
    except Exception as e:
        logger.error(f"Error in health check: {str(e)}")
        return jsonify({"error": "Health check failed", "details": str(e)}), 500

@app.route('/score', methods=['POST'])
@require_model
@track_transaction_metrics
def score():
    """
    Score endpoint for fraud prediction
    Accepts features array and returns prediction with probability
    """
    try:
        # Validate request data
        request_data = ScoreRequest(**request.get_json())
        
        # Convert features to numpy array
        features = np.array([request_data.features])
        
        # Track feature drift
        features_dict = {}
        for i, feature_name in enumerate(FEATURE_NAMES[:len(request_data.features)]):
            features_dict[feature_name] = request_data.features[i]
        track_feature_drift(features_dict)
        
        # Make prediction
        prediction_prob = model.predict_proba(features)[0]
        prediction = model.predict(features)[0]
        
        # Get probability of fraud (class 1)
        fraud_probability = prediction_prob[1] if len(prediction_prob) > 1 else prediction_prob[0]
        
        # Get top features
        top_features = []
        if explainer is not None:
            try:
                # Create DataFrame with feature names
                feature_df = pd.DataFrame(features, columns=FEATURE_NAMES)
                
                # Calculate SHAP values
                shap_values = explainer.shap_values(feature_df)
                
                # Extract SHAP values for fraud class
                if isinstance(shap_values, list):
                    shap_values = shap_values[1]
                
                # Get top 5 contributing features
                feature_importance = list(zip(FEATURE_NAMES, shap_values[0]))
                top_features = sorted(feature_importance, key=lambda x: abs(x[1]), reverse=True)[:5]
                
                # Format for response
                top_features = [
                    {
                        "feature": feature_name,
                        "contribution": float(contribution),
                        "impact": "high" if abs(contribution) > 0.1 else "medium" if abs(contribution) > 0.05 else "low"
                    }
                    for feature_name, contribution in top_features
                ]
            except Exception as e:
                logger.warning(f"Error calculating SHAP values: {str(e)}")
                top_features = []
        
        # Prepare response
        response = PredictionResponse(
            prediction="Fraud" if prediction == 1 else "Legit",
            probability=float(fraud_probability),
            top_features=top_features,
            model_version=model_version
        )
        
        log_event('info', 'Model scoring completed', 
                 transaction_id=request_data.transaction_id,
                 fraud_probability=fraud_probability)
        
        return jsonify(response.model_dump())
        
    except ValidationError as e:
        logger.error(f"Validation error in /score endpoint: {str(e)}")
        # Use json.loads(e.json()) to handle serialization of nested exceptions if any
        return jsonify(json.loads(e.json())), 422
    except Exception as e:
        logger.error(f"Error in /score endpoint: {str(e)}")
        log_event('error', f'Model scoring failed: {str(e)}')
        return jsonify({"error": f"Scoring failed: {str(e)}"}), 500

@app.route('/explain', methods=['POST'])
@require_model
def explain():
    """
    Explanation endpoint using SHAP or LIME
    Returns detailed feature impact analysis
    """
    try:
        # Validate request data
        request_data = ScoreRequest(**request.get_json())
        
        # Convert features to numpy array
        features = np.array([request_data.features])
        
        # Create DataFrame with feature names
        feature_df = pd.DataFrame(features, columns=FEATURE_NAMES)
        
        explanation_data = {
            "transaction_id": request_data.transaction_id,
            "model_version": model_version
        }
        
        # SHAP explanation
        if explainer is not None:
            try:
                # Calculate SHAP values
                shap_values = explainer.shap_values(feature_df)
                
                # Extract SHAP values for fraud class
                if isinstance(shap_values, list):
                    shap_values = shap_values[1]
                
                # Format SHAP values
                shap_explanation = []
                for i, feature_name in enumerate(FEATURE_NAMES):
                    shap_explanation.append({
                        "feature": feature_name,
                        "value": float(features[0][i]),
                        "shap_value": float(shap_values[0][i]),
                        "impact": "increases" if shap_values[0][i] > 0 else "decreases"
                    })
                
                explanation_data["shap_explanation"] = sorted(
                    shap_explanation, 
                    key=lambda x: abs(x["shap_value"]), 
                    reverse=True
                )
            except Exception as e:
                logger.error(f"Error in SHAP explanation: {str(e)}")
                explanation_data["shap_error"] = str(e)
        
        # Model feature importances
        if hasattr(model, 'feature_importances_'):
            try:
                feature_importance = list(zip(FEATURE_NAMES, model.feature_importances_))
                feature_importance = sorted(feature_importance, key=lambda x: x[1], reverse=True)
                
                explanation_data["feature_importance"] = [
                    {
                        "feature": feature_name,
                        "importance": float(importance)
                    }
                    for feature_name, importance in feature_importance
                ]
            except Exception as e:
                logger.error(f"Error getting feature importances: {str(e)}")
                explanation_data["importance_error"] = str(e)
        
        logger.info(f"Generated explanation for transaction {request_data.transaction_id}")
        
        return jsonify(explanation_data)
        
    except ValidationError as e:
        logger.error(f"Validation error in /explain endpoint: {str(e)}")
        # Use json.loads(e.json()) to handle serialization
        return jsonify(json.loads(e.json())), 422
    except Exception as e:
        logger.error(f"Error in explanation: {str(e)}")
        return jsonify({"error": "Explanation failed", "details": str(e)}), 500

@app.route('/admin/monitor', methods=['GET'])
def admin_monitor():
    """
    Admin endpoint to view service health and last 100 logs
    """
    try:
        health_status = get_health_status()
        last_logs = get_last_logs(100)
        
        return jsonify({
            'health': health_status,
            'logs': last_logs
        })
    except Exception as e:
        logger.error(f"Error in /admin/monitor endpoint: {str(e)}")
        return jsonify({"error": f"Failed to retrieve monitoring data: {str(e)}"}), 500

@app.route('/metrics', methods=['GET'])
def prometheus_metrics_endpoint():
    """
    Prometheus metrics endpoint
    """
    try:
        content, content_type = prometheus_metrics()
        return content, 200, {'Content-Type': content_type}
    except Exception as e:
        logger.error(f"Error in /metrics endpoint: {str(e)}")
        return "# Metrics endpoint error", 500, {'Content-Type': 'text/plain'}

if __name__ == '__main__':
    # Load model on startup
    load_model()
    
    # Run the app
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5001)),
        debug=os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    )