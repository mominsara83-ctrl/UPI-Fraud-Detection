import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, precision_recall_curve
from sklearn.utils.class_weight import compute_class_weight
import xgboost as xgb
import lightgbm as lgb
import shap
import warnings
warnings.filterwarnings('ignore')

# Set random seed for reproducibility
np.random.seed(42)

def load_and_clean_data(file_path):
    """Load and clean the dataset"""
    print("Loading dataset...")
    df = pd.read_csv(file_path)
    
    print(f"Dataset shape: {df.shape}")
    print(f"Missing values:\n{df.isnull().sum()}")
    
    # Handle missing values
    df = df.dropna()
    
    # Ensure correct data types
    df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
    df['behavior_score'] = pd.to_numeric(df['behavior_score'], errors='coerce')
    df['is_fraud'] = pd.to_numeric(df['is_fraud'], errors='coerce')
    
    # Drop rows with invalid values
    df = df.dropna()
    
    # Convert time column to datetime
    df['time'] = pd.to_datetime(df['time'])
    
    print(f"Dataset shape after cleaning: {df.shape}")
    print(f"Fraud distribution:\n{df['is_fraud'].value_counts()}")
    
    return df

def encode_categorical_features(df):
    """Encode categorical columns"""
    print("Encoding categorical features...")
    
    # Create copies to avoid modifying original data
    df_encoded = df.copy()
    
    # Label encode merchant_id and device_id
    merchant_encoder = LabelEncoder()
    device_encoder = LabelEncoder()
    
    df_encoded['merchant_id_encoded'] = merchant_encoder.fit_transform(df['merchant_id'])
    df_encoded['device_id_encoded'] = device_encoder.fit_transform(df['device_id'])
    
    # Save encoders for future use
    joblib.dump(merchant_encoder, 'models/merchant_encoder.pkl')
    joblib.dump(device_encoder, 'models/device_encoder.pkl')
    
    return df_encoded

def engineer_features(df):
    """Generate engineered features"""
    print("Engineering features...")
    
    df_engineered = df.copy()
    
    # Extract time-based features
    df_engineered['transaction_hour'] = df_engineered['time'].dt.hour
    df_engineered['transaction_dayofweek'] = df_engineered['time'].dt.dayofweek
    df_engineered['transaction_day'] = df_engineered['time'].dt.day
    df_engineered['transaction_month'] = df_engineered['time'].dt.month
    
    # Time of day categories
    def categorize_time_of_day(hour):
        if 6 <= hour < 12:
            return 'morning'
        elif 12 <= hour < 18:
            return 'afternoon'
        elif 18 <= hour < 24:
            return 'evening'
        else:
            return 'night'
    
    df_engineered['time_of_day'] = df_engineered['transaction_hour'].apply(categorize_time_of_day)
    
    # Encode time_of_day
    time_of_day_encoder = LabelEncoder()
    df_engineered['time_of_day_encoded'] = time_of_day_encoder.fit_transform(df_engineered['time_of_day'])
    joblib.dump(time_of_day_encoder, 'models/time_of_day_encoder.pkl')
    
    # Merchant risk score (based on historical fraud rate per merchant)
    merchant_fraud_rate = df_engineered.groupby('merchant_id')['is_fraud'].mean()
    df_engineered['merchant_risk_score'] = df_engineered['merchant_id'].map(merchant_fraud_rate)
    
    # Device frequency (how often a device is used)
    device_frequency = df_engineered['device_id'].value_counts()
    df_engineered['device_frequency'] = df_engineered['device_id'].map(device_frequency)
    
    # Amount-based features
    df_engineered['amount_log'] = np.log1p(df_engineered['amount'])
    
    # Behavior score categories
    df_engineered['behavior_category'] = pd.cut(df_engineered['behavior_score'], 
                                               bins=[0, 0.3, 0.7, 1.0], 
                                               labels=['risky', 'normal', 'safe'])
    behavior_encoder = LabelEncoder()
    df_engineered['behavior_category_encoded'] = behavior_encoder.fit_transform(df_engineered['behavior_category'])
    joblib.dump(behavior_encoder, 'models/behavior_encoder.pkl')
    
    print(f"Dataset shape after feature engineering: {df_engineered.shape}")
    
    return df_engineered

def prepare_features_and_target(df):
    """Prepare features and target variables"""
    print("Preparing features and target...")
    
    # Select features for training
    feature_columns = [
        'amount', 'amount_log', 'behavior_score', 'merchant_id_encoded', 
        'device_id_encoded', 'transaction_hour', 'transaction_dayofweek',
        'transaction_day', 'transaction_month', 'time_of_day_encoded',
        'merchant_risk_score', 'device_frequency', 'behavior_category_encoded'
    ]
    
    # Handle any missing values in engineered features
    df = df[feature_columns + ['is_fraud']].dropna()
    
    X = df[feature_columns]
    y = df['is_fraud']
    
    print(f"Feature matrix shape: {X.shape}")
    print(f"Target vector shape: {y.shape}")
    print(f"Class distribution:\n{y.value_counts()}")
    
    return X, y

def split_data(X, y, test_size=0.2):
    """Split data with stratification"""
    print("Splitting data...")
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42, stratify=y
    )
    
    print(f"Training set size: {X_train.shape[0]}")
    print(f"Test set size: {X_test.shape[0]}")
    print(f"Training class distribution:\n{y_train.value_counts()}")
    
    return X_train, X_test, y_train, y_test

def train_model(X_train, y_train):
    """Train XGBoost and LightGBM models"""
    print("Training models...")
    
    # Compute class weights for imbalanced classes
    classes = np.unique(y_train)
    class_weights = compute_class_weight('balanced', classes=classes, y=y_train)
    class_weight_dict = dict(zip(classes, class_weights))
    
    print(f"Class weights: {class_weight_dict}")
    
    # Train XGBoost model
    print("Training XGBoost model...")
    xgb_model = xgb.XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=class_weight_dict[1] / class_weight_dict[0],
        random_state=42,
        n_jobs=-1
    )
    xgb_model.fit(X_train, y_train)
    
    # Train LightGBM model
    print("Training LightGBM model...")
    lgb_model = lgb.LGBMClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )
    lgb_model.fit(X_train, y_train)
    
    return xgb_model, lgb_model

def evaluate_model(model, X_test, y_test, model_name):
    """Evaluate model performance"""
    print(f"\nEvaluating {model_name} model...")
    
    # Predictions
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    # Metrics
    auc = roc_auc_score(y_test, y_pred_proba)
    
    # Precision@k (precision at top 10% of predictions)
    k = int(len(y_test) * 0.1)
    top_k_indices = np.argsort(y_pred_proba)[::-1][:k]
    precision_at_k = np.mean(y_test.iloc[top_k_indices])
    
    # Classification report
    report = classification_report(y_test, y_pred, output_dict=True)
    
    print(f"{model_name} Results:")
    print(f"AUC: {auc:.4f}")
    print(f"Precision@k (top 10%): {precision_at_k:.4f}")
    print(f"Precision: {report['1']['precision']:.4f}")
    print(f"Recall: {report['1']['recall']:.4f}")
    print(f"F1-score: {report['1']['f1-score']:.4f}")
    
    return {
        'auc': auc,
        'precision_at_k': precision_at_k,
        'precision': report['1']['precision'],
        'recall': report['1']['recall'],
        'f1_score': report['1']['f1-score'],
        'y_pred': y_pred,
        'y_pred_proba': y_pred_proba
    }

def plot_confusion_matrix(y_test, y_pred, model_name):
    """Plot confusion matrix"""
    plt.figure(figsize=(8, 6))
    cm = confusion_matrix(y_test, y_pred)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=['Legit', 'Fraud'], 
                yticklabels=['Legit', 'Fraud'])
    plt.title(f'Confusion Matrix - {model_name}')
    plt.ylabel('Actual')
    plt.xlabel('Predicted')
    plt.tight_layout()
    plt.savefig(f'figures/confusion_matrix_{model_name.lower()}.png', dpi=300, bbox_inches='tight')
    plt.close()

def plot_shap_summary(model, X_train, model_name):
    """Plot SHAP summary"""
    print(f"Generating SHAP summary plot for {model_name}...")
    
    try:
        # Create SHAP explainer
        explainer = shap.TreeExplainer(model)
        sample_data = X_train.sample(min(1000, len(X_train)), random_state=42)
        shap_values = explainer.shap_values(sample_data)
        
        # Save explainer
        joblib.dump(explainer, f'models/explainer_{model_name.lower()}.pkl')
        
        # Plot summary
        plt.figure(figsize=(10, 8))
        if isinstance(shap_values, list):
            shap.summary_plot(shap_values[1], sample_data, show=False)
        else:
            shap.summary_plot(shap_values, sample_data, show=False)
        plt.tight_layout()
        plt.savefig(f'figures/shap_summary_{model_name.lower()}.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"SHAP explainer saved as models/explainer_{model_name.lower()}.pkl")
        print(f"SHAP summary plot saved as figures/shap_summary_{model_name.lower()}.png")
    except Exception as e:
        print(f"Warning: Could not generate SHAP plots - {str(e)}")

def main():
    """Main function to run the complete training pipeline"""
    # Create directories if they don't exist
    import os
    os.makedirs('models', exist_ok=True)
    os.makedirs('figures', exist_ok=True)
    
    print("Starting UPI Fraud Detection Model Training Pipeline")
    print("=" * 50)
    
    # 1. Load and clean data
    df = load_and_clean_data('data/upi_transactions.csv')
    
    # 2. Encode categorical features
    df_encoded = encode_categorical_features(df)
    
    # 3. Engineer features
    df_engineered = engineer_features(df_encoded)
    
    # 4. Prepare features and target
    X, y = prepare_features_and_target(df_engineered)
    
    # 5. Split data
    X_train, X_test, y_train, y_test = split_data(X, y)
    
    # 6. Train models
    xgb_model, lgb_model = train_model(X_train, y_train)
    
    # 7. Evaluate models
    xgb_results = evaluate_model(xgb_model, X_test, y_test, "XGBoost")
    lgb_results = evaluate_model(lgb_model, X_test, y_test, "LightGBM")
    
    # 8. Select best model based on F1-score
    if xgb_results['f1_score'] >= lgb_results['f1_score']:
        best_model = xgb_model
        best_model_name = "XGBoost"
        best_results = xgb_results
        print(f"\nSelected best model: XGBoost (F1-score: {xgb_results['f1_score']:.4f})")
    else:
        best_model = lgb_model
        best_model_name = "LightGBM"
        best_results = lgb_results
        print(f"\nSelected best model: LightGBM (F1-score: {lgb_results['f1_score']:.4f})")
    
    # 9. Save best model
    joblib.dump(best_model, 'models/model.pkl')
    print(f"Best model saved as models/model.pkl")
    
    # 10. Generate plots (optional)
    try:
        plot_confusion_matrix(y_test, best_results['y_pred'], best_model_name)
        print(f"Confusion matrix saved as figures/confusion_matrix_{best_model_name.lower()}.png")
        
        plot_shap_summary(best_model, X_train, best_model_name)
    except Exception as e:
        print(f"Warning: Could not generate plots - {str(e)}")
    
    # 11. Log final metrics
    print("\n" + "=" * 50)
    print("FINAL MODEL PERFORMANCE")
    print("=" * 50)
    print(f"Model: {best_model_name}")
    print(f"AUC: {best_results['auc']:.4f}")
    print(f"Precision@k (top 10%): {best_results['precision_at_k']:.4f}")
    print(f"Precision: {best_results['precision']:.4f}")
    print(f"Recall: {best_results['recall']:.4f}")
    print(f"F1-score: {best_results['f1_score']:.4f}")
    
    print("\nTraining pipeline completed successfully!")

if __name__ == "__main__":
    main()