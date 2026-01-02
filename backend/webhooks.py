"""
Webhook handler for payment providers (Razorpay/Cashfree)
"""

import hashlib
import hmac
import json
import logging
import uuid
from datetime import datetime, UTC
from flask import Blueprint, request, jsonify, current_app
import redis
import os
from backend.security import verify_hmac_signature, secure_log, mask_pii_in_dict

# Create blueprint
webhooks_bp = Blueprint('webhooks', __name__)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Redis connection
redis_client = None

def init_redis():
    """Initialize Redis connection"""
    global redis_client
    try:
        redis_host = os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(os.getenv('REDIS_PORT', 6379))
        redis_db = int(os.getenv('REDIS_DB', 0))
        redis_password = os.getenv('REDIS_PASSWORD', None)
        
        redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            password=redis_password,
            decode_responses=True
        )
        
        # Test connection
        redis_client.ping()
        logger.info("Connected to Redis successfully")
    except Exception as e:
        logger.warning(f"Redis not available (this is normal for local dev without Redis): {str(e)}")
        redis_client = None

def normalize_payload(payload, provider):
    """
    Normalize webhook payload to standard schema
    
    Args:
        payload (dict): Raw webhook payload
        provider (str): Payment provider name (razorpay, cashfree)
        
    Returns:
        dict: Normalized payload
    """
    try:
        normalized = {
            'transaction_id': '',
            'amount': 0.0,
            'merchant_id': '',
            'device_id': '',
            'payment_method': '',
            'timestamp': datetime.now(UTC).isoformat(),
            'status': '',
            'customer_hash': ''
        }
        
        if provider == 'razorpay':
            # Razorpay payload structure
            normalized['transaction_id'] = payload.get('payload', {}).get('payment', {}).get('entity', {}).get('id', '')
            normalized['amount'] = float(payload.get('payload', {}).get('payment', {}).get('entity', {}).get('amount', 0)) / 100  # Convert paise to rupees
            normalized['merchant_id'] = payload.get('payload', {}).get('payment', {}).get('entity', {}).get('merchant_id', '')
            normalized['device_id'] = payload.get('payload', {}).get('payment', {}).get('entity', {}).get('notes', {}).get('device_id', '')
            normalized['payment_method'] = payload.get('payload', {}).get('payment', {}).get('entity', {}).get('method', '')
            normalized['timestamp'] = payload.get('payload', {}).get('payment', {}).get('entity', {}).get('created_at', datetime.now(UTC).isoformat())
            normalized['status'] = payload.get('payload', {}).get('payment', {}).get('entity', {}).get('status', '')
            normalized['customer_hash'] = payload.get('payload', {}).get('payment', {}).get('entity', {}).get('customer_id', '')
            
        elif provider == 'cashfree':
            # Cashfree payload structure
            normalized['transaction_id'] = payload.get('data', {}).get('payment', {}).get('cf_payment_id', '')
            normalized['amount'] = float(payload.get('data', {}).get('payment', {}).get('payment_amount', 0))
            normalized['merchant_id'] = payload.get('data', {}).get('merchant_id', '')
            normalized['device_id'] = payload.get('data', {}).get('payment', {}).get('notes', {}).get('device_id', '')
            normalized['payment_method'] = payload.get('data', {}).get('payment', {}).get('payment_method', '')
            normalized['timestamp'] = payload.get('data', {}).get('payment', {}).get('payment_time', datetime.now(UTC).isoformat())
            normalized['status'] = payload.get('data', {}).get('payment', {}).get('payment_status', '')
            normalized['customer_hash'] = payload.get('data', {}).get('customer_details', {}).get('customer_id', '')
            
        # Generate a unique ID if transaction_id is missing
        if not normalized['transaction_id']:
            normalized['transaction_id'] = str(uuid.uuid4())
            
        return normalized
    except Exception as e:
        logger.error(f"Error normalizing payload: {str(e)}")
        return None

def enqueue_for_scoring(event_data):
    """
    Enqueue normalized event for fraud scoring
    
    Args:
        event_data (dict): Normalized transaction data
        
    Returns:
        bool: True if enqueued successfully
    """
    try:
        if not redis_client:
            logger.error("Redis client not initialized")
            return False
            
        # Add to Redis queue
        queue_name = 'fraud_scoring_queue'
        redis_client.lpush(queue_name, json.dumps(event_data))
        logger.info(f"Enqueued transaction {event_data['transaction_id']} for fraud scoring")
        return True
    except Exception as e:
        logger.error(f"Error enqueueing for scoring: {str(e)}")
        return False

@webhooks_bp.route('/webhook/razorpay', methods=['POST'])
def razorpay_webhook():
    """
    Handle Razorpay webhook events
    """
    try:
        # Get raw payload and signature
        payload = request.get_data().decode('utf-8')
        signature = request.headers.get('X-Razorpay-Signature')
        
        if not signature:
            logger.warning("Missing Razorpay signature")
            return jsonify({"error": "Missing signature"}), 400
        
        # Get webhook secret from config
        webhook_secret = current_app.config.get('RAZORPAY_WEBHOOK_SECRET', '')
        if not webhook_secret:
            logger.error("Razorpay webhook secret not configured")
            return jsonify({"error": "Webhook secret not configured"}), 500
        
        # Verify signature
        if not verify_hmac_signature(payload, signature, webhook_secret):
            logger.warning("Invalid Razorpay webhook signature")
            return jsonify({"error": "Invalid signature"}), 401
        
        # Parse JSON payload
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in Razorpay webhook: {str(e)}")
            return jsonify({"error": "Invalid JSON"}), 400
        
        # Log webhook receipt with PII masking
        secure_log("Razorpay webhook received", mask_pii_in_dict(data))
        
        # Normalize payload
        normalized_data = normalize_payload(data, 'razorpay')
        if not normalized_data:
            logger.error("Failed to normalize Razorpay payload")
            return jsonify({"error": "Failed to process payload"}), 500
        
        # Enqueue for fraud scoring
        if enqueue_for_scoring(normalized_data):
            logger.info(f"Razorpay webhook processed successfully: {normalized_data['transaction_id']}")
            return jsonify({"status": "success"}), 200
        else:
            logger.error("Failed to enqueue Razorpay event for scoring")
            return jsonify({"error": "Failed to enqueue for scoring"}), 500
            
    except Exception as e:
        logger.error(f"Error processing Razorpay webhook: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@webhooks_bp.route('/webhook/cashfree', methods=['POST'])
def cashfree_webhook():
    """
    Handle Cashfree webhook events
    """
    try:
        # Get raw payload and signature
        payload = request.get_data().decode('utf-8')
        signature = request.headers.get('X-Cashfree-Signature')
        
        if not signature:
            logger.warning("Missing Cashfree signature")
            return jsonify({"error": "Missing signature"}), 400
        
        # Get webhook secret from config
        webhook_secret = current_app.config.get('CASHFREE_WEBHOOK_SECRET', '')
        if not webhook_secret:
            logger.error("Cashfree webhook secret not configured")
            return jsonify({"error": "Webhook secret not configured"}), 500
        
        # Verify signature
        if not verify_hmac_signature(payload, signature, webhook_secret):
            logger.warning("Invalid Cashfree webhook signature")
            return jsonify({"error": "Invalid signature"}), 401
        
        # Parse JSON payload
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in Cashfree webhook: {str(e)}")
            return jsonify({"error": "Invalid JSON"}), 400
        
        # Log webhook receipt with PII masking
        secure_log("Cashfree webhook received", mask_pii_in_dict(data))
        
        # Normalize payload
        normalized_data = normalize_payload(data, 'cashfree')
        if not normalized_data:
            logger.error("Failed to normalize Cashfree payload")
            return jsonify({"error": "Failed to process payload"}), 500
        
        # Enqueue for fraud scoring
        if enqueue_for_scoring(normalized_data):
            logger.info(f"Cashfree webhook processed successfully: {normalized_data['transaction_id']}")
            return jsonify({"status": "success"}), 200
        else:
            logger.error("Failed to enqueue Cashfree event for scoring")
            return jsonify({"error": "Failed to enqueue for scoring"}), 500
            
    except Exception as e:
        logger.error(f"Error processing Cashfree webhook: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@webhooks_bp.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint to verify webhook and queue connectivity
    """
    try:
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now(UTC).isoformat(),
            'services': {}
        }
        
        # Check Redis connectivity
        try:
            if redis_client:
                redis_client.ping()
                health_status['services']['redis'] = 'connected'
            else:
                health_status['services']['redis'] = 'not_initialized'
                health_status['status'] = 'degraded'
        except Exception as e:
            health_status['services']['redis'] = f'error: {str(e)}'
            health_status['status'] = 'unhealthy'
        
        # Check queue status
        try:
            if redis_client:
                queue_length = redis_client.llen('fraud_scoring_queue')
                health_status['queue_length'] = queue_length
            else:
                health_status['queue_length'] = 'unknown'
        except Exception as e:
            health_status['queue_length'] = f'error: {str(e)}'
            
        secure_log("Health check completed", health_status)
        return jsonify(health_status), 200 if health_status['status'] == 'healthy' else 500
        
    except Exception as e:
        logger.error(f"Error in health check: {str(e)}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now(UTC).isoformat()
        }), 500

@webhooks_bp.route('/mock/webhook-test', methods=['POST'])
def mock_webhook_test():
    """
    Mock endpoint to simulate incoming webhook transactions for testing
    """
    try:
        # Get test data from request
        test_data = request.get_json()
        
        if not test_data:
            # Generate sample data if none provided
            test_data = {
                'provider': 'razorpay',
                'transaction_id': str(uuid.uuid4()),
                'amount': round(100 + (10000 - 100) * (uuid.uuid4().int / 2**128), 2),
                'merchant_id': f'merchant_{uuid.uuid4().hex[:8]}',
                'device_id': f'device_{uuid.uuid4().hex[:8]}',
                'payment_method': 'upi',
                'status': 'success',
                'customer_hash': f'customer_{uuid.uuid4().hex[:12]}'
            }
        
        provider = test_data.get('provider', 'razorpay')
        
        # Create mock payload based on provider
        if provider == 'razorpay':
            mock_payload = {
                'event': 'payment.captured',
                'payload': {
                    'payment': {
                        'entity': {
                            'id': test_data['transaction_id'],
                            'amount': int(test_data['amount'] * 100),  # Convert to paise
                            'merchant_id': test_data['merchant_id'],
                            'method': test_data['payment_method'],
                            'status': test_data['status'],
                            'customer_id': test_data['customer_hash'],
                            'created_at': datetime.now(UTC).isoformat(),
                            'notes': {
                                'device_id': test_data['device_id']
                            }
                        }
                    }
                }
            }
        elif provider == 'cashfree':
            mock_payload = {
                'data': {
                    'payment': {
                        'cf_payment_id': test_data['transaction_id'],
                        'payment_amount': test_data['amount'],
                        'merchant_id': test_data['merchant_id'],
                        'payment_method': test_data['payment_method'],
                        'payment_status': test_data['status'],
                        'payment_time': datetime.now(UTC).isoformat(),
                        'notes': {
                            'device_id': test_data['device_id']
                        }
                    },
                    'customer_details': {
                        'customer_id': test_data['customer_hash']
                    }
                }
            }
        else:
            return jsonify({"error": "Unsupported provider"}), 400
        
        # Log mock webhook with PII masking
        secure_log("Mock webhook test received", mask_pii_in_dict(test_data))
        
        # Normalize the mock payload
        normalized_data = normalize_payload(mock_payload, provider)
        if not normalized_data:
            return jsonify({"error": "Failed to normalize mock payload"}), 500
        
        # Enqueue for fraud scoring
        if enqueue_for_scoring(normalized_data):
            logger.info(f"Mock webhook test processed: {normalized_data['transaction_id']}")
            return jsonify({
                "status": "success",
                "message": "Mock transaction enqueued for fraud scoring",
                "transaction": normalized_data
            }), 200
        else:
            return jsonify({"error": "Failed to enqueue mock transaction"}), 500
            
    except Exception as e:
        logger.error(f"Error in mock webhook test: {str(e)}")
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500

# Initialize Redis when blueprint is created
init_redis()