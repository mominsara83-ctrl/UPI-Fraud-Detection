"""
Script to run the Celery worker for fraud detection
"""

import os
import sys
from celery import Celery

# Add the project root to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('CELERY_CONFIG_MODULE', 'backend.celery_worker')

if __name__ == '__main__':
    # Import and start the Celery worker
    from backend.celery_worker import celery_app
    celery_app.start()