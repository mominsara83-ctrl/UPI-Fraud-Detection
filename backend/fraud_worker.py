"""
Fraud scoring worker that processes transactions from Redis queue
"""

import json
import logging
import time
import redis
import os
from datetime import datetime
from backend.predict import make_prediction

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FraudScoringWorker:
    def __init__(self):
        """Initialize the fraud scoring worker"""
        self.redis_client = None
        self.queue_name = 'fraud_scoring_queue'
        self.running = False
        self.init_redis()
    
    def init_redis(self):
        """Initialize Redis connection"""
        try:
            redis_host = os.getenv('REDIS_HOST', 'localhost')
            redis_port = int(os.getenv('REDIS_PORT', 6379))
            redis_db = int(os.getenv('REDIS_DB', 0))
            redis_password = os.getenv('REDIS_PASSWORD', None)
            
            self.redis_client = redis.Redis(
                host=redis_host,
                port=redis_port,
                db=redis_db,
                password=redis_password,
                decode_responses=True
            )
            
            # Test connection
            self.redis_client.ping()
            logger.info("Connected to Redis successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            self.redis_client = None
    
    def process_transaction(self, transaction_data):
        """
        Process a single transaction for fraud scoring
        
        Args:
            transaction_data (dict): Normalized transaction data
            
        Returns:
            dict: Prediction result
        """
        try:
            logger.info(f"Processing transaction {transaction_data['transaction_id']} for fraud scoring")
            
            # Convert webhook data to prediction format
            prediction_data = {
                'amount': transaction_data['amount'],
                'merchant_id': transaction_data['merchant_id'],
                'device_id': transaction_data['device_id'],
                'behavior_score': 0.5,  # Default behavior score
                'time': transaction_data['timestamp']
            }
            
            # Make fraud prediction
            result = make_prediction(prediction_data)
            
            if "error" in result:
                logger.error(f"Prediction error for transaction {transaction_data['transaction_id']}: {result['error']}")
                return result
            
            # Log the result
            logger.info(f"Fraud prediction for {transaction_data['transaction_id']}: {result['prediction']} ({result['probability']:.4f})")
            
            # Here you would typically save the result to a database
            # For now, we'll just log it
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing transaction {transaction_data.get('transaction_id', 'unknown')}: {str(e)}")
            return {"error": str(e)}
    
    def start(self):
        """Start the worker to process the fraud scoring queue"""
        if not self.redis_client:
            logger.error("Redis client not initialized. Cannot start worker.")
            return
        
        self.running = True
        logger.info("Fraud scoring worker started")
        
        while self.running:
            try:
                # Blocking pop from queue with timeout
                item = self.redis_client.brpop(self.queue_name, timeout=5)
                
                if item:
                    # item is a tuple (queue_name, data)
                    _, data = item
                    transaction_data = json.loads(data)
                    
                    # Process the transaction
                    result = self.process_transaction(transaction_data)
                    
                    # Log completion
                    logger.info(f"Completed processing transaction {transaction_data['transaction_id']}")
                
                # Small delay to prevent excessive CPU usage
                time.sleep(0.1)
                
            except KeyboardInterrupt:
                logger.info("Worker interrupted by user")
                self.stop()
            except Exception as e:
                logger.error(f"Error in worker loop: {str(e)}")
                time.sleep(1)  # Wait before retrying
    
    def stop(self):
        """Stop the worker"""
        self.running = False
        logger.info("Fraud scoring worker stopped")

if __name__ == "__main__":
    # Create and start the worker
    worker = FraudScoringWorker()
    
    try:
        worker.start()
    except KeyboardInterrupt:
        worker.stop()
        logger.info("Worker shutdown complete")