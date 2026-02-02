"""
Vercel serverless function entry point for LiabilityIQ Flask app.
"""
import sys
import os

# Add parent directory to path so we can import src modules
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Change to parent directory so relative paths work
os.chdir(parent_dir)

# Import the Flask app
from web_app import app

# Vercel Python runtime expects the app variable to be exported
# Flask WSGI app will be automatically handled by Vercel
