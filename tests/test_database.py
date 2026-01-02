"""
Unit tests for the UPI Fraud Detection database functionality
"""

import unittest
import sqlite3
import os
from backend.database import init_db, save_transaction


class DatabaseTestCase(unittest.TestCase):
    """Test cases for the database functionality"""

    def setUp(self):
        """Set up test database"""
        # Use a test database file
        self.test_db_file = 'test_database.db'
        # Temporarily change the DB_FILE in the database module
        import backend.database
        self.original_db_file = backend.database.DB_FILE
        backend.database.DB_FILE = self.test_db_file
        
        # Initialize the test database
        init_db()

    def tearDown(self):
        """Clean up test database"""
        # Restore the original DB_FILE
        import backend.database
        backend.database.DB_FILE = self.original_db_file
        
        # Remove the test database file
        if os.path.exists(self.test_db_file):
            os.remove(self.test_db_file)

    def test_database_initialization(self):
        """Test that the database is initialized correctly"""
        # Check that the transactions table exists
        conn = sqlite3.connect(self.test_db_file)
        cursor = conn.cursor()
        
        # Query to check if table exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='transactions'
        """)
        
        result = cursor.fetchone()
        self.assertIsNotNone(result, "Transactions table should exist")
        self.assertEqual(result[0], 'transactions')
        
        conn.close()

    def test_save_transaction(self):
        """Test saving a transaction to the database"""
        # Sample transaction data
        transaction_data = {
            'amount': 1250.75,
            'merchant_id': 'merchant_123',
            'device_id': 'device_456',
            'behavior_score': 0.85,
            'time': '2023-05-15T14:30:00Z'
        }
        
        # Sample prediction result
        prediction_result = {
            'prediction': 'Legit',
            'probability': 0.15
        }
        
        # Save the transaction
        save_transaction(transaction_data, prediction_result)
        
        # Verify the transaction was saved
        conn = sqlite3.connect(self.test_db_file)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM transactions")
        count = cursor.fetchone()[0]
        self.assertEqual(count, 1, "One transaction should be saved")
        
        # Check the saved data
        cursor.execute("""
            SELECT amount, merchant_id, device_id, behavior_score, time, prediction, probability
            FROM transactions
        """)
        row = cursor.fetchone()
        
        self.assertEqual(row[0], 1250.75)
        self.assertEqual(row[1], 'merchant_123')
        self.assertEqual(row[2], 'device_456')
        self.assertEqual(row[3], 0.85)
        self.assertEqual(row[4], '2023-05-15T14:30:00Z')
        self.assertEqual(row[5], 'Legit')
        self.assertEqual(row[6], 0.15)
        
        conn.close()

    def test_multiple_transactions(self):
        """Test saving multiple transactions"""
        # Sample transaction data
        transactions = [
            {
                'amount': 1250.75,
                'merchant_id': 'merchant_123',
                'device_id': 'device_456',
                'behavior_score': 0.85,
                'time': '2023-05-15T14:30:00Z'
            },
            {
                'amount': 5000.00,
                'merchant_id': 'merchant_789',
                'device_id': 'device_321',
                'behavior_score': 0.25,
                'time': '2023-05-15T22:15:00Z'
            }
        ]
        
        # Sample prediction results
        prediction_results = [
            {
                'prediction': 'Legit',
                'probability': 0.15
            },
            {
                'prediction': 'Fraud',
                'probability': 0.85
            }
        ]
        
        # Save the transactions
        for i in range(len(transactions)):
            save_transaction(transactions[i], prediction_results[i])
        
        # Verify the transactions were saved
        conn = sqlite3.connect(self.test_db_file)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM transactions")
        count = cursor.fetchone()[0]
        self.assertEqual(count, 2, "Two transactions should be saved")
        
        conn.close()


if __name__ == '__main__':
    unittest.main()