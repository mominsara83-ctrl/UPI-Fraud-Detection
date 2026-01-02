"""
Celery worker for processing fraud detection tasks
"""

import os
import logging
import json
import requests
from datetime import datetime, UTC
from celery import Celery
from ml.pipeline.feature_engineering import create_features_for_prediction
from backend.database import save_transaction  # For SQLite
from backend.database_postgres import save_transaction as save_transaction_postgres  # For PostgreSQL

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Celery
celery_app = Celery('fraud_detection_worker')
celery_app.conf.update(
    broker_url=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
    result_backend=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Determine which database to use
USE_POSTGRES = os.getenv('USE_POSTGRES', 'false').lower() == 'true'

def save_scored_transaction(transaction_data, prediction_result):
    """
    Save scored transaction to the appropriate database
    
    Args:
        transaction_data (dict): Original transaction data
        prediction_result (dict): Prediction result from model server
    """
    try:
        # Prepare data for saving
        data_to_save = {
            'amount': transaction_data.get('amount', 0),
            'merchant_id': transaction_data.get('merchant_id', ''),
            'device_id': transaction_data.get('device_id', ''),
            'behavior_score': transaction_data.get('behavior_score', 0.5),
            'time': transaction_data.get('timestamp', datetime.now(UTC).isoformat())
        }
        
        # Prepare prediction result
        result_to_save = {
            'prediction': prediction_result.get('prediction', 'Unknown'),
            'probability': prediction_result.get('probability', 0)
        }
        
        # Save to appropriate database
        if USE_POSTGRES:
            save_transaction_postgres(data_to_save, result_to_save)
        else:
            save_transaction(data_to_save, result_to_save)
            
        logger.info(f"Saved scored transaction {transaction_data.get('transaction_id', 'unknown')}")
        
    except Exception as e:
        logger.error(f"Error saving scored transaction: {str(e)}")

@celery_app.task(bind=True, max_retries=3)
def process_fraud_detection(self, transaction_data):
    """
    Process a transaction for fraud detection
    
    Args:
        transaction_data (dict): Normalized transaction data
        
    Returns:
        dict: Prediction result
    """
    try:
        logger.info(f"Processing transaction {transaction_data.get('transaction_id', 'unknown')}")
        
        # Extract features using feature engineering pipeline
        try:
            features = create_features_for_prediction(transaction_data)
            logger.info(f"Features extracted for transaction {transaction_data.get('transaction_id', 'unknown')}")
        except Exception as e:
            logger.error(f"Error in feature extraction: {str(e)}")
            raise self.retry(exc=e, countdown=60)  # Retry after 60 seconds
        
        # Prepare payload for model server
        payload = {
            'features': features.tolist()[0],  # Convert numpy array to list
            'transaction_id': transaction_data.get('transaction_id')
        }
        
        # Send request to model server
        model_server_url = os.getenv('MODEL_SERVER_URL', 'http://localhost:5001/score')
        
        try:
            response = requests.post(
                model_server_url,
                json=payload,
                timeout=30  # 30 second timeout
            )
            response.raise_for_status()
            prediction_result = response.json()
            
            logger.info(f"Received prediction for transaction {transaction_data.get('transaction_id', 'unknown')}: {prediction_result}")
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout when calling model server for transaction {transaction_data.get('transaction_id', 'unknown')}")
            raise self.retry(exc=Exception("Model server timeout"), countdown=60)
        except requests.exceptions.RequestException as e:
            logger.error(f"Error calling model server: {str(e)}")
            raise self.retry(exc=e, countdown=60)
        
        # Save results to database
        save_scored_transaction(transaction_data, prediction_result)
        
        # Log success
        logger.info(f"Successfully processed transaction {transaction_data.get('transaction_id', 'unknown')}")
        
        return prediction_result
        
    except Exception as e:
        logger.error(f"Error processing transaction {transaction_data.get('transaction_id', 'unknown')}: {str(e)}")
        raise self.retry(exc=e, countdown=60)

@celery_app.task
def monitor_queue_length():
    """
    Monitor and log the current queue length
    """
    try:
        # This would typically use Redis directly to check queue length
        # For now, we'll just log that the monitoring is running
        logger.info("Queue monitoring task executed")
        return {"status": "monitored"}
    except Exception as e:
        logger.error(f"Error in queue monitoring: {str(e)}")
        return {"status": "error", "message": str(e)}

if __name__ == '__main__':
    celery_app.start()