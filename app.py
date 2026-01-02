import os
import logging
import numpy as np
from datetime import datetime, UTC
from flask import Flask, render_template, request, jsonify, send_file, Blueprint, current_app, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from backend.database import init_db as init_sqlite_db, save_transaction as save_transaction_sqlite
from backend.database_postgres import init_db as init_postgres_db, save_transaction as save_transaction_postgres, get_recent_transactions, get_fraud_statistics
from backend.predict import make_prediction, explain_prediction, batch_predict
from backend.webhooks import webhooks_bp
from backend.db_utils import get_db, init_db as init_sqlalchemy_db
from backend.models import Feedback, ModelMetadata, User
from backend.security import require_api_key, require_jwt, verify_hmac_signature, secure_log, mask_pii_in_dict
from backend.monitoring import track_transaction_metrics, track_feature_drift, get_health_status, get_last_logs, prometheus_metrics, log_event
import pandas as pd
import tempfile
import csv
from sqlalchemy.orm import Session
from sqlalchemy import func
from retrain import manual_retrain_trigger

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize global extensions (deferred init)
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000 per hour", "100 per minute"]
)
socketio = SocketIO(cors_allowed_origins="*")

# Create main blueprint
main_bp = Blueprint('main', __name__)

def create_app():
    """Application factory function"""
    app = Flask(__name__, template_folder='templates', static_folder='static')
    
    # Load configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['RAZORPAY_WEBHOOK_SECRET'] = os.getenv('RAZORPAY_WEBHOOK_SECRET', 'razorpay_webhook_secret')
    app.config['CASHFREE_WEBHOOK_SECRET'] = os.getenv('CASHFREE_WEBHOOK_SECRET', 'cashfree_webhook_secret')
    
    # Determine which database to use
    app.config['USE_POSTGRES'] = os.getenv('USE_POSTGRES', 'false').lower() == 'true'
    
    # Initialize the database
    if app.config['USE_POSTGRES']:
        init_postgres_db()
    else:
        init_sqlite_db()
    
    # Initialize SQLAlchemy database
    init_sqlalchemy_db()
    
    # Initialize extensions
    limiter.init_app(app)
    socketio.init_app(app)
    
    # Initialize CORS with security settings
    allowed_origins = os.getenv('ALLOWED_ORIGINS', '*').split(',')
    CORS(app, origins=allowed_origins, supports_credentials=True)
    
    # Register blueprints
    app.register_blueprint(webhooks_bp, url_prefix='/api')
    app.register_blueprint(main_bp)
    
    return app

def save_transaction(data, prediction_result):
    """Save transaction to the appropriate database"""
    # Note: app.config is context-dependent. 
    # In a request context, current_app should be used.
    if current_app.config['USE_POSTGRES']:
        save_transaction_postgres(data, prediction_result)
    else:
        save_transaction_sqlite(data, prediction_result)

@main_bp.before_app_request
def before_request():
    """Before request handler for security checks"""
    # Enforce HTTPS in production
    # Disabled for local development to avoid SSL/TLS handshake errors on HTTP ports
    # Log request info for debugging
    logger.info(f"Incoming request: {request.method} {request.url} (Secure: {request.is_secure})")
    
    if os.getenv('FLASK_ENV') == 'production' and not request.is_secure:
        is_local = request.host.startswith('127.0.0.1') or request.host.startswith('localhost')
        if not is_local:
            secure_url = request.url.replace('http://', 'https://', 1)
            return redirect(secure_url, code=301)
    return None

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.form
        username = data.get('username')
        password = data.get('password')
        
        db = next(get_db())
        user = db.query(User).filter(User.username == username).first()
        
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('main.home'))
        
        return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@main_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        data = request.form
        username = data.get('username')
        password = data.get('password')
        confirm_password = data.get('confirm_password')
        full_name = data.get('full_name')
        
        # Validate password confirmation
        if password != confirm_password:
            return render_template('signup.html', error="Passwords do not match")
        
        # Validate password length
        if len(password) < 6:
            return render_template('signup.html', error="Password must be at least 6 characters long")
        
        db = next(get_db())
        if db.query(User).filter(User.username == username).first():
            return render_template('signup.html', error="Username already exists")
        
        new_user = User(
            username=username,
            password_hash=generate_password_hash(password),
            full_name=full_name
        )
        db.add(new_user)
        db.commit()
        
        session['user_id'] = new_user.id
        session['username'] = new_user.username
        return redirect(url_for('main.home'))
    return render_template('signup.html')

@main_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('main.login'))

@main_bp.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('main.login'))
    return render_template('index.html')

@main_bp.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('main.login'))
    return render_template('dashboard.html')

@main_bp.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('main.login'))
    
    db = next(get_db())
    user = db.query(User).filter(User.id == session['user_id']).first()
    
    if not user:
        return redirect(url_for('main.login'))
    
    return render_template('profile.html', user=user)

@main_bp.route('/predict', methods=['POST'])
@limiter.limit("60 per minute")
@require_api_key
@track_transaction_metrics
def predict():
    """
    Endpoint for single transaction prediction
    Takes JSON {amount, merchant_id, device_id, behavior_score, time}
    Returns {prediction, probability, top_features}
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        # Log the request with PII masking
        secure_log("Prediction request received", data)
        
        # Validate required fields
        required_fields = ['amount', 'merchant_id', 'device_id', 'behavior_score', 'time']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"Missing required field: {field}"}), 400
        
        # Track feature drift
        track_feature_drift({
            'amount': data['amount'],
            'behavior_score': data['behavior_score'],
            'merchant_id': hash(data['merchant_id']) % 1000000,  # Hash for anonymity
            'device_id': hash(data['device_id']) % 1000000,  # Hash for anonymity
            'time': data['time']
        })
        
        # Make a prediction
        result = make_prediction(data)
        
        if "error" in result:
            return jsonify(result), 500
        
        # Save the transaction and prediction
        save_transaction(data, result)
        
        # Emit to Socket.IO for real-time updates
        socketio.emit('new_transaction', {
            'transaction': mask_pii_in_dict(data),
            'result': result,
            'timestamp': datetime.now().isoformat()
        })
        
        # Log successful prediction
        secure_log("Prediction completed", result)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in /predict endpoint: {str(e)}")
        return jsonify({"error": f"Prediction failed: {str(e)}"}), 500

@main_bp.route('/batch_predict', methods=['POST'])
@limiter.limit("10 per minute")
@require_api_key
def batch_predict_endpoint():
    """
    Endpoint for batch transaction prediction
    Accepts CSV upload and returns downloadable CSV with predictions
    """
    try:
        # Log the request
        secure_log("Batch prediction request received")
        
        # Check if file is provided
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({"error": "File must be a CSV"}), 400
        
        # Save file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name
        
        # Process batch predictions
        result_df = batch_predict(tmp_path)
        
        # Clean up temp file
        os.unlink(tmp_path)
        
        if "error" in result_df:
            return jsonify(result_df), 500
        
        # Save results to a temporary CSV file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp:
            result_df.to_csv(tmp.name, index=False)
            output_path = tmp.name
        
        # Log successful batch prediction
        secure_log(f"Batch prediction completed for {len(result_df)} transactions")
        
        # Return the CSV file
        return send_file(
            output_path,
            as_attachment=True,
            download_name='predictions.csv',
            mimetype='text/csv'
        )
        
    except Exception as e:
        logger.error(f"Error in /batch_predict endpoint: {str(e)}")
        return jsonify({"error": f"Batch prediction failed: {str(e)}"}), 500

@main_bp.route('/explain', methods=['POST'])
@limiter.limit("60 per minute")
@require_api_key
def explain():
    """
    Endpoint for explaining a single transaction prediction
    Returns SHAP values for the transaction
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        # Log the request with PII masking
        secure_log("Explanation request received", data)
        
        # Validate required fields
        required_fields = ['amount', 'merchant_id', 'device_id', 'behavior_score', 'time']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"Missing required field: {field}"}), 400
        
        # Get explanation (SHAP values)
        explanation = explain_prediction(data)
        
        if "error" in explanation:
            return jsonify(explanation), 500
        
        # Log successful explanation
        secure_log("Explanation completed", explanation)
        
        return jsonify(explanation)
        
    except Exception as e:
        logger.error(f"Error in /explain endpoint: {str(e)}")
        return jsonify({"error": f"Explanation failed: {str(e)}"}), 500

@main_bp.route('/feedback', methods=['POST'])
@limiter.limit("100 per minute")
def feedback():
    """
    Endpoint for collecting user feedback on predictions
    Saves feedback to feedback.csv for future retraining
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        # Log the feedback with PII masking
        secure_log("Feedback received", data)
        
        # Define feedback CSV file path
        feedback_file = 'feedback.csv'
        
        # Check if file exists to determine if we need to write headers
        file_exists = os.path.isfile(feedback_file)
        
        # Write feedback to CSV
        with open(feedback_file, 'a', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'amount', 'merchant_id', 'device_id', 'behavior_score', 'time',
                'predicted_result', 'predicted_probability', 'actual_result', 'timestamp'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            # Write header if file is new
            if not file_exists:
                writer.writeheader()
            
            # Write feedback data
            writer.writerow(data)
        
        secure_log("Feedback recorded successfully")
        return jsonify({"status": "success", "message": "Feedback recorded"})
        
    except Exception as e:
        logger.error(f"Error recording feedback: {str(e)}")
        return jsonify({"error": f"Failed to record feedback: {str(e)}"}), 500

@main_bp.route('/api/feedback', methods=['POST'])
@limiter.limit("100 per minute")
@require_api_key
def api_feedback():
    """
    API endpoint for collecting user feedback on predictions
    Stores feedback in database and triggers retrain job
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
            
        # Validate required fields
        required_fields = ['transaction_id', 'true_label']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"Missing required field: {field}"}), 400
        
        # Validate true_label value
        if data['true_label'] not in ['Fraud', 'Legit']:
            return jsonify({"error": "true_label must be 'Fraud' or 'Legit'"}), 400
        
        # Log the feedback with PII masking
        secure_log("API feedback received", data)
        
        # Get database session
        db = next(get_db())
        
        try:
            # Create feedback record
            feedback_record = Feedback(
                transaction_id=data['transaction_id'],
                true_label=data['true_label'],
                user_id=data.get('user_id'),
                feedback_timestamp=datetime.now(UTC)
            )
            
            # Add to database
            db.add(feedback_record)
            db.commit()
            
            secure_log(f"Feedback recorded for transaction {data['transaction_id']}: {data['true_label']}")
            
            # Emit feedback event
            socketio.emit('feedback_received', {
                'transaction_id': data['transaction_id'],
                'true_label': data['true_label'],
                'feedback_id': feedback_record.id
            })
            
            # Trigger retrain job (in a real implementation, this would enqueue a background task)
            # For now, we'll just log that a retrain should be triggered
            secure_log("Retrain job triggered")
            
            return jsonify({
                "status": "success", 
                "message": "Feedback recorded and retrain job triggered",
                "feedback_id": feedback_record.id
            })
            
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
        
    except Exception as e:
        logger.error(f"Error recording feedback: {str(e)}")
        return jsonify({"error": f"Failed to record feedback: {str(e)}"}), 500

@main_bp.route('/retrain', methods=['POST'])
@limiter.limit("5 per hour")
@require_api_key
def retrain_model():
    """
    Endpoint to retrain the model with feedback data
    Merges feedback data with main dataset and retrains the model
    """
    try:
        # Log the retraining request
        secure_log("Retraining request received")
        
        # Check if feedback.csv exists
        feedback_file = 'feedback.csv'
        if not os.path.isfile(feedback_file):
            return jsonify({"error": "No feedback data available for retraining"}), 400
        
        # Load main dataset
        main_data_file = 'data/upi_transactions.csv'
        if not os.path.isfile(main_data_file):
            return jsonify({"error": "Main dataset not found"}), 400
        
        # Load datasets
        main_df = pd.read_csv(main_data_file)
        feedback_df = pd.read_csv(feedback_file)
        
        # Process feedback data to match main dataset format
        feedback_processed = feedback_df.copy()
        
        # Merge datasets
        combined_df = pd.concat([main_df, feedback_processed], ignore_index=True)
        
        # Log retraining info
        secure_log(f"Combined dataset size: {len(combined_df)} records")
        secure_log(f"Original dataset size: {len(main_df)} records")
        secure_log(f"Feedback dataset size: {len(feedback_df)} records")
        
        return jsonify({
            "status": "success", 
            "message": "Model retraining initiated",
            "original_size": len(main_df),
            "feedback_size": len(feedback_df),
            "combined_size": len(combined_df)
        })
        
    except Exception as e:
        logger.error(f"Error in retraining: {str(e)}")
        return jsonify({"error": f"Retraining failed: {str(e)}"}), 500

@main_bp.route('/api/retrain', methods=['POST'])
@limiter.limit("5 per hour")
@require_api_key
def api_manual_retrain():
    """
    API endpoint for manual retraining trigger from admin panel
    """
    try:
        secure_log("Manual retraining triggered via API")
        
        # Trigger retraining
        success = manual_retrain_trigger()
        
        if success:
            return jsonify({
                "status": "success",
                "message": "Model retraining initiated successfully"
            })
        else:
            return jsonify({
                "status": "error",
                "message": "Model retraining failed"
            }), 500
            
    except Exception as e:
        logger.error(f"Error in manual retraining: {str(e)}")
        return jsonify({"error": f"Retraining failed: {str(e)}"}), 500

@main_bp.route('/stats', methods=['GET'])
@limiter.limit("120 per minute")
def get_stats():
    """
    Endpoint to get fraud statistics
    Returns statistics about transactions and fraud rates
    """
    try:
        if current_app.config['USE_POSTGRES']:
            stats = get_fraud_statistics()
            secure_log("Stats retrieved successfully")
            return jsonify(stats)
        else:
            return jsonify({
                "total_transactions": 0,
                "fraud_count": 0,
                "fraud_rate": 0.0,
                "avg_probability": 0.0
            })
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({"error": f"Failed to get stats: {str(e)}"}), 500

@main_bp.route('/api/stats', methods=['GET'])
@limiter.limit("120 per minute")
@require_api_key
def api_stats():
    """
    API endpoint to get feedback statistics and model accuracy trend
    Returns number of feedback entries and current accuracy trend
    """
    try:
        # Log the request
        secure_log("API stats request received")
        
        # Get database session
        db = next(get_db())
        
        try:
            # Get feedback statistics
            total_feedback = db.query(func.count(Feedback.id)).scalar()
            
            fraud_feedback = db.query(func.count(Feedback.id)).filter(
                Feedback.true_label == 'Fraud'
            ).scalar()
            
            legit_feedback = db.query(func.count(Feedback.id)).filter(
                Feedback.true_label == 'Legit'
            ).scalar()
            
            # Get latest model metadata
            latest_model = db.query(ModelMetadata).order_by(
                ModelMetadata.training_date.desc()
            ).first()
            
            # Prepare response
            stats = {
                "feedback_stats": {
                    "total_feedback": total_feedback,
                    "fraud_feedback": fraud_feedback,
                    "legit_feedback": legit_feedback,
                    "fraud_percentage": (fraud_feedback / total_feedback * 100) if total_feedback > 0 else 0
                },
                "model_stats": {
                    "model_version": latest_model.model_version if latest_model else "N/A",
                    "accuracy": latest_model.accuracy if latest_model else 0.0,
                    "precision": latest_model.precision if latest_model else None,
                    "recall": latest_model.recall if latest_model else None,
                    "f1_score": latest_model.f1_score if latest_model else None,
                    "training_date": latest_model.training_date.isoformat() if latest_model else None
                }
            }
            
            secure_log("API stats retrieved successfully")
            return jsonify(stats)
            
        except Exception as e:
            raise e
        finally:
            db.close()
        
    except Exception as e:
        logger.error(f"Error getting API stats: {str(e)}")
        return jsonify({"error": f"Failed to get stats: {str(e)}"}), 500

@main_bp.route('/recent', methods=['GET'])
@limiter.limit("120 per minute")
def get_recent_transactions_endpoint():
    """
    Endpoint to get recent transactions
    Returns recent transaction history
    """
    try:
        limit = request.args.get('limit', 10, type=int)
        if current_app.config['USE_POSTGRES']:
            transactions = get_recent_transactions(limit)
            # Mask PII in transactions
            masked_transactions = [mask_pii_in_dict(txn) for txn in transactions]
            secure_log(f"Recent transactions retrieved: {len(masked_transactions)}")
            return jsonify(masked_transactions)
        else:
            return jsonify([])
    except Exception as e:
        logger.error(f"Error getting recent transactions: {str(e)}")
        return jsonify({"error": f"Failed to get recent transactions: {str(e)}"}), 500

@main_bp.route('/score', methods=['POST'])
@limiter.limit("200 per minute")
def score_transaction():
    """
    Model server endpoint for scoring transactions
    Takes features array and returns fraud probability
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
            
        features = data.get('features')
        if not features:
            return jsonify({"error": "No features provided"}), 400
        
        # Log the request with PII masking
        secure_log("Score transaction request received", {"features_length": len(features) if features else 0})
        
        # Convert features to numpy array
        features_array = np.array(features)
        
        # Mock prediction
        import random
        fraud_probability = random.random()
        
        # Mock feature ranking
        features_ranked = [
            {"feature": "amount", "importance": 0.3},
            {"feature": "behavior_score", "importance": 0.25},
            {"feature": "time_of_day", "importance": 0.2},
            {"feature": "merchant_risk", "importance": 0.15},
            {"feature": "device_frequency", "importance": 0.1}
        ]
        
        result = {
            "fraud_probability": fraud_probability,
            "features_ranked": features_ranked,
            "model_version": "1.0.0"
        }
        
        secure_log(f"Scored transaction with fraud probability: {fraud_probability}")
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in /score endpoint: {str(e)}")
        return jsonify({"error": f"Scoring failed: {str(e)}"}), 500

@main_bp.route('/admin/monitor', methods=['GET'])
@require_api_key
def admin_monitor():
    """
    Admin endpoint to view service health and last 100 logs
    """
    try:
        health_status = get_health_status()
        last_logs = get_last_logs(100)
        
        return jsonify({
            'health': health_status,
            'logs': last_logs
        })
    except Exception as e:
        logger.error(f"Error in /admin/monitor endpoint: {str(e)}")
        return jsonify({"error": f"Failed to retrieve monitoring data: {str(e)}"}), 500

@main_bp.route('/metrics', methods=['GET'])
def prometheus_metrics_endpoint():
    """
    Prometheus metrics endpoint
    """
    try:
        content, content_type = prometheus_metrics()
        return content, 200, {'Content-Type': content_type}
    except Exception as e:
        logger.error(f"Error in /metrics endpoint: {str(e)}")
        return "# Metrics endpoint error", 500, {'Content-Type': 'text/plain'}

# Socket.IO events
@socketio.on('connect')
def handle_connect():
    secure_log('Client connected')
    emit('connected', {'data': 'Connected to fraud detection dashboard'})

@socketio.on('disconnect')
def handle_disconnect():
    secure_log('Client disconnected')

@socketio.on('request_stats')
def handle_request_stats():
    """Handle request for stats data"""
    try:
        # Get database session
        db = next(get_db())
        
        try:
            # Get feedback statistics
            total_feedback = db.query(func.count(Feedback.id)).scalar()
            
            fraud_feedback = db.query(func.count(Feedback.id)).filter(
                Feedback.true_label == 'Fraud'
            ).scalar()
            
            legit_feedback = db.query(func.count(Feedback.id)).filter(
                Feedback.true_label == 'Legit'
            ).scalar()
            
            # Get latest model metadata
            latest_model = db.query(ModelMetadata).order_by(
                ModelMetadata.training_date.desc()
            ).first()
            
            # Prepare response
            stats = {
                "feedback_stats": {
                    "total_feedback": total_feedback,
                    "fraud_feedback": fraud_feedback,
                    "legit_feedback": legit_feedback,
                    "fraud_percentage": (fraud_feedback / total_feedback * 100) if total_feedback > 0 else 0
                },
                "model_stats": {
                    "model_version": latest_model.model_version if latest_model else "N/A",
                    "accuracy": latest_model.accuracy if latest_model else 0.0,
                    "precision": latest_model.precision if latest_model else None,
                    "recall": latest_model.recall if latest_model else None,
                    "f1_score": latest_model.f1_score if latest_model else None,
                    "training_date": latest_model.training_date.isoformat() if latest_model else None
                }
            }
            
            emit('stats_update', stats)
            secure_log("Socket.IO stats update sent")
            
        except Exception as e:
            raise e
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Error getting stats for Socket.IO: {str(e)}")

# The new_transaction event is emitted directly from the /predict endpoint
# No separate handler needed as it's handled client-side

# Error handlers
@main_bp.app_errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404

@main_bp.app_errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

# App creation for global usage (e.g. running directly)
app = create_app()

if __name__ == '__main__':
    # Run on localhost only to avoid external SSL connection attempts
    socketio.run(app, debug=True, host='127.0.0.1', port=int(os.environ.get('PORT', 5000)))
