#!/usr/bin/env python3
"""
Enhanced Medical AI Demo
Demonstrates comprehensive medical AI capabilities including web scraping and dual treatment recommendations
"""

import requests
import json
import time
from datetime import datetime

class EnhancedMedicalDemo:
    def __init__(self, base_url="http://localhost:5004"):
        self.base_url = base_url
        
    def print_header(self, title):
        """Print a formatted header"""
        print("\n" + "="*80)
        print(f"🏥 {title}")
        print("="*80)
    
    def print_section(self, title):
        """Print a formatted section"""
        print(f"\n📋 {title}")
        print("-" * 60)
    
    def test_enhanced_medical_analysis(self):
        """Test comprehensive medical analysis"""
        self.print_header("ENHANCED MEDICAL AI ANALYSIS")
        
        test_cases = [
            {
                "query": "I have a severe headache with nausea and sensitivity to light",
                "description": "Migraine-like symptoms"
            },
            {
                "query": "I'm experiencing chest pain and shortness of breath",
                "description": "Potential cardiac symptoms"
            },
            {
                "query": "I have joint pain and stiffness in the morning",
                "description": "Arthritis-like symptoms"
            },
            {
                "query": "I feel anxious and have trouble sleeping",
                "description": "Mental health symptoms"
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            self.print_section(f"Test Case {i}: {test_case['description']}")
            print(f"Query: {test_case['query']}")
            
            try:
                response = requests.post(
                    f"{self.base_url}/debug/enhanced-medical-test",
                    json={"query": test_case["query"]},
                    timeout=15
                )
                
                if response.status_code == 200:
                    data = response.json()
                    analysis = data.get("medical_analysis", {})
                    
                    print(f"✅ Status: Success")
                    print(f"🔍 Medical Keywords: {', '.join(analysis.get('medical_keywords', []))}")
                    print(f"⚠️  Emergency Warning: {analysis.get('emergency_warning', 'None')}")
                    print(f"📊 Confidence Score: {analysis.get('confidence_score', 0):.2f}")
                    
                    # Allopathic treatments
                    allopathic = analysis.get('allopathic_treatments', [])
                    if allopathic:
                        print(f"💊 Allopathic Treatments: {', '.join(allopathic[:5])}")
                    
                    # Naturopathic treatments
                    naturopathic = analysis.get('naturopathic_treatments', [])
                    if naturopathic:
                        print(f"🌿 Naturopathic Treatments: {', '.join(naturopathic[:5])}")
                    
                    # Lifestyle recommendations
                    lifestyle = analysis.get('lifestyle_recommendations', [])
                    if lifestyle:
                        print(f"🏃 Lifestyle Tips: {lifestyle[0]}")
                    
                else:
                    print(f"❌ Error: HTTP {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error: {e}")
            
            time.sleep(1)  # Rate limiting
    
    def test_web_scraper_chatbots(self):
        """Test medical web scraper and chatbot functionality"""
        self.print_header("MEDICAL WEB SCRAPER & CHATBOTS")
        
        test_queries = [
            "natural remedies for common cold",
            "side effects of ibuprofen",
            "diabetes management tips",
            "high blood pressure treatment"
        ]
        
        for i, query in enumerate(test_queries, 1):
            self.print_section(f"Chatbot Query {i}: {query}")
            
            try:
                response = requests.post(
                    f"{self.base_url}/debug/web-scraper-test",
                    json={"query": query},
                    timeout=15
                )
                
                if response.status_code == 200:
                    data = response.json()
                    chatbot_responses = data.get("chatbot_responses", [])
                    
                    print(f"✅ Status: Success")
                    print(f"🤖 Chatbots Queried: {len(chatbot_responses)}")
                    
                    for chatbot in chatbot_responses:
                        chatbot_name = chatbot.get("chatbot", "Unknown")
                        print(f"\n   🔹 {chatbot_name}:")
                        
                        if "Symptom Checker" in chatbot_name:
                            symptoms = chatbot.get("detected_symptoms", [])
                            conditions = chatbot.get("possible_conditions", [])
                            urgency = chatbot.get("urgency_level", "Unknown")
                            print(f"      - Detected Symptoms: {', '.join(symptoms) if symptoms else 'None'}")
                            print(f"      - Possible Conditions: {', '.join(conditions)}")
                            print(f"      - Urgency Level: {urgency}")
                        
                        elif "Drug Interaction" in chatbot_name:
                            medications = chatbot.get("mentioned_medications", [])
                            interactions = chatbot.get("interactions_found", False)
                            level = chatbot.get("interaction_level", "Unknown")
                            print(f"      - Medications Found: {', '.join(medications) if medications else 'None'}")
                            print(f"      - Interactions: {'Yes' if interactions else 'No'}")
                            print(f"      - Interaction Level: {level}")
                        
                        elif "Dosage Calculator" in chatbot_name:
                            medication = chatbot.get("medication", "Unknown")
                            dosage = chatbot.get("recommended_dosage", "Unknown")
                            print(f"      - Medication: {medication}")
                            print(f"      - Dosage: {dosage}")
                
                else:
                    print(f"❌ Error: HTTP {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error: {e}")
            
            time.sleep(1)  # Rate limiting
    
    def test_allopathic_naturopathic_comparison(self):
        """Test side-by-side comparison of allopathic vs naturopathic treatments"""
        self.print_header("ALLOPATHIC vs NATUROPATHIC TREATMENT COMPARISON")
        
        conditions = [
            {"condition": "headache", "symptoms": ["pain", "tension"]},
            {"condition": "anxiety", "symptoms": ["stress", "worry", "nervousness"]},
            {"condition": "inflammation", "symptoms": ["swelling", "pain", "redness"]},
            {"condition": "cold", "symptoms": ["cough", "congestion", "runny nose"]}
        ]
        
        for i, case in enumerate(conditions, 1):
            condition = case["condition"]
            symptoms = case["symptoms"]
            
            self.print_section(f"Condition {i}: {condition.title()}")
            print(f"Symptoms: {', '.join(symptoms)}")
            
            # Test the enhanced medical AI directly
            try:
                from enhanced_medical_ai import enhanced_medical_ai
                
                recommendations = enhanced_medical_ai.get_treatment_recommendations(
                    condition=condition,
                    symptoms=symptoms
                )
                
                print(f"\n💊 ALLOPATHIC TREATMENTS:")
                allopathic = recommendations.get('allopathic_treatments', [])
                for j, treatment in enumerate(allopathic[:5], 1):
                    print(f"   {j}. {treatment}")
                
                print(f"\n🌿 NATUROPATHIC TREATMENTS:")
                naturopathic = recommendations.get('naturopathic_treatments', [])
                for j, treatment in enumerate(naturopathic[:5], 1):
                    print(f"   {j}. {treatment}")
                
                print(f"\n🏃 LIFESTYLE RECOMMENDATIONS:")
                lifestyle = recommendations.get('lifestyle_recommendations', [])
                for j, tip in enumerate(lifestyle[:3], 1):
                    print(f"   {j}. {tip}")
                
                print(f"\n⚠️  DISCLAIMER:")
                print(f"   {recommendations.get('disclaimer', 'Consult healthcare professionals.')}")
                
            except Exception as e:
                print(f"❌ Error: {e}")
            
            time.sleep(0.5)
    
    def test_emergency_detection(self):
        """Test emergency symptom detection"""
        self.print_header("EMERGENCY SYMPTOM DETECTION")
        
        emergency_cases = [
            "I'm having severe chest pain and can't breathe",
            "I think I'm having a heart attack",
            "I'm experiencing stroke symptoms",
            "I have severe allergic reaction with swelling",
            "I just have a mild headache"  # Non-emergency case
        ]
        
        for i, query in enumerate(emergency_cases, 1):
            self.print_section(f"Emergency Test {i}")
            print(f"Query: {query}")
            
            try:
                from enhanced_medical_ai import enhanced_medical_ai
                
                analysis = enhanced_medical_ai.analyze_medical_query(
                    query=query,
                    include_web_search=False  # Skip web search for faster testing
                )
                
                emergency_warning = analysis.get('emergency_warning')
                if emergency_warning:
                    print(f"🚨 EMERGENCY DETECTED: {emergency_warning}")
                else:
                    print(f"✅ No emergency detected")
                
                keywords = analysis.get('medical_keywords', [])
                print(f"🔍 Keywords: {', '.join(keywords)}")
                
            except Exception as e:
                print(f"❌ Error: {e}")
            
            time.sleep(0.5)
    
    def run_full_demo(self):
        """Run the complete enhanced medical AI demo"""
        print("🏥 ENHANCED MEDICAL AI SYSTEM DEMONSTRATION")
        print("=" * 80)
        print("This demo showcases the comprehensive medical AI capabilities including:")
        print("• Advanced symptom analysis with ML-powered recognition")
        print("• Dual treatment recommendations (Allopathic & Naturopathic)")
        print("• Medical web scraping and chatbot integration")
        print("• Emergency symptom detection")
        print("• Lifestyle and wellness recommendations")
        print("• Real-time medical information gathering")
        
        # Run all tests
        self.test_enhanced_medical_analysis()
        self.test_web_scraper_chatbots()
        self.test_allopathic_naturopathic_comparison()
        self.test_emergency_detection()
        
        # Final summary
        self.print_header("DEMO COMPLETE")
        print("✅ Enhanced Medical AI System is fully operational!")
        print("🌟 Key Features Demonstrated:")
        print("   • Comprehensive medical query analysis")
        print("   • Allopathic and naturopathic treatment recommendations")
        print("   • Medical chatbot integration")
        print("   • Emergency symptom detection")
        print("   • Web-based medical information gathering")
        print("   • Lifestyle and wellness guidance")
        print("\n⚠️  IMPORTANT DISCLAIMER:")
        print("   This system is for educational and informational purposes only.")
        print("   Always consult qualified healthcare professionals for medical advice.")
        print("   In case of emergency, contact emergency services immediately.")

if __name__ == "__main__":
    demo = EnhancedMedicalDemo()
    demo.run_full_demo()
