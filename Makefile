# Makefile for UPI Fraud Detection Project

# Variables
PYTHON := python3
PIP := pip
FLASK_APP := app.py
ENV_FILE := .env

# Default target
.PHONY: help
help:
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@echo "  run          Start the Flask development server"
	@echo "  run-model    Start the model server"
	@echo "  run-worker   Start the fraud scoring worker"
	@echo "  run-celery   Start the Celery worker"
	@echo "  run-monitor  Start the queue monitor"
	@echo "  run-retrain  Run the scheduled retraining job"
	@echo "  test         Run unit tests"
	@echo "  retrain      Retrain the machine learning model"
	@echo "  lint         Run code linting"
	@echo "  deploy       Deploy the application"
	@echo "  install      Install dependencies"
	@echo "  clean        Clean up temporary files"
	@echo "  help         Show this help message"

# Install dependencies
.PHONY: install
install:
	$(PIP) install -r requirements.txt

# Run the Flask development server
.PHONY: run
run:
	$(PYTHON) $(FLASK_APP)

# Run the model server
.PHONY: run-model
run-model:
	$(PYTHON) model_server.py

# Run the fraud scoring worker
.PHONY: run-worker
run-worker:
	$(PYTHON) run_worker.py

# Run the Celery worker
.PHONY: run-celery
run-celery:
	$(PYTHON) -m celery -A backend.celery_worker worker --loglevel=info

# Run the queue monitor
.PHONY: run-monitor
run-monitor:
	$(PYTHON) backend/queue_monitor.py

# Run the scheduled retraining job
.PHONY: run-retrain
run-retrain:
	$(PYTHON) retrain.py

# Run unit tests
.PHONY: test
test:
	$(PYTHON) -m pytest tests/ -v

# Retrain the machine learning model
.PHONY: retrain
retrain:
	$(PYTHON) train_model.py

# Run code linting
.PHONY: lint
lint:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m black --check .

# Deploy the application
.PHONY: deploy
deploy:
	@echo "Deploying application..."
	# Add deployment commands here based on target platform
	# For Render/Vercel/Cloud Run, you would typically push to a git repository
	# and let the platform handle the deployment
	@echo "Please follow the deployment instructions in the README.md"

# Clean up temporary files
.PHONY: clean
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	rm -f *.log
	rm -f *.db
	@echo "Cleaned up temporary files"

# Development environment setup
.PHONY: dev-setup
dev-setup: install
	@echo "Development environment setup complete"

# Production environment setup
.PHONY: prod-setup
prod-setup: install
	@echo "Production environment setup complete"