import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
import pandas as pd

# Create a simple model for demonstration
def create_sample_model():
    # Create sample data
    np.random.seed(42)
    n_samples = 1000
    
    # Generate sample features
    amount = np.random.lognormal(5, 1, n_samples)
    behavior_score = np.random.beta(2, 5, n_samples)
    merchant_id_numeric = np.random.randint(1, 1000, n_samples)
    device_id_numeric = np.random.randint(1, 5000, n_samples)
    hour = np.random.randint(0, 24, n_samples)
    
    # Create target variable with some logic
    is_fraud = (
        (amount > 5000) |
        (behavior_score < 0.3) |
        ((hour > 22) & (amount > 1000)) |
        (np.random.random(n_samples) < 0.05)  # 5% random noise
    ).astype(int)
    
    # Combine features
    X = np.column_stack([amount, behavior_score, merchant_id_numeric, device_id_numeric, hour])
    
    # Train a simple model
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X, is_fraud)
    
    # Save the model
    joblib.dump(model, 'models/model.pkl')
    print("Sample model created and saved as models/model.pkl")

if __name__ == "__main__":
    create_sample_model()