#!/usr/bin/env python3
"""
Test script to debug status endpoint
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=== Testing Status Endpoint Variables ===")

# Import exactly as in app.py
from flask import Flask, jsonify
from datetime import datetime

# Test the imports exactly as in app.py
try:
    from enhanced_ai import enhanced_ai
    AI_ENHANCED = True
    print(f"✅ AI_ENHANCED = {AI_ENHANCED}")
except ImportError as e:
    AI_ENHANCED = False
    enhanced_ai = None
    print(f"❌ AI_ENHANCED = {AI_ENHANCED} (Error: {e})")

# Import ML-enhanced systems
try:
    from ml_medicine_recommender import ml_recommender
    from advanced_symptom_recognizer import symptom_recognizer
    from chatbot_integration import chatbot_integration
    ML_ENHANCED = True
    print(f"✅ ML_ENHANCED = {ML_ENHANCED}")
except ImportError as e:
    ML_ENHANCED = False
    ml_recommender = None
    symptom_recognizer = None
    chatbot_integration = None
    print(f"❌ ML_ENHANCED = {ML_ENHANCED} (Error: {e})")

# Test the exact status endpoint logic
print("\n=== Testing Status Endpoint Logic ===")

def test_ai_status():
    """Test status endpoint"""
    try:
        result = {
            'ai_enhanced': AI_ENHANCED,
            'ml_enhanced': ML_ENHANCED,
            'gpt_available': AI_ENHANCED and hasattr(enhanced_ai, 'ai_enabled') and enhanced_ai.ai_enabled if AI_ENHANCED else False,
            'model': enhanced_ai.ai_model if AI_ENHANCED and hasattr(enhanced_ai, 'ai_model') else 'none',
            'capabilities': [
                'Basic symptom analysis',
                'Medicine database search',
                'Health recommendations',
                'Real-time chat assistance'
            ] + (['GPT-powered analysis', 'Advanced medicine recommendations', 'Personalized insights'] if AI_ENHANCED else []) +
            (['ML symptom recognition', 'ML medicine recommendations', 'External source integration'] if ML_ENHANCED else []),
            'timestamp': datetime.now().isoformat(),
            'setup_required': not AI_ENHANCED or (AI_ENHANCED and hasattr(enhanced_ai, 'ai_enabled') and not enhanced_ai.ai_enabled)
        }
        print("✅ Status endpoint logic successful")
        print("Result keys:", list(result.keys()))
        print("AI Enhanced:", result['ai_enhanced'])
        print("ML Enhanced:", result['ml_enhanced'])
        print("Capabilities:", len(result['capabilities']))
        return result
    except Exception as e:
        print(f"❌ Status endpoint logic failed: {e}")
        import traceback
        traceback.print_exc()
        return None

result = test_ai_status()

# Test Flask app
print("\n=== Testing Flask App ===")
app = Flask(__name__)

@app.route('/test/status', methods=['GET'])
def test_status():
    """Test status endpoint"""
    return jsonify({
        'ai_enhanced': AI_ENHANCED,
        'ml_enhanced': ML_ENHANCED,
        'gpt_available': AI_ENHANCED and hasattr(enhanced_ai, 'ai_enabled') and enhanced_ai.ai_enabled if AI_ENHANCED else False,
        'model': enhanced_ai.ai_model if AI_ENHANCED and hasattr(enhanced_ai, 'ai_model') else 'none',
        'capabilities': [
            'Basic symptom analysis',
            'Medicine database search',
            'Health recommendations',
            'Real-time chat assistance'
        ] + (['GPT-powered analysis', 'Advanced medicine recommendations', 'Personalized insights'] if AI_ENHANCED else []) +
        (['ML symptom recognition', 'ML medicine recommendations', 'External source integration'] if ML_ENHANCED else []),
        'timestamp': datetime.now().isoformat(),
        'setup_required': not AI_ENHANCED or (AI_ENHANCED and hasattr(enhanced_ai, 'ai_enabled') and not enhanced_ai.ai_enabled)
    })

if __name__ == '__main__':
    print(f"Starting test Flask app...")
    print(f"AI_ENHANCED = {AI_ENHANCED}")
    print(f"ML_ENHANCED = {ML_ENHANCED}")
    print("Test endpoint: GET http://localhost:5003/test/status")
    app.run(host='0.0.0.0', port=5003, debug=False)
