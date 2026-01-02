import os
import sys

# Add the current directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ['FLASK_ENV'] = 'development'
os.environ['FLASK_DEBUG'] = '1'
os.environ.setdefault('SECRET_KEY', 'dev-secret-key')
os.environ.setdefault('RAZORPAY_WEBHOOK_SECRET', 'razorpay_webhook_secret')
os.environ.setdefault('CASHFREE_WEBHOOK_SECRET', 'cashfree_webhook_secret')
os.environ.setdefault('USE_POSTGRES', 'false')
os.environ['PORT'] = '5010'

print("Starting test run...")

try:
    from app import app, socketio
    print("[OK] App imported successfully")
    
    # Run the app in non-debug mode on localhost to avoid external SSL attempts
    print("Starting Flask app on localhost at http://127.0.0.1:5010 ...")
    print("IMPORTANT: Please access the app using http://127.0.0.1:5010 and NOT https://")
    socketio.run(app, debug=False, host='127.0.0.1', port=5010, use_reloader=False, allow_unsafe_werkzeug=True)
except Exception as e:
    print(f"[ERROR] Error running app: {e}")
    import traceback
    traceback.print_exc()