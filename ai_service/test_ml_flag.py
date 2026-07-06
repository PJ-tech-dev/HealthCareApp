#!/usr/bin/env python3
"""
Test script to check ML_ENHANCED flag
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=== Testing ML_ENHANCED Flag ===")

# Test the imports exactly as in app.py
try:
    from ml_medicine_recommender import ml_recommender
    from advanced_symptom_recognizer import symptom_recognizer
    from chatbot_integration import chatbot_integration
    ML_ENHANCED = True
    print("✅ ML-enhanced systems loaded successfully")
    print(f"   - ML_ENHANCED = {ML_ENHANCED}")
    print(f"   - ml_recommender = {ml_recommender}")
    print(f"   - symptom_recognizer = {symptom_recognizer}")
    print(f"   - chatbot_integration = {chatbot_integration}")
except ImportError as e:
    ML_ENHANCED = False
    print(f"❌ ML-enhanced systems not available: {e}")
    print(f"   - ML_ENHANCED = {ML_ENHANCED}")

# Test a simple Flask app with the same structure
from flask import Flask, jsonify
from datetime import datetime

test_app = Flask(__name__)

@test_app.route('/test/status', methods=['GET'])
def test_status():
    """Test status endpoint"""
    return jsonify({
        'ml_enhanced': ML_ENHANCED,
        'timestamp': datetime.now().isoformat(),
        'test': 'success'
    })

@test_app.route('/test/ml-analyze', methods=['POST'])
def test_ml_analyze():
    """Test ML endpoint"""
    if not ML_ENHANCED:
        return jsonify({'error': 'ML systems not available'}), 503
    
    return jsonify({
        'status': 'ML systems available',
        'ml_enhanced': ML_ENHANCED,
        'test': 'success'
    })

if __name__ == '__main__':
    print(f"\n=== Starting Test Flask App ===")
    print(f"ML_ENHANCED = {ML_ENHANCED}")
    print("Test endpoints:")
    print("  - GET  http://localhost:5002/test/status")
    print("  - POST http://localhost:5002/test/ml-analyze")
    test_app.run(host='0.0.0.0', port=5002, debug=False)
