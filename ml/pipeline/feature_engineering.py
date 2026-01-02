"""
Feature engineering pipeline for UPI fraud detection
"""

import pandas as pd
import numpy as np
from datetime import datetime
import hashlib


def preprocess_data(df):
    """
    Preprocess raw transaction data and engineer features
    
    Args:
        df (pd.DataFrame): Raw transaction data
        
    Returns:
        pd.DataFrame: Processed data with engineered features
    """
    # Make a copy to avoid modifying the original dataframe
    data = df.copy()
    
    # Convert timestamp to datetime if it's not already
    if 'timestamp' in data.columns:
        data['timestamp'] = pd.to_datetime(data['timestamp'])
    elif 'time' in data.columns:
        data['timestamp'] = pd.to_datetime(data['time'])
    
    # Extract time-based features
    data['transaction_hour'] = data['timestamp'].dt.hour
    data['transaction_dayofweek'] = data['timestamp'].dt.dayofweek
    data['transaction_day'] = data['timestamp'].dt.day
    data['transaction_month'] = data['timestamp'].dt.month
    
    # Time of day categorization
    def categorize_time_of_day(hour):
        if 6 <= hour < 12:
            return 0  # morning
        elif 12 <= hour < 18:
            return 1  # afternoon
        elif 18 <= hour < 24:
            return 2  # evening
        else:
            return 3  # night
    
    data['time_of_day_encoded'] = data['transaction_hour'].apply(categorize_time_of_day)
    
    # Log transform of amount to handle skewness
    data['amount_log'] = np.log1p(data['amount'])
    
    # Encode categorical variables
    # For merchant_id and device_id, we'll use a simple hash-based encoding
    # In a production system, you might use target encoding or embedding layers
    def hash_encode(value, max_val=1000000):
        """Simple hash-based encoding"""
        return int(hashlib.md5(str(value).encode('utf-8')).hexdigest(), 16) % max_val
    
    data['merchant_id_encoded'] = data['merchant_id'].apply(hash_encode)
    data['device_id_encoded'] = data['device_id'].apply(hash_encode)
    
    # Merchant risk score (simplified - in a real app, this would be precomputed)
    # For demonstration, we'll assume some merchants are riskier
    data['merchant_risk_score'] = data['merchant_id'].apply(
        lambda x: 0.1 if 'fraud' in str(x).lower() else 0.05
    )
    
    # Device frequency (simplified - in a real app, this would be precomputed)
    # For demonstration, we'll assume some devices are used more frequently
    data['device_frequency'] = data['device_id'].apply(
        lambda x: 10 if len(str(x)) < 5 else 100
    )
    
    # Behavior score category encoding
    def categorize_behavior(score):
        if score < 0.3:
            return 0  # risky
        elif score < 0.7:
            return 1  # normal
        else:
            return 2  # safe
    
    data['behavior_category_encoded'] = data['behavior_score'].apply(categorize_behavior)
    
    return data


def create_features_for_prediction(transaction_data):
    """
    Create features for a single transaction prediction
    
    Args:
        transaction_data (dict): Transaction data with keys:
            - amount: Transaction amount
            - merchant_id: Merchant identifier
            - device_id: Device identifier
            - behavior_score: User behavior score
            - time: Transaction timestamp
            
    Returns:
        np.array: Feature array for model prediction
    """
    # Extract features from data
    amount = float(transaction_data.get('amount', 0))
    behavior_score = float(transaction_data.get('behavior_score', 0))
    merchant_id = transaction_data.get('merchant_id', '')
    device_id = transaction_data.get('device_id', '')
    time_str = transaction_data.get('time', '')
    
    # Convert merchant_id and device_id to numeric (simple hash approach)
    merchant_id_numeric = int(hashlib.md5(str(merchant_id).encode('utf-8')).hexdigest(), 16) % 1000000
    device_id_numeric = int(hashlib.md5(str(device_id).encode('utf-8')).hexdigest(), 16) % 1000000
    
    # Extract hour from time
    try:
        time_obj = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
        hour = time_obj.hour
        day_of_week = time_obj.weekday()
        day = time_obj.day
        month = time_obj.month
    except:
        hour = 12  # Default to noon if parsing fails
        day_of_week = 0
        day = 1
        month = 1
    
    # Time of day categorization
    if 6 <= hour < 12:
        time_of_day = 0  # morning
    elif 12 <= hour < 18:
        time_of_day = 1  # afternoon
    elif 18 <= hour < 24:
        time_of_day = 2  # evening
    else:
        time_of_day = 3  # night
    
    # Merchant risk score (simplified)
    merchant_risk_score = 0.1 if "fraud" in merchant_id.lower() else 0.05
    
    # Device frequency (simplified)
    device_frequency = 10 if len(device_id) < 5 else 100
    
    # Behavior score category (simplified encoding)
    if behavior_score < 0.3:
        behavior_category = 0  # risky
    elif behavior_score < 0.7:
        behavior_category = 1  # normal
    else:
        behavior_category = 2  # safe
    
    # Log amount
    amount_log = np.log1p(amount)
    
    # Create feature array with all engineered features
    features = np.array([[
        amount, amount_log, behavior_score, merchant_id_numeric, 
        device_id_numeric, hour, day_of_week, day, month, time_of_day,
        merchant_risk_score, device_frequency, behavior_category
    ]])
    
    return features


if __name__ == "__main__":
    # Example usage
    # Load data
    # df = pd.read_csv('data/upi_transactions.csv')
    # processed_df = preprocess_data(df)
    # processed_df.to_csv('data/preprocessed_upi_transactions.csv', index=False)
    pass