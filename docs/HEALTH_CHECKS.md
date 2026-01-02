# Health Checks and Monitoring

This document describes the health check endpoints and monitoring capabilities of the UPI Fraud Detection system.

## Health Check Endpoints

### Main Application (`/health`)
- **Endpoint**: `GET /health`
- **Purpose**: Overall application health status
- **Response**:
  ```json
  {
    "status": "healthy",
    "timestamp": "2023-01-01T00:00:00Z",
    "services": {
      "database": "connected",
      "redis": "connected"
    }
  }
  ```

### Webhooks Service (`/api/health`)
- **Endpoint**: `GET /api/health`
- **Purpose**: Webhook processing service health
- **Response**:
  ```json
  {
    "status": "healthy",
    "timestamp": "2023-01-01T00:00:00Z",
    "services": {
      "redis": "connected",
      "queue_length": 0
    }
  }
  ```

### Model Server (`/health`)
- **Endpoint**: `GET /health`
- **Purpose**: Machine learning model server health
- **Response**:
  ```json
  {
    "status": "healthy",
    "timestamp": "2023-01-01T00:00:00Z",
    "model_version": "1.0.0",
    "model_loaded": true
  }
  ```

## Docker Health Checks

All Docker containers include built-in health checks:

### Main Application
```dockerfile
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1
```

### Model Server
```dockerfile
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5001/health || exit 1
```

## Docker Compose Health Checks

The `docker-compose.yml` file includes service-specific health checks:

### PostgreSQL
```yaml
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U postgres"]
  interval: 10s
  timeout: 5s
  retries: 5
```

### Redis
```yaml
healthcheck:
  test: ["CMD", "redis-cli", "ping"]
  interval: 10s
  timeout: 3s
  retries: 3
```

### Application Services
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:5000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

## Kubernetes Readiness and Liveness Probes

The Kubernetes deployment includes both readiness and liveness probes:

### Liveness Probe
Checks if the application is running and responsive.

### Readiness Probe
Checks if the application is ready to serve traffic.

Example configuration:
```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 5000
  initialDelaySeconds: 60
  periodSeconds: 30

readinessProbe:
  httpGet:
    path: /health
    port: 5000
  initialDelaySeconds: 30
  periodSeconds: 10
```

## Monitoring Dashboard

The system includes a built-in monitoring dashboard accessible at `/dashboard` that shows:

- Real-time transaction stream
- Fraud probability indicators
- Confidence score visualization
- Model performance metrics
- Queue length monitoring
- System health status

## Queue Monitoring

The queue monitor service provides visibility into:

- Current queue length
- Processing rate
- Error rates
- Worker status

This information is available through the monitoring dashboard and can be extended with additional metrics endpoints.

## Alerting

The system can be configured with alerting for:

- High queue lengths
- Failed health checks
- Processing errors
- Performance degradation

Alerts can be configured through:
- Docker Compose health check failure notifications
- Kubernetes liveness probe failures
- Custom monitoring solutions (Prometheus, Grafana, etc.)

## Logging

All services include structured logging with:

- Request/response logging
- Error tracking
- Performance metrics
- Security events

Logs are formatted for easy parsing by log aggregation systems like ELK Stack or Splunk.