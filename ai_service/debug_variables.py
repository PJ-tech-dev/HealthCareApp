#!/usr/bin/env python3
"""
Debug script to check variable states in the main app
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=== Variable Debug Check ===")

# Test enhanced AI import
try:
    from enhanced_ai import enhanced_ai
    AI_ENHANCED = True
    print(f"✅ AI_ENHANCED = {AI_ENHANCED}")
    print(f"   - enhanced_ai: {enhanced_ai}")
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

# Test Enhanced Medical AI systems import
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

print("\n=== Summary ===")
print(f"AI_ENHANCED: {AI_ENHANCED}")
print(f"ML_ENHANCED: {ML_ENHANCED}")
print(f"ENHANCED_MEDICAL_AI: {ENHANCED_MEDICAL_AI}")

# Test the conditional logic
print("\n=== Conditional Logic Test ===")
if ENHANCED_MEDICAL_AI:
    print("✅ Enhanced Medical AI endpoints SHOULD be registered")
else:
    print("❌ Enhanced Medical AI endpoints will NOT be registered")

# Test a simple function call
if ENHANCED_MEDICAL_AI:
    try:
        recommendations = enhanced_medical_ai.get_treatment_recommendations(
            condition="headache",
            symptoms=["pain"]
        )
        print(f"✅ Enhanced Medical AI function call successful")
        print(f"   - Allopathic treatments: {len(recommendations.get('allopathic_treatments', []))}")
        print(f"   - Naturopathic treatments: {len(recommendations.get('naturopathic_treatments', []))}")
    except Exception as e:
        print(f"❌ Enhanced Medical AI function call failed: {e}")
