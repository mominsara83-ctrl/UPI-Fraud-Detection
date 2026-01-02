import sqlite3
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_FILE = 'database.db'

def init_db():
    """Initialize the database with the required tables"""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL,
                merchant_id TEXT,
                device_id TEXT,
                behavior_score REAL,
                time TEXT,
                prediction TEXT,
                probability REAL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create table for scored transactions
        c.execute('''
            CREATE TABLE IF NOT EXISTS transactions_scored (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT,
                amount REAL,
                merchant_id TEXT,
                device_id TEXT,
                behavior_score REAL,
                time TEXT,
                fraud_probability REAL,
                features_ranked TEXT,
                model_version TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Check if probability column exists in transactions table
        c.execute("PRAGMA table_info(transactions)")
        columns = [column[1] for column in c.fetchall()]
        if 'probability' not in columns:
            logger.info("Adding missing 'probability' column to transactions table")
            c.execute("ALTER TABLE transactions ADD COLUMN probability REAL DEFAULT 0.0")
        
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")

def save_transaction(data, prediction_result):
    """Save transaction data and prediction result to the database"""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''
            INSERT INTO transactions (amount, merchant_id, device_id, behavior_score, time, prediction, probability)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['amount'], 
            data['merchant_id'], 
            data['device_id'], 
            data['behavior_score'], 
            data['time'],
            prediction_result.get('prediction', 'Unknown'),
            prediction_result.get('probability', 0.0)
        ))
        conn.commit()
        conn.close()
        logger.info("Transaction saved to database")
    except Exception as e:
        logger.error(f"Error saving transaction: {str(e)}")

def save_scored_transaction(transaction_data, prediction_result):
    """Save scored transaction data to the database"""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''
            INSERT INTO transactions_scored 
            (transaction_id, amount, merchant_id, device_id, behavior_score, time, fraud_probability, features_ranked, model_version)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            transaction_data.get('transaction_id', ''),
            transaction_data.get('amount', 0.0),
            transaction_data.get('merchant_id', ''),
            transaction_data.get('device_id', ''),
            transaction_data.get('behavior_score', 0.5),
            transaction_data.get('timestamp', ''),
            prediction_result.get('fraud_probability', 0.0),
            str(prediction_result.get('features_ranked', [])),  # Convert to string for storage
            prediction_result.get('model_version', '1.0.0')
        ))
        conn.commit()
        conn.close()
        logger.info("Scored transaction saved to database")
    except Exception as e:
        logger.error(f"Error saving scored transaction: {str(e)}")