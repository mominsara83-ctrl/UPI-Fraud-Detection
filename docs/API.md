# API Documentation

## Overview

The UPI Fraud Detection API provides endpoints for fraud prediction, batch processing, explanation, feedback collection, model retraining, and monitoring.

## Base URL

```
http://localhost:5000/api/v1
```

## Authentication

All API endpoints require an API key in the `Authorization` header:

```
Authorization: Bearer YOUR_API_KEY
```

## Endpoints

### 1. Single Transaction Prediction

**POST** `/predict`

Predict fraud probability for a single transaction.

#### Request Body
```json
{
  "amount": 1250.75,
  "merchant_id": "merchant_123",
  "device_id": "device_456",
  "behavior_score": 0.85,
  "time": "2023-05-15T14:30:00Z"
}
```

#### Response
```json
{
  "prediction": "Legit",
  "probability": 0.15,
  "top_features": [
    {
      "feature": "behavior_score",
      "contribution": -0.3,
      "explanation": "Normal behavior patterns suggest legitimate user activity"
    },
    {
      "feature": "amount",
      "contribution": 0.1,
      "explanation": "Moderate transaction amount"
    },
    {
      "feature": "time",
      "contribution": 0.05,
      "explanation": "Transactions at this hour are typical for legitimate users"
    }
  ]
}
```

### 2. Batch Transaction Prediction

**POST** `/batch_predict`

Process multiple transactions from a CSV file.

#### Request
- Form data with `file` parameter containing CSV file
- CSV format:
  ```
  amount,merchant_id,device_id,behavior_score,time
  1250.75,merchant_123,device_456,0.85,2023-05-15T14:30:00Z
  5000.00,merchant_789,device_321,0.25,2023-05-15T22:15:00Z
  ```

#### Response
- CSV file with predictions and probabilities

### 3. Prediction Explanation

**POST** `/explain`

Get detailed explanation of prediction factors.

#### Request Body
```json
{
  "amount": 1250.75,
  "merchant_id": "merchant_123",
  "device_id": "device_456",
  "behavior_score": 0.85,
  "time": "2023-05-15T14:30:00Z"
}
```

#### Response
```json
[
  {
    "feature": "behavior_score",
    "contribution": -0.3,
    "explanation": "Normal behavior patterns suggest legitimate user activity"
  },
  {
    "feature": "amount",
    "contribution": 0.1,
    "explanation": "Moderate transaction amount"
  },
  {
    "feature": "time",
    "contribution": 0.05,
    "explanation": "Transactions at this hour are typical for legitimate users"
  }
]
```

### 4. Feedback Collection

**POST** `/feedback`

Provide feedback on prediction accuracy.

#### Request Body
```json
{
  "amount": 1250.75,
  "merchant_id": "merchant_123",
  "device_id": "device_456",
  "behavior_score": 0.85,
  "time": "2023-05-15T14:30:00Z",
  "predicted_result": "Legit",
  "predicted_probability": 0.15,
  "actual_result": "Legit",
  "timestamp": "2023-05-15T14:35:00Z"
}
```

#### Response
```json
{
  "status": "success",
  "message": "Feedback recorded"
}
```

### 5. Model Retraining

**POST** `/retrain`

Retrain the model with collected feedback.

#### Response
```json
{
  "status": "success",
  "message": "Model retraining initiated",
  "original_size": 10000,
  "feedback_size": 500,
  "combined_size": 10500
}
```

### 6. Monitoring

**GET** `/admin/monitor`

View service health status and last 100 log entries.

#### Response
```json
{
  "health": {
    "status": "healthy",
    "timestamp": "2023-01-01T12:00:00Z",
    "transaction_metrics": {
      "total_transactions": 1250,
      "transactions_per_second": 2.5,
      "average_latency": 0.15
    },
    "model_metrics": {
      "average_latency": 0.15,
      "latency_95th_percentile": 0.25,
      "latency_99th_percentile": 0.35,
      "total_failures": 0,
      "failure_rate": 0.0
    },
    "data_drift_metrics": {
      "amount": {
        "current_mean": 1500.0,
        "previous_mean": 1450.0,
        "drift": 50.0,
        "sample_count": 1250
      }
    }
  },
  "logs": [
    {
      "timestamp": "2023-01-01T11:59:30Z",
      "level": "info",
      "message": "Transaction processed successfully",
      "data": {
        "latency": 0.123
      }
    }
  ]
}
```

### 7. Prometheus Metrics

**GET** `/metrics`

Prometheus metrics endpoint for monitoring system integration.

#### Response
```
# HELP upi_transactions_total Total number of transactions processed
# TYPE upi_transactions_total counter
upi_transactions_total 1250.0
# HELP model_latency_seconds Model prediction latency
# TYPE model_latency_seconds histogram
model_latency_seconds_bucket{le="0.005"} 0.0
model_latency_seconds_bucket{le="0.01"} 0.0
...
```

## Error Responses

All endpoints may return the following error responses:

- `400 Bad Request` - Invalid request data
- `401 Unauthorized` - Missing or invalid API key
- `500 Internal Server Error` - Server-side error

Example error response:
```json
{
  "error": "Missing required field: amount"
}
```