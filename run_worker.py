"""
Script to run the fraud scoring worker
"""

import os
import sys
from backend.fraud_worker import FraudScoringWorker

if __name__ == "__main__":
    # Add the project root to the Python path
    project_root = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, project_root)
    
    # Create and start the worker
    worker = FraudScoringWorker()
    
    try:
        worker.start()
    except KeyboardInterrupt:
        worker.stop()
        print("Worker shutdown complete")