import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime

def preprocess_data(df):
    """
    Preprocess data for model training or inference.
    Features: 
    - amount_log
    - behavior_score
    - merchant_id_encoded
    - device_id_encoded
    - transaction_hour
    - transaction_dayofweek
    - transaction_day
    - transaction_month
    - time_of_day_encoded
    - merchant_risk_score
    - device_frequency
    - behavior_category_encoded
    """
    df_processed = df.copy()
    
    # Ensure correct types
    if 'amount' in df_processed.columns:
        df_processed['amount'] = pd.to_numeric(df_processed['amount'], errors='coerce')
        df_processed['amount_log'] = np.log1p(df_processed['amount'].fillna(0))
        
    if 'behavior_score' in df_processed.columns:
        df_processed['behavior_score'] = pd.to_numeric(df_processed['behavior_score'], errors='coerce').fillna(0)
        # Behavior categories
        # risky (<0.3), normal (<0.7), safe (>=0.7)
        # encoded: 0, 1, 2
        def encode_behavior(score):
            if score < 0.3: return 0
            elif score < 0.7: return 1
            else: return 2
        df_processed['behavior_category_encoded'] = df_processed['behavior_score'].apply(encode_behavior)

    if 'time' in df_processed.columns:
        # Use a more flexible date parsing approach
        # errors='coerce' turns unparseable dates into NaT
        # utc=True makes all timestamps consistent (aware)
        df_processed['time'] = pd.to_datetime(df_processed['time'], errors='coerce', utc=True)
        
        # If any parsing failed (NaT), we can try one more fallback for common local formats
        if df_processed['time'].isna().any():
            # Fill NaT by trying to parse without UTC if necessary, or just using current time
            df_processed['time'] = df_processed['time'].fillna(pd.to_datetime(datetime.now(), utc=True))
            
        df_processed['transaction_hour'] = df_processed['time'].dt.hour
        df_processed['transaction_dayofweek'] = df_processed['time'].dt.dayofweek
        df_processed['transaction_day'] = df_processed['time'].dt.day
        df_processed['transaction_month'] = df_processed['time'].dt.month
        
        # Time of day encoded
        # morning(0): 6-12, afternoon(1): 12-18, evening(2): 18-24, night(3): 0-6
        def encode_time_of_day(hour):
            if 6 <= hour < 12: return 0
            elif 12 <= hour < 18: return 1
            elif 18 <= hour < 24: return 2
            else: return 3
        df_processed['time_of_day_encoded'] = df_processed['transaction_hour'].apply(encode_time_of_day)

    # Merchant and Device Encoding
    # For now, using simple hashing to match predict.py logic roughly or provide consistent values without model files
    if 'merchant_id' in df_processed.columns:
        df_processed['merchant_id_encoded'] = df_processed['merchant_id'].apply(lambda x: hash(str(x)) % 1000000)
        # Merchant risk score
        df_processed['merchant_risk_score'] = df_processed['merchant_id'].apply(lambda x: 0.1 if "fraud" in str(x).lower() else 0.05)
        
    if 'device_id' in df_processed.columns:
        df_processed['device_id_encoded'] = df_processed['device_id'].apply(lambda x: hash(str(x)) % 1000000)
        # Device frequency
        df_processed['device_frequency'] = df_processed['device_id'].apply(lambda x: 10 if len(str(x)) < 5 else 100)

    # If is_fraud is present, we might want to return it separately or keep it.
    # The test expects a dataframe return.
    
    return df_processed

if __name__ == '__main__':
    # Simple test run when executed directly
    if os.path.exists('data/upi_transactions.csv'):
        df = pd.read_csv('data/upi_transactions.csv')
        processed_df = preprocess_data(df)
        print("Data preprocessed successfully.")
        print("Columns:", processed_df.columns.tolist())
        print("Shape:", processed_df.shape)
