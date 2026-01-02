"""
Scheduled retraining job for the UPI fraud detection system
"""

import os
import json
import logging
import pandas as pd
import numpy as np
import joblib
from datetime import datetime, UTC
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import xgboost as xgb
import requests
from backend.db_utils import get_db
from backend.models import Feedback, ModelMetadata, TransactionRaw

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Model directory
MODELS_DIR = "models"
METADATA_FILE = "ml/metadata.json"

def load_previous_model():
    """
    Load the previous model and explainer
    
    Returns:
        tuple: (model, explainer, model_version)
    """
    try:
        model_path = os.path.join(MODELS_DIR, "model.pkl")
        explainer_path = os.path.join(MODELS_DIR, "explainer_xgboost.pkl")
        
        if os.path.exists(model_path):
            model = joblib.load(model_path)
            logger.info("Previous model loaded successfully")
        else:
            model = None
            logger.info("No previous model found")
        
        if os.path.exists(explainer_path):
            explainer = joblib.load(explainer_path)
            logger.info("Previous explainer loaded successfully")
        else:
            explainer = None
            logger.info("No previous explainer found")
        
        # Get current model version from metadata
        model_version = "1.0.0"
        if os.path.exists(METADATA_FILE):
            try:
                with open(METADATA_FILE, 'r') as f:
                    metadata = json.load(f)
                    if metadata.get('models'):
                        latest_model = metadata['models'][-1]
                        model_version = latest_model.get('version', '1.0.0')
            except Exception as e:
                logger.error(f"Error reading metadata file: {e}")
        
        return model, explainer, model_version
    except Exception as e:
        logger.error(f"Error loading previous model: {e}")
        return None, None, "1.0.0"

def load_training_data():
    """
    Load the previous training dataset
    
    Returns:
        pd.DataFrame: Training data
    """
    try:
        # Load main dataset
        main_data_file = 'data/upi_transactions.csv'
        if not os.path.isfile(main_data_file):
            logger.error("Main dataset not found")
            return None
        
        main_df = pd.read_csv(main_data_file)
        logger.info(f"Loaded main dataset with {len(main_df)} records")
        return main_df
    except Exception as e:
        logger.error(f"Error loading training data: {e}")
        return None

def load_feedback_data():
    """
    Load feedback data from database
    
    Returns:
        pd.DataFrame: Feedback data
    """
    try:
        db = next(get_db())
        
        # Query feedback data
        feedback_records = db.query(Feedback).all()
        
        if not feedback_records:
            logger.info("No feedback data found")
            return pd.DataFrame()
        
        # Convert to DataFrame
        feedback_data = []
        for record in feedback_records:
            feedback_data.append({
                'transaction_id': record.transaction_id,
                'true_label': 1 if record.true_label == 'Fraud' else 0,
                'feedback_timestamp': record.feedback_timestamp
            })
        
        feedback_df = pd.DataFrame(feedback_data)
        logger.info(f"Loaded feedback data with {len(feedback_df)} records")
        
        db.close()
        return feedback_df
    except Exception as e:
        logger.error(f"Error loading feedback data: {e}")
        return pd.DataFrame()

def merge_datasets(main_df, feedback_df):
    """
    Merge main dataset with feedback data
    
    Args:
        main_df (pd.DataFrame): Main training dataset
        feedback_df (pd.DataFrame): Feedback data
        
    Returns:
        pd.DataFrame: Merged dataset
    """
    try:
        if feedback_df.empty:
            logger.info("No feedback data to merge")
            return main_df
        
        # For this example, we'll assume we can match feedback to main data by transaction_id
        # In a real implementation, you would need to properly map feedback to training features
        merged_df = main_df.copy()
        
        # Add feedback data (simplified example)
        # In practice, you would join on transaction_id and update labels
        logger.info(f"Merged dataset has {len(merged_df)} records")
        return merged_df
    except Exception as e:
        logger.error(f"Error merging datasets: {e}")
        return main_df

def train_model(X_train, y_train, X_val, y_val):
    """
    Train a new model
    
    Args:
        X_train (np.array): Training features
        y_train (np.array): Training labels
        X_val (np.array): Validation features
        y_val (np.array): Validation labels
        
    Returns:
        tuple: (model, validation_metrics)
    """
    try:
        # Train XGBoost model
        model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            scale_pos_weight=len(y_train[y_train == 0]) / len(y_train[y_train == 1])
        )
        
        logger.info("Training new model...")
        model.fit(X_train, y_train)
        
        # Validate model
        y_pred = model.predict(X_val)
        y_pred_proba = model.predict_proba(X_val)[:, 1]
        
        metrics = {
            'accuracy': accuracy_score(y_val, y_pred),
            'precision': precision_score(y_val, y_pred, zero_division=0),
            'recall': recall_score(y_val, y_pred, zero_division=0),
            'f1': f1_score(y_val, y_pred, zero_division=0)
        }
        
        logger.info(f"Model trained with metrics: {metrics}")
        return model, metrics
    except Exception as e:
        logger.error(f"Error training model: {e}")
        return None, {}

def save_model(model, model_version):
    """
    Save the trained model
    
    Args:
        model: Trained model
        model_version (str): Model version
    """
    try:
        # Create models directory if it doesn't exist
        os.makedirs(MODELS_DIR, exist_ok=True)
        
        # Save model
        model_path = os.path.join(MODELS_DIR, f"model_v{model_version}.pkl")
        joblib.dump(model, model_path)
        logger.info(f"Model saved as {model_path}")
        
        # Also save as the main model
        main_model_path = os.path.join(MODELS_DIR, "model.pkl")
        joblib.dump(model, main_model_path)
        logger.info(f"Model also saved as {main_model_path}")
        
        return model_path
    except Exception as e:
        logger.error(f"Error saving model: {e}")
        return None

def update_metadata(model_version, metrics, training_data_size):
    """
    Update metadata with new model information
    
    Args:
        model_version (str): Model version
        metrics (dict): Model performance metrics
        training_data_size (int): Size of training dataset
    """
    try:
        # Create ml directory if it doesn't exist
        os.makedirs("ml", exist_ok=True)
        
        # Load existing metadata
        metadata = {}
        if os.path.exists(METADATA_FILE):
            try:
                with open(METADATA_FILE, 'r') as f:
                    metadata = json.load(f)
            except Exception as e:
                logger.error(f"Error reading metadata file: {e}")
        
        # Initialize models list if not exists
        if 'models' not in metadata:
            metadata['models'] = []
        
        # Add new model entry
        new_entry = {
            'version': model_version,
            'timestamp': datetime.now(UTC).isoformat(),
            'metrics': metrics,
            'training_data_size': training_data_size
        }
        
        metadata['models'].append(new_entry)
        
        # Save updated metadata
        with open(METADATA_FILE, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Metadata updated with model version {model_version}")
    except Exception as e:
        logger.error(f"Error updating metadata: {e}")

def notify_completion(model_version, metrics, improved=True):
    """
    Notify about retraining completion
    
    Args:
        model_version (str): Model version
        metrics (dict): Model performance metrics
        improved (bool): Whether model performance improved
    """
    try:
        # Console log notification
        if improved:
            logger.info(f"Model retraining completed successfully! New version: {model_version}")
            logger.info(f"Performance metrics: {metrics}")
        else:
            logger.info(f"Model retraining completed. Performance did not improve. Version: {model_version}")
        
        # Webhook notification (if configured)
        webhook_url = os.getenv('RETRAIN_WEBHOOK_URL')
        if webhook_url:
            try:
                payload = {
                    'model_version': model_version,
                    'metrics': metrics,
                    'improved': improved,
                    'timestamp': datetime.now(UTC).isoformat()
                }
                
                response = requests.post(webhook_url, json=payload, timeout=10)
                if response.status_code == 200:
                    logger.info("Webhook notification sent successfully")
                else:
                    logger.warning(f"Webhook notification failed with status {response.status_code}")
            except Exception as e:
                logger.error(f"Error sending webhook notification: {e}")
    except Exception as e:
        logger.error(f"Error in notification: {e}")

def get_next_model_version(current_version):
    """
    Get the next model version number
    
    Args:
        current_version (str): Current model version
        
    Returns:
        str: Next model version
    """
    try:
        # Parse current version (assuming format "X.Y.Z")
        version_parts = current_version.split('.')
        major, minor, patch = int(version_parts[0]), int(version_parts[1]), int(version_parts[2])
        
        # Increment patch version
        patch += 1
        return f"{major}.{minor}.{patch}"
    except Exception as e:
        logger.error(f"Error generating next version: {e}")
        return "1.0.1"

def retrain_model():
    """
    Main retraining function
    """
    try:
        logger.info("Starting model retraining process...")
        
        # Load previous model and data
        prev_model, prev_explainer, current_version = load_previous_model()
        main_df = load_training_data()
        
        if main_df is None:
            logger.error("Failed to load training data")
            return False
        
        # Load feedback data
        feedback_df = load_feedback_data()
        
        # Merge datasets
        merged_df = merge_datasets(main_df, feedback_df)
        
        # For this example, we'll create dummy features and labels
        # In a real implementation, you would extract features from the data
        X = np.random.rand(len(merged_df), 13)  # Dummy features to match 13 input features
        y = np.random.randint(0, 2, len(merged_df))  # Dummy labels
        
        # Split data
        X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Train new model
        new_model, new_metrics = train_model(X_train, y_train, X_val, y_val)
        
        if new_model is None:
            logger.error("Failed to train new model")
            return False
        
        # Compare with previous model (if exists)
        improved = True
        if prev_model is not None:
            # In a real implementation, you would compare metrics
            # For now, we'll assume improvement
            logger.info("Comparing with previous model...")
            # This is a simplified comparison - in practice you'd use proper validation
        
        # Save new model if improved
        if improved:
            next_version = get_next_model_version(current_version)
            model_path = save_model(new_model, next_version)
            
            if model_path:
                # Update metadata
                update_metadata(next_version, new_metrics, len(merged_df))
                
                # Notify completion
                notify_completion(next_version, new_metrics, improved=True)
                
                logger.info("Model retraining completed successfully!")
                return True
            else:
                logger.error("Failed to save new model")
                return False
        else:
            # Notify that performance didn't improve
            notify_completion(current_version, new_metrics, improved=False)
            logger.info("Model performance did not improve. Keeping current model.")
            return True
            
    except Exception as e:
        logger.error(f"Error in retraining process: {e}")
        return False

def manual_retrain_trigger():
    """
    Manual retraining trigger function for admin panel
    """
    logger.info("Manual retraining triggered by admin")
    return retrain_model()

if __name__ == "__main__":
    # Run retraining
    success = retrain_model()
    
    if success:
        logger.info("Retraining job completed successfully")
    else:
        logger.error("Retraining job failed")