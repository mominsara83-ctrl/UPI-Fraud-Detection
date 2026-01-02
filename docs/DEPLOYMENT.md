# Deployment Guide

This document provides instructions for deploying the UPI Fraud Detection system to various platforms including Docker, Render, Vercel, and Google Cloud Run.

## Table of Contents
- [Docker Deployment](#docker-deployment)
- [Docker Compose](#docker-compose)
- [Render Deployment](#render-deployment)
- [Vercel Deployment](#vercel-deployment)
- [Google Cloud Run Deployment](#google-cloud-run-deployment)
- [Kubernetes Deployment](#kubernetes-deployment)
- [Environment Variables](#environment-variables)
- [Health Checks and Readiness Probes](#health-checks-and-readiness-probes)
- [CI/CD Pipeline](#cicd-pipeline)

## Docker Deployment

### Building the Docker Images

```bash
# Build the main application
docker build -t upi-fraud-detector .

# Build the model server
docker build -f Dockerfile.model -t upi-model-server .
```

### Running with Docker

```bash
# Run the main application
docker run -p 5000:5000 \
  -e SECRET_KEY=your-secret-key \
  -e API_KEY=your-api-key \
  -e JWT_SECRET=your-jwt-secret \
  upi-fraud-detector

# Run the model server
docker run -p 5001:5001 \
  -e MODEL_PATH=/app/models/model.pkl \
  upi-model-server
```

## Docker Compose

The project includes a comprehensive `docker-compose.yml` file that sets up the entire system with:

- PostgreSQL database
- Redis for queue processing
- Main Flask application
- Model server
- Celery worker
- Queue monitor

### Running with Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down
```

## Render Deployment

The project includes a `render.yaml` configuration file for one-click deployment to Render.

### Steps:
1. Fork this repository to your GitHub account
2. Create a new Web Service on Render
3. Connect your forked repository
4. Set the environment variables in the Render dashboard
5. Deploy!

### Environment Variables for Render:
- `SECRET_KEY` - Flask secret key
- `API_KEY` - API key for authentication
- `JWT_SECRET` - Secret for JWT token generation
- `HMAC_SECRET` - Secret for webhook signature verification
- `RAZORPAY_WEBHOOK_SECRET` - Razorpay webhook secret
- `CASHFREE_WEBHOOK_SECRET` - Cashfree webhook secret

## Vercel Deployment

The project includes a `vercel.json` configuration file for deployment to Vercel.

### Steps:
1. Install the Vercel CLI: `npm install -g vercel`
2. Run `vercel` in the project directory
3. Follow the prompts to deploy

Note: Vercel deployment is primarily for the web frontend. For full backend functionality, use Docker or Render.

## Google Cloud Run Deployment

The project includes a `cloudbuild.yaml` configuration for deployment to Google Cloud Run.

### Prerequisites:
1. Install and configure the Google Cloud SDK
2. Enable the Cloud Run and Container Registry APIs

### Steps:
1. Set up authentication:
   ```bash
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```

2. Build and deploy:
   ```bash
   gcloud builds submit --config=cloudbuild.yaml
   ```

## Kubernetes Deployment

For production deployments, the project includes Kubernetes configuration files:

- `k8s-deployment.yaml` - Deployments and services
- `k8s-secrets.yaml` - Secret management
- `k8s-pvc.yaml` - Persistent volume claims

### Steps:
1. Configure kubectl to point to your cluster
2. Create secrets:
   ```bash
   kubectl apply -f k8s-secrets.yaml
   ```
3. Create persistent volumes:
   ```bash
   kubectl apply -f k8s-pvc.yaml
   ```
4. Deploy the application:
   ```bash
   kubectl apply -f k8s-deployment.yaml
   ```

## Environment Variables

The application requires several environment variables for secure operation:

| Variable | Description | Required |
|----------|-------------|----------|
| `SECRET_KEY` | Flask secret key for session management | Yes |
| `API_KEY` | API key for endpoint authentication | Yes |
| `JWT_SECRET` | Secret for JWT token signing | Yes |
| `HMAC_SECRET` | Secret for webhook signature verification | Yes |
| `RAZORPAY_WEBHOOK_SECRET` | Razorpay webhook secret | Yes |
| `CASHFREE_WEBHOOK_SECRET` | Cashfree webhook secret | Yes |
| `ALLOWED_ORIGINS` | CORS allowed origins (comma-separated) | No |
| `USE_POSTGRES` | Whether to use PostgreSQL (true/false) | No |
| `DATABASE_URL_PROD` | PostgreSQL connection string | If USE_POSTGRES=true |
| `REDIS_HOST` | Redis host | No |
| `REDIS_PORT` | Redis port | No |
| `MODEL_PATH` | Path to the ML model file | Yes |
| `EXPLAINER_PATH` | Path to the SHAP explainer file | Yes |

## Health Checks and Readiness Probes

All services include health check endpoints:

- Main application: `GET /health`
- Model server: `GET /health`
- Webhooks: `GET /api/health`

These endpoints return a JSON response with service status information and are used by container orchestration platforms for health monitoring.

## CI/CD Pipeline

The project includes a GitHub Actions workflow in `.github/workflows/deploy.yml` that:

1. Runs tests on every push
2. Builds and pushes Docker images on pushes to main/master
3. Deploys to Render, Vercel, and Google Cloud Run

### Setting up CI/CD:

1. Add the following secrets to your GitHub repository:
   - `RENDER_DEPLOY_HOOK_URL` - Render deployment hook URL
   - `VERCEL_TOKEN` - Vercel authentication token
   - `VERCEL_ORG_ID` - Vercel organization ID
   - `VERCEL_PROJECT_ID` - Vercel project ID
   - `GCP_SA_KEY` - Google Cloud service account key (JSON)

2. Push to the main branch to trigger deployment

## Persistent Storage

The Docker Compose setup includes persistent volumes for:

- PostgreSQL database data
- ML model files

When deploying to cloud platforms, ensure you configure persistent storage for:
- Database files
- Model files
- Logs (if needed)

For Kubernetes, PersistentVolumeClaims are defined in `k8s-pvc.yaml`.