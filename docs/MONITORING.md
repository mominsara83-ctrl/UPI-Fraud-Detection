# Monitoring System

This document describes the monitoring capabilities implemented in the UPI Fraud Detection system.

## Features

1. **Transaction Throughput Metrics**
   - Total transaction count
   - Transactions per second
   - Average latency

2. **Model Performance Monitoring**
   - Model latency tracking
   - Failure rate monitoring
   - Performance percentiles (95th, 99th)

3. **Data Drift Detection**
   - Feature distribution tracking
   - Drift detection for key features
   - Statistical analysis of feature changes

4. **Structured JSON Logging**
   - Info, warning, and error level logging
   - Context-rich log entries
   - Last 100 logs storage

5. **Prometheus Exporter**
   - Metrics endpoint for Prometheus scraping
   - Standard Prometheus metric types
   - Easy integration with monitoring stacks

6. **Admin Monitoring Dashboard**
   - Health status endpoint
   - Log viewing capabilities
   - Real-time metrics

## Implementation Details

### Metrics Collection

The system collects metrics through decorators and direct function calls:

```python
# Transaction metrics
@track_transaction_metrics
def predict():
    # Function logic here
    pass

# Feature drift tracking
track_feature_drift({
    'amount': data['amount'],
    'behavior_score': data['behavior_score']
})
```

### JSON Logging

All logs are formatted as JSON for easy parsing:

```json
{
  "timestamp": "2023-01-01T12:00:00Z",
  "level": "info",
  "message": "Transaction processed successfully",
  "module": "predict",
  "function": "predict",
  "line": 45,
  "extra_data": {
    "latency": 0.123,
    "endpoint": "predict"
  }
}
```

### Prometheus Metrics

The system exposes standard Prometheus metrics:

- `upi_transactions_total` - Counter for total transactions
- `model_latency_seconds` - Histogram for model latency
- `model_failures_total` - Counter for model failures
- `feature_drift` - Gauge for feature distribution drift

## Endpoints

### Main Application

- `GET /admin/monitor` - Health status and last 100 logs
- `GET /metrics` - Prometheus metrics endpoint

### Model Server

- `GET /admin/monitor` - Health status and last 100 logs
- `GET /metrics` - Prometheus metrics endpoint

## Usage

### Viewing Metrics

Access the admin monitoring endpoint:
```
GET /admin/monitor
Authorization: Bearer <your-api-key>
```

Response:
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

### Prometheus Integration

Configure Prometheus to scrape the metrics endpoint:

```yaml
scrape_configs:
  - job_name: 'upi-fraud-detector'
    static_configs:
      - targets: ['localhost:5000']
    metrics_path: '/metrics'
```

## Data Storage

Metrics are stored in-memory for development and testing. In production, consider:

1. Using Redis for distributed metric storage
2. Persisting metrics to a time-series database
3. Implementing proper log aggregation

## Extending Monitoring

To add new metrics:

1. Import the monitoring module:
   ```python
   from backend.monitoring import log_event, track_feature_drift
   ```

2. Add custom logging:
   ```python
   log_event('info', 'Custom event occurred', custom_field='value')
   ```

3. Track additional features:
   ```python
   track_feature_drift({'new_feature': feature_value})
   ```

## Alerting

The system can be integrated with alerting systems by:

1. Monitoring Prometheus metrics for threshold breaches
2. Parsing JSON logs for error patterns
3. Setting up health check alerts