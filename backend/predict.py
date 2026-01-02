import joblib
import numpy as np
import pandas as pd
import logging
from datetime import datetime
import shap
from backend.preprocess import preprocess_data

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables (must match training features)
FEATURE_NAMES = [
    'amount', 'amount_log', 'behavior_score', 'merchant_id_encoded', 
    'device_id_encoded', 'transaction_hour', 'transaction_dayofweek',
    'transaction_day', 'transaction_month', 'time_of_day_encoded',
    'merchant_risk_score', 'device_frequency', 'behavior_category_encoded'
]

# Load the trained model
try:
    model = joblib.load('models/model.pkl')
    logger.info("Model loaded successfully")
except FileNotFoundError:
    logger.error("Model file not found. Please train the model first.")
    model = None
except Exception as e:
    logger.error(f"Error loading model: {str(e)}")
    model = None

# Load the SHAP explainer
try:
    explainer = joblib.load('models/explainer_xgboost.pkl')
    logger.info("SHAP explainer loaded successfully")
except FileNotFoundError:
    logger.warning("SHAP explainer file not found. Trying alternative explainer files.")
    try:
        explainer = joblib.load('models/explainer_lightgbm.pkl')
        logger.info("LightGBM SHAP explainer loaded successfully")
    except Exception as e:
        logger.debug(f"Error loading alternative SHAP explainer: {str(e)}")
        explainer = None
except Exception as e:
    logger.error(f"Error loading SHAP explainer: {str(e)}")
    explainer = None

def make_prediction(data):
    """
    Make a prediction for a single transaction with SHAP explanation
    """
    if model is None:
        return {"error": "Model not available"}

    # Validate required fields
    required_fields = ['amount', 'merchant_id', 'device_id', 'behavior_score', 'time']
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        return {"error": f"Missing required fields: {', '.join(missing_fields)}"}
    
    try:
        # Create a single-row DataFrame for preprocessing
        input_df = pd.DataFrame([data])
        
        # Use common preprocessing logic
        processed_df = preprocess_data(input_df)
        
        # Extract features in correct order
        features_df = processed_df[FEATURE_NAMES]
        features = features_df.values
        
        # Make prediction
        prediction_prob = model.predict_proba(features)[0]
        prediction = model.predict(features)[0]
        
        # Get probability of fraud (class 1)
        fraud_probability = prediction_prob[1] if len(prediction_prob) > 1 else prediction_prob[0]
        
        # Calculate SHAP values for explanation
        top_features = []
        if explainer is not None:
            try:
                # Calculate SHAP values
                shap_values = explainer.shap_values(features_df)
                
                # Extract SHAP values for the fraud class (class 1)
                if isinstance(shap_values, list):
                    shap_values = shap_values[1]  # For binary classification, take the positive class
                
                # Get top 3 contributing features
                feature_importance = list(zip(FEATURE_NAMES, shap_values[0]))
                top_features = sorted(feature_importance, key=lambda x: abs(x[1]), reverse=True)[:3]
                
                # Format for API response
                formatted_features = [
                    {
                        "feature": feature_name,
                        "contribution": float(contribution),
                        "explanation": get_feature_explanation(feature_name, contribution, data)
                    }
                    for feature_name, contribution in top_features
                ]
                top_features = formatted_features
            except Exception as e:
                logger.error(f"Error calculating SHAP values: {str(e)}")
                top_features = []
        
        # Fallback if SHAP explanation fails or is not available
        if not top_features:
            if hasattr(model, 'feature_importances_'):
                feature_importance = list(zip(FEATURE_NAMES, model.feature_importances_))
                top_features = sorted(feature_importance, key=lambda x: x[1], reverse=True)[:3]
                top_features = [
                    {
                        "feature": feature_name,
                        "contribution": float(contribution),
                        "explanation": f"Feature importance: {contribution:.4f}"
                    }
                    for feature_name, contribution in top_features
                ]
            else:
                top_features = [
                    {"feature": "amount", "contribution": 0.4, "explanation": "Higher transaction amounts may indicate fraud risk"},
                    {"feature": "behavior_score", "contribution": -0.3, "explanation": "Lower behavior scores suggest unusual user patterns"},
                    {"feature": "time", "contribution": 0.2, "explanation": "Transactions at unusual hours may indicate fraud"}
                ]
        
        return {
            "prediction": "Fraud" if prediction == 1 else "Legit",
            "probability": float(fraud_probability),
            "top_features": top_features
        }
    except Exception as e:
        logger.error(f"Error making prediction: {str(e)}")
        return {"error": f"Prediction error: {str(e)}"}

def get_feature_explanation(feature_name, contribution, original_data):
    """
    Generate human-readable explanation for why a feature increases or decreases fraud likelihood
    """
    explanation = ""
    
    if feature_name == "amount" or feature_name == "amount_log":
        if contribution > 0:
            explanation = "Higher transaction amounts are often associated with fraudulent activity"
        else:
            explanation = "Lower transaction amounts are typically less likely to be fraudulent"
    elif feature_name == "behavior_score":
        if contribution > 0:
            explanation = "Unusual behavior patterns may indicate account compromise"
        else:
            explanation = "Normal behavior patterns suggest legitimate user activity"
    elif feature_name == "merchant_id_encoded":
        if contribution > 0:
            explanation = "This merchant has been associated with higher fraud rates"
        else:
            explanation = "This merchant has a good reputation for legitimate transactions"
    elif feature_name == "device_id_encoded":
        if contribution > 0:
            explanation = "This device has been linked to suspicious activities"
        else:
            explanation = "This device has a history of legitimate transactions"
    elif feature_name in ["transaction_hour", "time_of_day_encoded"]:
        if contribution > 0:
            explanation = "Transactions at this time are unusual and may indicate fraud"
        else:
            explanation = "Transactions at this time are typical for legitimate users"
    elif feature_name == "merchant_risk_score":
        if contribution > 0:
            explanation = "Merchant has a higher than average risk profile"
        else:
            explanation = "Merchant has a lower than average risk profile"
    elif feature_name == "device_frequency":
        if contribution > 0:
            explanation = "Device usage pattern is suspiciously frequent"
        else:
            explanation = "Device usage pattern is consistent with normal behavior"
    else:
        if contribution > 0:
            explanation = "This feature increases fraud likelihood"
        else:
            explanation = "This feature decreases fraud likelihood"
    
    return explanation

def explain_prediction(data):
    """
    Return SHAP values for a single transaction
    """
    return make_prediction(data).get("top_features", [])

def batch_predict(csv_file):
    """
    Make predictions for a batch of transactions from a CSV file with top features
    """
    if model is None:
        return {"error": "Model not available"}
    
    try:
        # Read CSV file
        df = pd.read_csv(csv_file)
        
        # Validate required columns
        required_columns = ['amount', 'merchant_id', 'device_id', 'behavior_score', 'time']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return {"error": f"Missing columns: {missing_columns}"}
        
        # Use common preprocessing logic for the entire batch
        processed_df = preprocess_data(df)
        
        # Extract features in correct order
        features_df = processed_df[FEATURE_NAMES]
        features = features_df.values
        
        # Make predictions for all rows at once
        prediction_probs = model.predict_proba(features)
        predictions = model.predict(features)
        
        # Extract fraud probabilities
        if prediction_probs.shape[1] > 1:
            probabilities = prediction_probs[:, 1]
        else:
            probabilities = prediction_probs[:, 0]
            
        # Add predictions and probabilities to dataframe
        df['prediction'] = ["Fraud" if p == 1 else "Legit" for p in predictions]
        df['probability'] = [float(p) for p in probabilities]
        
        # Calculate SHAP values for the whole batch if explainer is available
        top_features_list = []
        if explainer is not None:
            try:
                shap_values = explainer.shap_values(features_df)
                if isinstance(shap_values, list):
                    shap_values = shap_values[1]
                
                # Format top features strings
                for i in range(len(df)):
                    row_shap = list(zip(FEATURE_NAMES, shap_values[i]))
                    top_3 = sorted(row_shap, key=lambda x: abs(x[1]), reverse=True)[:3]
                    top_features_list.append("; ".join([f"{name}({contrib:.4f})" for name, contrib in top_3]))
            except Exception as e:
                logger.error(f"Error calculating batch SHAP values: {str(e)}")
                top_features_list = ["Error"] * len(df)
        else:
            top_features_list = ["SHAP explainer not available"] * len(df)
            
        df['top_3_features'] = top_features_list
        
        return df
    except Exception as e:
        logger.error(f"Error in batch prediction: {str(e)}")
        return {"error": f"Batch prediction error: {str(e)}"}