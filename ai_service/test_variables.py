#!/usr/bin/env python3
"""
Test script to check variables in the running app
"""

import requests
import json

def test_app_variables():
    """Test the app variables by making requests"""
    print("=== Testing App Variables ===")
    
    # Test status endpoint
    try:
        response = requests.get('http://localhost:5001/ai/status')
        print(f"Status endpoint: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"AI Enhanced: {data.get('ai_enhanced', 'NOT_FOUND')}")
            print(f"ML Enhanced: {data.get('ml_enhanced', 'NOT_FOUND')}")
            print(f"Enhanced Medical AI: {data.get('enhanced_medical_ai', 'NOT_FOUND')}")
            print(f"Capabilities: {len(data.get('capabilities', []))}")
            for cap in data.get('capabilities', []):
                print(f"  - {cap}")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Status test failed: {e}")
    
    # Test enhanced medical AI endpoint
    try:
        response = requests.post(
            'http://localhost:5001/ai/allopathic-naturopathic-recommendations',
            json={'condition': 'headache', 'symptoms': ['pain'], 'user_id': 'test'}
        )
        print(f"\nEnhanced Medical AI endpoint: {response.status_code}")
        if response.status_code == 200:
            print("✅ Enhanced Medical AI endpoints are working!")
        else:
            print(f"❌ Enhanced Medical AI endpoints not working: {response.text[:200]}")
    except Exception as e:
        print(f"Enhanced Medical AI test failed: {e}")
    
    # Test ML endpoint
    try:
        response = requests.post(
            'http://localhost:5001/ai/ml-analyze',
            json={'symptoms': 'headache', 'user_id': 'test'}
        )
        print(f"\nML endpoint: {response.status_code}")
        if response.status_code == 200:
            print("✅ ML endpoints are working!")
        else:
            print(f"❌ ML endpoints not working: {response.text[:200]}")
    except Exception as e:
        print(f"ML test failed: {e}")

if __name__ == "__main__":
    test_app_variables()
