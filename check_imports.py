import sys
import os

# Add the current directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Checking imports...")
try:
    import backend.webhooks
    print("✓ backend.webhooks imported successfully")
except Exception as e:
    print(f"✗ Error importing backend.webhooks: {e}")

try:
    import redis
    print("✓ redis imported successfully")
except Exception as e:
    print(f"✗ Error importing redis: {e}")

try:
    from backend.webhooks import webhooks_bp
    print("✓ webhooks_bp imported successfully")
except Exception as e:
    print(f"✗ Error importing webhooks_bp: {e}")

print("Import check complete.")