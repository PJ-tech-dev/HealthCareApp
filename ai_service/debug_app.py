#!/usr/bin/env python3
"""
Debug version of app.py to test ML_ENHANCED variable
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify, request
from datetime import datetime
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("=== Debug App Starting ===")

# Test enhanced AI import
try:
    from enhanced_ai import enhanced_ai
    AI_ENHANCED = True
    print(f"✅ AI_ENHANCED = {AI_ENHANCED}")
except ImportError as e:
    AI_ENHANCED = False
    enhanced_ai = None
    print(f"❌ AI_ENHANCED = {AI_ENHANCED} (Error: {e})")

# Test ML-enhanced systems import
try:
    from ml_medicine_recommender import ml_recommender
    from advanced_symptom_recognizer import symptom_recognizer
    from chatbot_integration import chatbot_integration
    ML_ENHANCED = True
    print(f"✅ ML_ENHANCED = {ML_ENHANCED}")
    print(f"   - ml_recommender: {ml_recommender}")
    print(f"   - symptom_recognizer: {symptom_recognizer}")
    print(f"   - chatbot_integration: {chatbot_integration}")
except ImportError as e:
    ML_ENHANCED = False
    ml_recommender = None
    symptom_recognizer = None
    chatbot_integration = None
    print(f"❌ ML_ENHANCED = {ML_ENHANCED} (Error: {e})")

# Create Flask app
app = Flask(__name__)

@app.route('/debug/status', methods=['GET'])
def debug_status():
    """Debug status endpoint"""
    print(f"DEBUG: AI_ENHANCED = {AI_ENHANCED}")
    print(f"DEBUG: ML_ENHANCED = {ML_ENHANCED}")
    
    # Build capabilities list
    capabilities = [
        'Basic symptom analysis',
        'Medicine database search',
        'Health recommendations',
        'Real-time chat assistance'
    ]
    
    # Add AI-enhanced capabilities
    if AI_ENHANCED:
        capabilities.extend([
            'GPT-powered analysis',
            'Advanced medicine recommendations',
            'Personalized insights'
        ])
    
    # Add ML-enhanced capabilities
    if ML_ENHANCED:
        capabilities.extend([
            'ML symptom recognition',
            'ML medicine recommendations',
            'External source integration'
        ])
    
    result = {
        'ai_enhanced': AI_ENHANCED,
        'ml_enhanced': ML_ENHANCED,
        'gpt_available': AI_ENHANCED and hasattr(enhanced_ai, 'ai_enabled') and enhanced_ai.ai_enabled if AI_ENHANCED else False,
        'model': enhanced_ai.ai_model if AI_ENHANCED and hasattr(enhanced_ai, 'ai_model') else 'none',
        'capabilities': capabilities,
        'timestamp': datetime.now().isoformat(),
        'setup_required': not AI_ENHANCED or (AI_ENHANCED and hasattr(enhanced_ai, 'ai_enabled') and not enhanced_ai.ai_enabled)
    }
    
    print(f"DEBUG: Result keys = {list(result.keys())}")
    print(f"DEBUG: ml_enhanced in result = {'ml_enhanced' in result}")
    print(f"DEBUG: result['ml_enhanced'] = {result.get('ml_enhanced', 'NOT_FOUND')}")

    return jsonify(result)

@app.route('/debug/ml-analyze', methods=['POST'])
def debug_ml_analyze():
    """Debug ML analyze endpoint"""
    if not ML_ENHANCED:
        return jsonify({'error': 'ML systems not available'}), 503

    return jsonify({
        'status': 'ML systems available',
        'ml_enhanced': ML_ENHANCED,
        'debug': 'success'
    })

# Test Enhanced Medical AI
try:
    from enhanced_medical_ai import enhanced_medical_ai
    from medical_web_scraper import medical_web_scraper
    ENHANCED_MEDICAL_AI = True
    print(f"✅ ENHANCED_MEDICAL_AI = {ENHANCED_MEDICAL_AI}")
    print(f"   - enhanced_medical_ai: {enhanced_medical_ai}")
    print(f"   - medical_web_scraper: {medical_web_scraper}")
except ImportError as e:
    ENHANCED_MEDICAL_AI = False
    enhanced_medical_ai = None
    medical_web_scraper = None
    print(f"❌ ENHANCED_MEDICAL_AI = {ENHANCED_MEDICAL_AI} (Error: {e})")

@app.route('/debug/enhanced-medical-test', methods=['POST'])
def debug_enhanced_medical_test():
    """Test enhanced medical AI functionality"""
    if not ENHANCED_MEDICAL_AI:
        return jsonify({'error': 'Enhanced Medical AI not available'}), 503

    try:
        data = request.get_json() or {}
        query = data.get('query', 'headache and nausea')

        # Test treatment recommendations
        recommendations = enhanced_medical_ai.get_treatment_recommendations(
            condition=query,
            symptoms=['headache', 'nausea']
        )

        # Test medical analysis
        analysis = enhanced_medical_ai.analyze_medical_query(
            query=query,
            include_web_search=False  # Skip web search for faster testing
        )

        return jsonify({
            'enhanced_medical_ai_available': ENHANCED_MEDICAL_AI,
            'query': query,
            'treatment_recommendations': recommendations,
            'medical_analysis': analysis,
            'test_status': 'success',
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({
            'error': 'Enhanced medical AI test failed',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/debug/web-scraper-test', methods=['POST'])
def debug_web_scraper_test():
    """Test medical web scraper functionality"""
    if not ENHANCED_MEDICAL_AI:
        return jsonify({'error': 'Enhanced Medical AI not available'}), 503

    try:
        data = request.get_json() or {}
        query = data.get('query', 'common cold treatment')

        # Test chatbot queries (simulated)
        chatbot_responses = medical_web_scraper.query_chatbots(query)

        return jsonify({
            'web_scraper_available': ENHANCED_MEDICAL_AI,
            'query': query,
            'chatbot_responses': chatbot_responses,
            'test_status': 'success',
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({
            'error': 'Web scraper test failed',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

if __name__ == '__main__':
    print(f"\n=== Starting Debug Flask App ===")
    print(f"AI_ENHANCED = {AI_ENHANCED}")
    print(f"ML_ENHANCED = {ML_ENHANCED}")
    print("Debug endpoints:")
    print("  - GET  http://localhost:5004/debug/status")
    print("  - POST http://localhost:5004/debug/ml-analyze")
    app.run(host='0.0.0.0', port=5004, debug=False)
