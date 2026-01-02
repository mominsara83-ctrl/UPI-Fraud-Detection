# UPI Fraud Detection System

A full-stack web application for detecting and visualizing potential fraud in UPI (Unified Payments Interface) transactions using machine learning.

## Features

- Real-time fraud detection for UPI transactions
- Batch processing of multiple transactions
- Interactive dashboard with visualizations
- Dark/light theme support
- Explainable AI with SHAP values
- User feedback collection for model improvement
- RESTful API for integration
- Support for both SQLite (development) and PostgreSQL (production)
- Docker containerization support
- Webhook integration with payment providers (Razorpay/Cashfree)
- Redis queue for asynchronous fraud scoring
- Celery worker for background processing
- Dedicated model server with caching and auto-reload
- SQLAlchemy ORM for database management
- Automated model retraining with feedback data
- Professional fintech-grade dashboard with real-time updates
- Comprehensive test suite

## Directory Structure

```
upi-fraud-detection/
├── backend/              # Flask API, ML model, database logic
├── frontend/             # HTML templates, static assets, JS scripts
├── ml/                   # Notebooks, data, model files, feature pipeline
├── config/               # Environment config, constants, API keys
├── docs/                 # Documentation
├── tests/                # Unit and integration tests
├── templates/            # HTML templates
├── static/               # CSS, JavaScript, images
├── models/               # Trained ML models (.pkl files)
├── data/                 # Training and test data
├── utils/                # Utility functions
├── app.py                # Main Flask application entry point
├── test_run.py           # Preferred local development runner (handles environment vars)
├── test_app.py           # Automated unit tests for the application
├── model_server.py       # Dedicated model server microservice
├── retrain.py            # Scheduled retraining job
├── check_imports.py      # Environment verification script
├── requirements.txt      # Python dependencies
├── Makefile              # Build and deployment commands
├── Dockerfile            # Containerization for main app
├── Dockerfile.model      # Containerization for model server
├── docker-compose.yml    # Multi-container setup
└── README.md             # This file
```

## Technology Stack

- **Backend**: Python, Flask, XGBoost, LightGBM, SHAP
- **Frontend**: HTML, CSS, JavaScript, Bootstrap 5, Chart.js
- **Real-time Updates**: Socket.IO
- **Database**: SQLite (development), PostgreSQL (production), SQLAlchemy ORM
- **Queue**: Redis for asynchronous processing
- **Worker**: Celery for background task processing
- **Model Server**: Dedicated Flask microservice with Pydantic validation
- **Deployment**: Docker, Render, Vercel, Google Cloud Run

## Prerequisites

Before you begin, ensure you have the following installed on your machine:

- **Git**: For version control and cloning the repository.
- **Python 3.9+**: The project relies on recent machine learning libraries and Python 3.9 or higher is recommended.
- **Redis**: Required for the Celery task queue and asynchronous processing. 
  - *Windows*: You can use [Redis for Windows](https://github.com/tporadowski/redis/releases) or run it via WSL.
  - *Linux/Mac*: Usually available via `apt install redis` or `brew install redis`.
- **(Optional) Docker**: If you prefer running the entire stack (Postgres, Redis, App) in containers.

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/upi-fraud-detection.git
   cd upi-fraud-detection
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   cp config/.env.example .env
   # Edit .env file with your configuration
   ```

## Usage

### Local Development (Recommended)

To run the application locally without SSL/HTTPS issues and with all environment variables correctly set:

1. Start the complete application in one command:
   ```bash
   python test_run.py
   ```
   *Note: This script automatically sets `FLASK_ENV=development`, disables mandatory HTTPS, and sets up mock API keys for local testing.*

### Manual Development Setup

If you prefer to start components individually:

1. Run the main Flask application:
   ```bash
   # Sets environment variables and runs the app on port 5000
   export FLASK_ENV=development
   python app.py
   ```

2. In a separate terminal, run the model server:
   ```bash
   # Starts the model scoring service on port 5001
   python model_server.py
   ```

3. In another terminal, run the Celery worker (requires Redis):
   ```bash
   make run-celery
   ```

4. Visit `http://127.0.0.1:5010` (if using `test_run.py`) or `http://localhost:5000` (if using `app.py`) in your browser.

### Production

1. For PostgreSQL database, set environment variable:
   ```bash
   export USE_POSTGRES=true
   ```

2. Run with Docker:
   ```bash
   docker-compose up --build
   ```

## Makefile Commands

- `make run` - Start the Flask development server
- `make run-model` - Start the model server
- `make run-worker` - Start the fraud scoring worker (legacy)
- `make run-celery` - Start the Celery worker
- `make run-monitor` - Start the queue monitor
- `make run-retrain` - Run the scheduled retraining job
- `make test` - Run unit tests
- `make retrain` - Retrain the machine learning model
- `make lint` - Run code linting
- `make deploy` - Deploy the application
- `make install` - Install dependencies
- `make clean` - Clean up temporary files

## API Endpoints

### Main Application
- `GET /` - Main application page
- `GET /dashboard` - Professional dashboard page
- `POST /predict` - Single transaction fraud prediction
- `POST /batch_predict` - Batch transaction fraud prediction
- `POST /explain` - Explanation of prediction factors
- `POST /feedback` - User feedback collection (legacy)
- `POST /api/feedback` - User feedback collection with database storage
- `POST /retrain` - Model retraining with feedback data
- `POST /api/retrain` - Manual retraining trigger from admin panel
- `GET /stats` - Get fraud statistics
- `GET /api/stats` - Get feedback statistics and model accuracy trend
- `GET /recent` - Get recent transactions

### Webhooks
- `POST /api/webhook/razorpay` - Handle Razorpay webhook events
- `POST /api/webhook/cashfree` - Handle Cashfree webhook events
- `GET /api/health` - Health check for webhook and queue connectivity
- `POST /api/mock/webhook-test` - Mock endpoint for testing webhook integration

### Model Server
- `POST /score` - Score transactions with fraud probability
- `POST /explain` - Get detailed feature impact analysis
- `GET /health` - Health check for model server

## Dashboard Features

The professional fintech-grade dashboard ([/dashboard](file://c:\Users\SATISH\OneDrive\Desktop\final_year_projects\upi-fraud-detection\templates\dashboard.html)) includes:

1. **Real-time Transaction Stream**: Live updates with fraud probability indicators
2. **Confidence Score Bar**: Green/yellow/red gradient visualization
3. **Advanced Filtering**: Filter by merchant, device, amount, and time
4. **Data Visualizations**:
   - Pie charts for fraud vs legit ratio
   - Line graphs for fraud trends
5. **Feedback System**: "Mark Incorrect" buttons for user feedback
6. **Model Information**: Version and performance badges
7. **Responsive Design**: Works on all device sizes
8. **Dark/Light Theme**: Toggle between themes

## Database Models

The system uses SQLAlchemy ORM with the following models:

### transactions_raw
Stores raw incoming webhook data:
- id (Integer, Primary Key)
- transaction_id (String, Unique)
- amount (Float)
- merchant_id (String)
- device_id (String)
- payment_method (String)
- customer_hash (String)
- timestamp (DateTime)
- status (String)
- created_at (DateTime)
- updated_at (DateTime)

### transactions_scored
Stores transactions with fraud predictions:
- id (Integer, Primary Key)
- transaction_id (String, Unique)
- amount (Float)
- merchant_id (String)
- device_id (String)
- behavior_score (Float)
- time (DateTime)
- fraud_probability (Float)
- prediction (String)
- model_version (String)
- features_ranked (Text - JSON string)
- created_at (DateTime)
- updated_at (DateTime)

### feedback
Stores user feedback on predictions:
- id (Integer, Primary Key)
- transaction_id (String)
- true_label (String - 'Fraud' or 'Legit')
- user_id (String, Optional)
- feedback_timestamp (DateTime)
- created_at (DateTime)

### models_metadata
Stores model metadata:
- id (Integer, Primary Key)
- model_version (String, Unique)
- accuracy (Float)
- precision (Float, Optional)
- recall (Float, Optional)
- f1_score (Float, Optional)
- training_date (DateTime)
- training_data_size (Integer)
- features_used (Text - JSON string)
- created_at (DateTime)
- updated_at (DateTime)

## Webhook Integration

The system supports webhooks from payment providers like Razorpay and Cashfree:

1. Configure webhook URLs in your payment provider dashboard:
   - Razorpay: `https://your-domain.com/api/webhook/razorpay`
   - Cashfree: `https://your-domain.com/api/webhook/cashfree`

2. Set the webhook secrets in your environment variables:
   ```bash
   RAZORPAY_WEBHOOK_SECRET=your_razorpay_secret
   CASHFREE_WEBHOOK_SECRET=your_cashfree_secret
   ```

3. The system will:
   - Verify HMAC signatures for security
   - Normalize incoming payloads to a standard schema
   - Enqueue transactions in Redis for asynchronous fraud scoring
   - Process transactions using the ML model

## Model Server

The dedicated model server microservice provides:

1. **Validation**: Uses Pydantic for request validation
2. **Caching**: Caches model files in memory
3. **Auto-reload**: Automatically reloads models when files change
4. **Explainability**: Provides SHAP-based feature impact analysis
5. **Health Checks**: Monitors model and explainer status

### Endpoints

- `POST /score` - Accepts normalized features and returns prediction with probability
- `POST /explain` - Provides detailed feature impact analysis using SHAP
- `GET /health` - Returns model server status and version information

## Background Processing

The system uses Celery workers to process transactions asynchronously:

1. Transactions are enqueued in Redis when received via webhooks
2. Celery workers consume from the queue
3. Workers extract features using the feature engineering pipeline
4. Workers send transactions to the model server for scoring
5. Results are stored in the database
6. Failed tasks are retried automatically

## Automated Model Retraining

The system includes an automated retraining mechanism:

1. **Scheduled Retraining**: [retrain.py](file://c:\Users\SATISH\OneDrive\Desktop\final_year_projects\upi-fraud-detection\retrain.py) script that:
   - Merges feedback table data with previous training set
   - Retrains the best model
   - Validates performance
   - Promotes new model version if improved (model_vX.pkl)
   - Stores changelog in [ml/metadata.json](file://c:\Users\SATISH\OneDrive\Desktop\final_year_projects\upi-fraud-detection\ml\metadata.json)
   - Notifies via console log or webhook

2. **Manual Trigger**: Admins can trigger retraining via:
   ```bash
   curl -X POST http://localhost:5000/api/retrain
   ```

3. **Metadata Tracking**: All model versions and performance metrics are stored in [ml/metadata.json](file://c:\Users\SATISH\OneDrive\Desktop\final_year_projects\upi-fraud-detection\ml\metadata.json)

## User Feedback System

Users can provide feedback on predictions through the API:

1. **Feedback Collection**: 
   ```bash
   curl -X POST http://localhost:5000/api/feedback \
     -H "Content-Type: application/json" \
     -d '{"transaction_id": "txn_123", "true_label": "Fraud", "user_id": "user_456"}'
   ```

2. **Statistics Retrieval**:
   ```bash
   curl http://localhost:5000/api/stats
   ```

3. When feedback is received, a retraining job is automatically triggered

## Testing Webhooks

Use the mock endpoint to test webhook integration:

```bash
curl -X POST http://localhost:5000/api/mock/webhook-test \
  -H "Content-Type: application/json" \
  -d '{"provider": "razorpay", "amount": 1250.75, "merchant_id": "merchant_123"}'
```

## Testing Model Server

Test the model server endpoints:

```bash
# Health check
curl http://localhost:5001/health

# Score endpoint (example with sample features)
curl -X POST http://localhost:5001/score \
  -H "Content-Type: application/json" \
  -d '{"features": [1250.75, 7.13, 0.85, 123456, 789012, 14, 1, 15, 5, 1, 0.05, 100, 2], "transaction_id": "test_123"}'

# Explain endpoint
curl -X POST http://localhost:5001/explain \
  -H "Content-Type: application/json" \
  -d '{"features": [1250.75, 7.13, 0.85, 123456, 789012, 14, 1, 15, 5, 1, 0.05, 100, 2], "transaction_id": "test_123"}'
```

## Queue Monitoring

The system includes a queue monitor that logs queue lengths:

```
[2023-05-15 14:30:00] Queue Status - Main: 0, Fraud: 5
[2023-05-15 14:30:05] Queue Status - Main: 0, Fraud: 3
```

## Testing

### Automated Tests
Run the core application tests to verify endpoints:
```bash
python test_app.py
```

### Advanced Test Suite
Run the full pytest suite for deep verification:
```bash
make test
```

Or run individual test modules:
```bash
python -m pytest tests/test_api.py -v
python -m pytest tests/test_model.py -v
python -m pytest tests/test_database.py -v
python -m pytest tests/test_model_server.py -v
python -m pytest tests/test_feedback_api.py -v
python -m pytest tests/test_retrain.py -v
python -m pytest tests/test_dashboard.py -v
```

## Deployment

### Docker

Build and run with Docker:
```bash
# Build the images
docker build -t upi-fraud-detector .
docker build -f Dockerfile.model -t upi-model-server .

# Run the containers
docker run -p 5000:5000 upi-fraud-detector
docker run -p 5001:5001 upi-model-server
```

### Docker Compose

For a complete multi-service setup:
```bash
docker-compose up --build
```

This starts:
- PostgreSQL database
- Redis queue
- Main Flask application
- Model server
- Celery worker
- Queue monitor

### Render

1. Push code to GitHub
2. Connect Render to your repository
3. Set environment variables in Render dashboard:
   - `SECRET_KEY` - Flask secret key
   - `API_KEY` - API authentication key
   - `JWT_SECRET` - JWT token secret
   - `HMAC_SECRET` - Webhook signature secret
   - `RAZORPAY_WEBHOOK_SECRET` - Razorpay webhook secret
   - `CASHFREE_WEBHOOK_SECRET` - Cashfree webhook secret
4. Deploy!

### Vercel

1. Install Vercel CLI:
   ```bash
   npm install -g vercel
   ```

2. Deploy:
   ```bash
   vercel
   ```

### Google Cloud Run

1. Build and push Docker image:
   ```bash
   gcloud builds submit --config=cloudbuild.yaml
   ```

### Kubernetes

Deploy to Kubernetes cluster:
```bash
# Create secrets
kubectl apply -f k8s-secrets.yaml

# Create persistent volumes
kubectl apply -f k8s-pvc.yaml

# Deploy services
kubectl apply -f k8s-deployment.yaml
```

### Environment Variables

Required environment variables:
- `SECRET_KEY` - Flask secret key for session management
- `API_KEY` - API key for endpoint authentication
- `JWT_SECRET` - Secret for JWT token generation
- `HMAC_SECRET` - Secret for webhook signature verification
- `RAZORPAY_WEBHOOK_SECRET` - Razorpay webhook secret
- `CASHFREE_WEBHOOK_SECRET` - Cashfree webhook secret

See [config/.env.example](config/.env.example) for a complete list.

### Health Checks

All services include health check endpoints:
- Main application: `GET /health`
- Model server: `GET /health`
- Webhooks: `GET /api/health`

### CI/CD Pipeline

The project includes GitHub Actions for automated testing and deployment:
- Tests run on every push
- Docker images built and pushed on main branch updates
- Automatic deployment to Render, Vercel, and Google Cloud Run

See [.github/workflows/deploy.yml](.github/workflows/deploy.yml) for details.

For comprehensive deployment instructions, see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Monitoring

The system includes comprehensive monitoring capabilities:

### Metrics Collection
- **Transaction Throughput**: Track transaction volume and rate
- **Model Performance**: Monitor latency and failure rates
- **Data Drift Detection**: Identify feature distribution changes

### Logging
- Structured JSON logging for all events
- Info, warning, and error level logs
- Context-rich log entries with additional data

### Monitoring Endpoints
- `GET /admin/monitor` - View service health and last 100 logs (Main App)
- `GET /metrics` - Prometheus metrics endpoint for monitoring stacks (Main App)
- `GET /api/health` - Webhook connectivity and queue health
- `GET /health` - Model server microservice health check (at port 5001)

### Prometheus Integration
The system exposes Prometheus metrics for integration with monitoring stacks:
- Transaction counters (`fraud_detection_transactions_total`)
- Model latency histograms (`fraud_detection_prediction_latency_seconds`)
- Failure counters (`fraud_detection_errors_total`)
- Feature drift gauges (`fraud_detection_feature_drift`)

See [docs/MONITORING.md](docs/MONITORING.md) for detailed monitoring documentation.

## Documentation

- [Architecture](docs/architecture.md)
- [API Documentation](docs/API.md)
- [Privacy Policy](docs/privacy.md)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- XGBoost for machine learning
- SHAP for explainable AI
- Flask for web framework
- Chart.js for data visualization
- Redis for queue management
- Celery for background task processing
- Pydantic for data validation
- SQLAlchemy for ORM
- Bootstrap for responsive design
- Socket.IO for real-time updates