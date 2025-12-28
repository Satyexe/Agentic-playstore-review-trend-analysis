"""
Quick script to run the web application
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_app import app

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('data/raw_reviews', exist_ok=True)
    os.makedirs('memory', exist_ok=True)
    os.makedirs('output', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    print("="*70)
    print("PulseGen Review Analysis System - Web Interface")
    print("="*70)
    print("\nStarting web server...")
    print("\nOpen your browser and go to:")
    print("  http://127.0.0.1:5000")
    print("  or")
    print("  http://localhost:5000")
    print("\nPress Ctrl+C to stop the server")
    print("="*70)
    print()
    
    app.run(debug=True, host='127.0.0.1', port=5000)

