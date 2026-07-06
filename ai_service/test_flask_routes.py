#!/usr/bin/env python3
"""
Test script to check Flask routes directly
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_flask_routes():
    """Test Flask routes directly"""
    print("=== Testing Flask Routes ===")
    
    try:
        # Import the Flask app
        from app import app
        
        print(f"Flask app imported successfully")
        print(f"App name: {app.name}")
        
        # Get all registered routes
        routes = []
        for rule in app.url_map.iter_rules():
            routes.append({
                'endpoint': rule.endpoint,
                'methods': list(rule.methods),
                'rule': rule.rule
            })
        
        print(f"\nTotal registered routes: {len(routes)}")
        
        # Filter AI routes
        ai_routes = [r for r in routes if '/ai/' in r['rule']]
        print(f"AI routes: {len(ai_routes)}")
        
        # Print all AI routes
        for route in ai_routes:
            methods = [m for m in route['methods'] if m not in ['HEAD', 'OPTIONS']]
            print(f"  {route['rule']} - {methods}")
        
        # Check for specific Enhanced Medical AI routes
        enhanced_routes = [
            '/ai/allopathic-naturopathic-recommendations',
            '/ai/enhanced-medical-analysis',
            '/ai/comprehensive-medical-search',
            '/ai/medical-chatbot-query'
        ]
        
        print(f"\nChecking Enhanced Medical AI routes:")
        for route in enhanced_routes:
            found = any(r['rule'] == route for r in ai_routes)
            status = "✅ FOUND" if found else "❌ MISSING"
            print(f"  {route}: {status}")
        
        # Check debug endpoint
        debug_found = any(r['rule'] == '/ai/debug-variables' for r in routes)
        print(f"\nDebug endpoint: {'✅ FOUND' if debug_found else '❌ MISSING'}")
        
    except Exception as e:
        print(f"Error testing Flask routes: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_flask_routes()
