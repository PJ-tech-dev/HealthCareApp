#!/usr/bin/env python3
"""
Test script to check registered routes
"""

import requests
import json

def test_routes():
    """Test available routes"""
    print("=== Testing Available Routes ===")
    
    # Test basic endpoints
    basic_endpoints = [
        '/ai/status',
        '/ai/analyze',
        '/ai/recommend',
        '/ai/emergency-check'
    ]
    
    # Test ML endpoints
    ml_endpoints = [
        '/ai/ml-analyze',
        '/ai/ml-recommend',
        '/ai/symptom-recognize',
        '/ai/chatbot-query'
    ]
    
    # Test Enhanced Medical AI endpoints
    enhanced_endpoints = [
        '/ai/allopathic-naturopathic-recommendations',
        '/ai/emergency-assessment',
        '/ai/medical-research',
        '/ai/debug-variables'
    ]
    
    all_endpoints = basic_endpoints + ml_endpoints + enhanced_endpoints
    
    for endpoint in all_endpoints:
        try:
            if endpoint in ['/ai/status']:
                response = requests.get(f'http://localhost:5001{endpoint}')
            else:
                # Use POST for other endpoints with minimal data
                response = requests.post(
                    f'http://localhost:5001{endpoint}',
                    json={'test': 'data', 'user_id': 'test'}
                )
            
            if response.status_code == 404:
                print(f"❌ {endpoint}: NOT FOUND (404)")
            elif response.status_code in [200, 400, 500]:
                print(f"✅ {endpoint}: AVAILABLE ({response.status_code})")
            else:
                print(f"⚠️  {endpoint}: UNKNOWN ({response.status_code})")
                
        except Exception as e:
            print(f"❌ {endpoint}: ERROR - {e}")

if __name__ == "__main__":
    test_routes()
