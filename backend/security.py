"""
Security module for the UPI fraud detection system
"""

import os
import hashlib
import hmac
import jwt
import logging
import re
from functools import wraps
from flask import request, jsonify, current_app
from datetime import datetime, timedelta, UTC
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Security configuration
API_KEY = os.getenv('API_KEY', 'default-api-key')
JWT_SECRET = os.getenv('JWT_SECRET', 'default-jwt-secret')
HMAC_SECRET = os.getenv('HMAC_SECRET', 'default-hmac-secret')

def require_api_key(f):
    """
    Decorator to require API key for route access
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Skip API key validation in development or debug mode
        if current_app.debug or current_app.config.get('TESTING') or os.getenv('FLASK_ENV') == 'development':
            return f(*args, **kwargs)
            
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        
        if not api_key:
            logger.warning("API key missing from request")
            return jsonify({"error": "API key required"}), 401
            
        if api_key != API_KEY:
            logger.warning("Invalid API key provided")
            return jsonify({"error": "Invalid API key"}), 401
            
        return f(*args, **kwargs)
    return decorated_function

def require_jwt(f):
    """
    Decorator to require JWT token for route access
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            logger.warning("JWT token missing from request")
            return jsonify({"error": "JWT token required"}), 401
            
        try:
            # Remove 'Bearer ' prefix if present
            if token.startswith('Bearer '):
                token = token[7:]
                
            # Decode JWT token
            payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
            request.current_user = payload
        except jwt.ExpiredSignatureError:
            logger.warning("JWT token has expired")
            return jsonify({"error": "Token has expired"}), 401
        except jwt.InvalidTokenError:
            logger.warning("Invalid JWT token provided")
            return jsonify({"error": "Invalid token"}), 401
            
        return f(*args, **kwargs)
    return decorated_function

def generate_jwt_token(user_id, expires_in=3600):
    """
    Generate JWT token for user authentication
    
    Args:
        user_id (str): User identifier
        expires_in (int): Token expiration time in seconds
        
    Returns:
        str: JWT token
    """
    payload = {
        'user_id': user_id,
        'exp': datetime.now(UTC) + timedelta(seconds=expires_in),
        'iat': datetime.now(UTC)
    }
    
    token = jwt.encode(payload, JWT_SECRET, algorithm='HS256')
    return token

def verify_hmac_signature(payload, signature, secret=None):
    """
    Verify HMAC signature for webhook authenticity
    
    Args:
        payload (str): Raw payload data
        signature (str): Signature from headers
        secret (str): HMAC secret (defaults to HMAC_SECRET)
        
    Returns:
        bool: True if signature is valid
    """
    if secret is None:
        secret = HMAC_SECRET
        
    try:
        # Create HMAC hash
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        # Compare signatures (using compare_digest for security)
        return hmac.compare_digest(expected_signature, signature)
    except Exception as e:
        logger.error(f"Error verifying HMAC signature: {str(e)}")
        return False

def mask_pii(data):
    """
    Mask PII (Personally Identifiable Information) in data
    
    Args:
        data (str): Data to mask
        
    Returns:
        str: Masked data
    """
    if not isinstance(data, str):
        return data
        
    # Mask email addresses
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    masked_data = re.sub(email_pattern, '***@***.***', data)
    
    # Mask phone numbers (10 digits)
    phone_pattern = r'\b\d{10}\b'
    masked_data = re.sub(phone_pattern, '***-***-****', masked_data)
    
    # Mask credit card numbers (16 digits)
    cc_pattern = r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'
    masked_data = re.sub(cc_pattern, '****-****-****-****', masked_data)
    
    # Mask device IDs (alphanumeric strings of certain length)
    device_pattern = r'\b[a-zA-Z0-9]{8,}\b'
    # Only mask if it looks like a device ID (not words)
    masked_data = re.sub(device_pattern, lambda m: '***' if not m.group().isalpha() or len(m.group()) > 15 else m.group(), masked_data)
    
    return masked_data

def mask_pii_in_dict(data_dict):
    """
    Mask PII in dictionary values
    
    Args:
        data_dict (dict): Dictionary with data to mask
        
    Returns:
        dict: Dictionary with masked data
    """
    if not isinstance(data_dict, dict):
        return data_dict
        
    masked_dict = {}
    for key, value in data_dict.items():
        if isinstance(value, str):
            masked_dict[key] = mask_pii(value)
        elif isinstance(value, dict):
            masked_dict[key] = mask_pii_in_dict(value)
        elif isinstance(value, list):
            masked_dict[key] = [mask_pii(item) if isinstance(item, str) else item for item in value]
        else:
            masked_dict[key] = value
            
    return masked_dict

def secure_log(message, data=None):
    """
    Log message with PII masking
    
    Args:
        message (str): Log message
        data (dict, optional): Data to log with PII masking
    """
    if data:
        masked_data = mask_pii_in_dict(data)
        logger.info(f"{message}: {masked_data}")
    else:
        logger.info(message)

def enforce_https():
    """
    Enforce HTTPS for all requests
    """
    if not request.is_secure and current_app.env != 'development':
        # Redirect to HTTPS
        from flask import redirect, url_for
        return redirect(request.url.replace('http://', 'https://'))

def validate_cors_origin(origin):
    """
    Validate CORS origin against allowed origins
    
    Args:
        origin (str): Origin to validate
        
    Returns:
        bool: True if origin is allowed
    """
    allowed_origins = os.getenv('ALLOWED_ORIGINS', '*').split(',')
    
    if '*' in allowed_origins:
        return True
        
    return origin in allowed_origins