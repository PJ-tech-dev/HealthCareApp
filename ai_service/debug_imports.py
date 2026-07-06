#!/usr/bin/env python3
"""
Debug script to test ML system imports
"""

import sys
import traceback

print("=== Debugging ML System Imports ===")

# Test 1: ML Medicine Recommender
print("\n1. Testing ML Medicine Recommender...")
try:
    from ml_medicine_recommender import ml_recommender
    print("✅ ML Medicine Recommender imported successfully")
    print(f"   - Trained: {ml_recommender.is_trained}")
    print(f"   - Medicine data entries: {len(ml_recommender.medicine_database)}")
except Exception as e:
    print(f"❌ ML Medicine Recommender failed: {e}")
    traceback.print_exc()

# Test 2: Advanced Symptom Recognizer
print("\n2. Testing Advanced Symptom Recognizer...")
try:
    from advanced_symptom_recognizer import symptom_recognizer
    print("✅ Advanced Symptom Recognizer imported successfully")
    print(f"   - spaCy available: {symptom_recognizer.spacy_available}")
    print(f"   - Symptom patterns: {len(symptom_recognizer.symptom_patterns)}")
except Exception as e:
    print(f"❌ Advanced Symptom Recognizer failed: {e}")
    traceback.print_exc()

# Test 3: Chatbot Integration
print("\n3. Testing Chatbot Integration...")
try:
    from chatbot_integration import chatbot_integration
    print("✅ Chatbot Integration imported successfully")
    print(f"   - External sources: {len(chatbot_integration.external_sources)}")
except Exception as e:
    print(f"❌ Chatbot Integration failed: {e}")
    traceback.print_exc()

# Test 4: Test a simple ML analysis
print("\n4. Testing ML Analysis...")
try:
    from ml_medicine_recommender import ml_recommender
    test_symptoms = "I have a headache and feel nauseous"
    result = ml_recommender.analyze_symptoms(test_symptoms)
    print("✅ ML Analysis test successful")
    print(f"   - Detected symptoms: {len(result.get('detected_symptoms', []))}")
    print(f"   - Recommendations: {len(result.get('recommendations', []))}")
    print(f"   - Confidence: {result.get('confidence', 0):.2f}")
except Exception as e:
    print(f"❌ ML Analysis test failed: {e}")
    traceback.print_exc()

# Test 5: Test symptom recognition
print("\n5. Testing Symptom Recognition...")
try:
    from advanced_symptom_recognizer import symptom_recognizer
    test_text = "I have a severe headache and feel dizzy"
    result = symptom_recognizer.recognize_symptoms(test_text)
    print("✅ Symptom Recognition test successful")
    print(f"   - Symptoms found: {len(result.get('symptoms', []))}")
    print(f"   - Confidence: {result.get('confidence_score', 0):.2f}")
    print(f"   - Emergency flags: {result.get('emergency_flags', [])}")
except Exception as e:
    print(f"❌ Symptom Recognition test failed: {e}")
    traceback.print_exc()

print("\n=== Debug Complete ===")
