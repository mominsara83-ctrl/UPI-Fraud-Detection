"""
PostgreSQL database module for UPI fraud detection
"""

import psycopg2
import logging
from config.constants import DATABASE_URL_PROD
import os
import json

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_db_connection():
    """Get a connection to the PostgreSQL database"""
    try:
        # Get database connection details from environment
        db_url = os.getenv('DATABASE_URL_PROD', DATABASE_URL_PROD)
        
        # Parse the database URL
        # Format: postgresql://user:password@host:port/database
        import urllib.parse
        parsed = urllib.parse.urlparse(db_url)
        
        conn = psycopg2.connect(
            dbname=parsed.path[1:],  # Remove leading '/'
            user=parsed.username,
            password=parsed.password,
            host=parsed.hostname,
            port=parsed.port or 5432
        )
        
        logger.info("Connected to PostgreSQL database")
        return conn
    except Exception as e:
        logger.error(f"Error connecting to PostgreSQL database: {str(e)}")
        return None

def init_db():
    """Initialize the PostgreSQL database with the required tables"""
    try:
        conn = get_db_connection()
        if not conn:
            return
            
        cur = conn.cursor()
        
        # Create transactions table
        cur.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id SERIAL PRIMARY KEY,
                amount DECIMAL(10, 2),
                merchant_id VARCHAR(255),
                device_id VARCHAR(255),
                behavior_score DECIMAL(3, 2),
                time TIMESTAMP,
                prediction VARCHAR(10),
                probability DECIMAL(5, 4),
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create table for scored transactions
        cur.execute('''
            CREATE TABLE IF NOT EXISTS transactions_scored (
                id SERIAL PRIMARY KEY,
                transaction_id VARCHAR(255),
                amount DECIMAL(10, 2),
                merchant_id VARCHAR(255),
                device_id VARCHAR(255),
                behavior_score DECIMAL(3, 2),
                time TIMESTAMP,
                fraud_probability DECIMAL(5, 4),
                features_ranked JSONB,
                model_version VARCHAR(50),
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes for better performance
        cur.execute('''
            CREATE INDEX IF NOT EXISTS idx_transactions_timestamp 
            ON transactions(timestamp)
        ''')
        
        cur.execute('''
            CREATE INDEX IF NOT EXISTS idx_transactions_merchant 
            ON transactions(merchant_id)
        ''')
        
        cur.execute('''
            CREATE INDEX IF NOT EXISTS idx_transactions_device 
            ON transactions(device_id)
        ''')
        
        cur.execute('''
            CREATE INDEX IF NOT EXISTS idx_scored_transactions_timestamp 
            ON transactions_scored(timestamp)
        ''')
        
        conn.commit()
        cur.close()
        conn.close()
        
        logger.info("PostgreSQL database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing PostgreSQL database: {str(e)}")

def save_transaction(data, prediction_result):
    """Save transaction data and prediction result to the PostgreSQL database"""
    try:
        conn = get_db_connection()
        if not conn:
            return
            
        cur = conn.cursor()
        
        cur.execute('''
            INSERT INTO transactions 
            (amount, merchant_id, device_id, behavior_score, time, prediction, probability)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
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
        cur.close()
        conn.close()
        
        logger.info("Transaction saved to PostgreSQL database")
    except Exception as e:
        logger.error(f"Error saving transaction to PostgreSQL: {str(e)}")

def save_scored_transaction(transaction_data, prediction_result):
    """Save scored transaction data to the PostgreSQL database"""
    try:
        conn = get_db_connection()
        if not conn:
            return
            
        cur = conn.cursor()
        
        cur.execute('''
            INSERT INTO transactions_scored 
            (transaction_id, amount, merchant_id, device_id, behavior_score, time, fraud_probability, features_ranked, model_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            transaction_data.get('transaction_id', ''),
            transaction_data.get('amount', 0.0),
            transaction_data.get('merchant_id', ''),
            transaction_data.get('device_id', ''),
            transaction_data.get('behavior_score', 0.5),
            transaction_data.get('timestamp', ''),
            prediction_result.get('fraud_probability', 0.0),
            json.dumps(prediction_result.get('features_ranked', [])),  # Convert to JSON
            prediction_result.get('model_version', '1.0.0')
        ))
        
        conn.commit()
        cur.close()
        conn.close()
        
        logger.info("Scored transaction saved to PostgreSQL database")
    except Exception as e:
        logger.error(f"Error saving scored transaction to PostgreSQL: {str(e)}")

def get_recent_transactions(limit=10):
    """Get recent transactions from the PostgreSQL database"""
    try:
        conn = get_db_connection()
        if not conn:
            return []
            
        cur = conn.cursor()
        
        cur.execute('''
            SELECT amount, merchant_id, device_id, behavior_score, time, prediction, probability, timestamp
            FROM transactions
            ORDER BY timestamp DESC
            LIMIT %s
        ''', (limit,))
        
        rows = cur.fetchall()
        cur.close()
        conn.close()
        
        # Convert to list of dictionaries
        columns = ['amount', 'merchant_id', 'device_id', 'behavior_score', 'time', 'prediction', 'probability', 'timestamp']
        transactions = [dict(zip(columns, row)) for row in rows]
        
        return transactions
    except Exception as e:
        logger.error(f"Error retrieving transactions from PostgreSQL: {str(e)}")
        return []

def get_fraud_statistics():
    """Get fraud statistics from the PostgreSQL database"""
    try:
        conn = get_db_connection()
        if not conn:
            return {}
            
        cur = conn.cursor()
        
        # Get total transactions and fraud count
        cur.execute('''
            SELECT 
                COUNT(*) as total_transactions,
                SUM(CASE WHEN prediction = 'Fraud' THEN 1 ELSE 0 END) as fraud_count,
                AVG(probability) as avg_probability
            FROM transactions
        ''')
        
        row = cur.fetchone()
        
        if row:
            total_transactions, fraud_count, avg_probability = row
            fraud_rate = fraud_count / total_transactions if total_transactions > 0 else 0
            
            stats = {
                'total_transactions': total_transactions,
                'fraud_count': fraud_count or 0,
                'fraud_rate': fraud_rate,
                'avg_probability': float(avg_probability) if avg_probability else 0.0
            }
        else:
            stats = {
                'total_transactions': 0,
                'fraud_count': 0,
                'fraud_rate': 0.0,
                'avg_probability': 0.0
            }
        
        cur.close()
        conn.close()
        
        return stats
    except Exception as e:
        logger.error(f"Error retrieving fraud statistics from PostgreSQL: {str(e)}")
        return {}