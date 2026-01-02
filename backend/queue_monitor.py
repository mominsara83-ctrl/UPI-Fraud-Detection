"""
Queue monitoring script for fraud detection worker
"""

import redis
import logging
import time
import os
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class QueueMonitor:
    def __init__(self):
        """Initialize the queue monitor"""
        self.redis_client = None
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
    
    def get_queue_length(self, queue_name='celery'):
        """
        Get the current length of a Redis queue
        
        Args:
            queue_name (str): Name of the queue to check
            
        Returns:
            int: Number of items in the queue
        """
        try:
            if not self.redis_client:
                return -1
                
            length = self.redis_client.llen(queue_name)
            return length
        except Exception as e:
            logger.error(f"Error getting queue length: {str(e)}")
            return -1
    
    def monitor_queues(self, interval=5):
        """
        Monitor queue lengths continuously
        
        Args:
            interval (int): Time interval between checks in seconds
        """
        logger.info("Starting queue monitoring...")
        
        try:
            while True:
                # Check main celery queue
                main_queue_length = self.get_queue_length('celery')
                
                # Check fraud scoring queue (if used)
                fraud_queue_length = self.get_queue_length('fraud_scoring_queue')
                
                # Log queue status
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                logger.info(f"[{timestamp}] Queue Status - Main: {main_queue_length}, Fraud: {fraud_queue_length}")
                
                # Wait before next check
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logger.info("Queue monitoring stopped by user")
        except Exception as e:
            logger.error(f"Error in queue monitoring: {str(e)}")

if __name__ == "__main__":
    monitor = QueueMonitor()
    monitor.monitor_queues()