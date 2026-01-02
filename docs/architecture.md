# UPI Fraud Detection System Architecture

## Overview

The UPI Fraud Detection system is a full-stack web application that uses machine learning to predict and visualize potential fraud in UPI (Unified Payments Interface) transactions. The system consists of a Flask backend, a JavaScript frontend, and a machine learning pipeline.

## System Components

### 1. Frontend (HTML/CSS/JS)
- User interface for transaction input and result visualization
- Real-time fraud probability gauge
- Batch transaction processing
- Live transaction streaming
- Dark/light theme support

### 2. Backend (Flask API)
- RESTful API endpoints for fraud prediction
- Database integration for transaction storage
- Model serving and prediction
- Batch processing capabilities
- Feedback collection for model retraining

### 3. Machine Learning Pipeline
- Data preprocessing and feature engineering
- Model training (XGBoost/LightGBM)
- SHAP-based explainability
- Model evaluation and validation

### 4. Database
- SQLite for development
- PostgreSQL support for production

## Directory Structure

```
upi-fraud-detection/
├── backend/              # Flask API, ML model, database
├── frontend/             # HTML templates, static assets, JS scripts
├── ml/                   # Notebooks, data, model files, feature pipeline
├── config/               # Environment config, constants, API keys
├── docs/                 # Documentation
├── tests/                # Unit and integration tests
├── templates/            # HTML templates
├── static/               # CSS, JavaScript, images
├── models/               # Trained ML models
├── data/                 # Training and test data
├── utils/                # Utility functions
├── app.py                # Flask application entry point
├── requirements.txt      # Python dependencies
├── Makefile              # Build and deployment commands
├── Dockerfile            # Containerization
└── docker-compose.yml    # Multi-container setup
```

## Data Flow

1. **User Input**: Users enter transaction details via the web interface
2. **Feature Engineering**: Backend processes raw inputs into model features
3. **Prediction**: ML model predicts fraud probability
4. **Explanation**: SHAP values explain the prediction
5. **Storage**: Transaction and prediction stored in database
6. **Visualization**: Results displayed in dashboard
7. **Feedback**: Users can provide feedback for model improvement

## API Endpoints

- `POST /predict` - Single transaction fraud prediction
- `POST /batch_predict` - Batch transaction fraud prediction
- `POST /explain` - Explanation of prediction factors
- `POST /feedback` - User feedback collection
- `POST /retrain` - Model retraining with feedback data

## Deployment Options

- Render
- Vercel
- Google Cloud Run
- Docker containers

## Security Considerations

- Input validation and sanitization
- Environment-based configuration
- Secure API key management
- Database access controls