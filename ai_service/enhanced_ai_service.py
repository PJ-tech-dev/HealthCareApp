"""
Enhanced AI Service with OpenAI GPT Integration
Provides advanced medical symptom analysis and recommendations
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import openai
from dotenv import load_dotenv
import re

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class EnhancedMedicalAI:
    def __init__(self):
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.ai_model = os.getenv('AI_MODEL', 'gpt-3.5-turbo')
        self.max_tokens = int(os.getenv('AI_MAX_TOKENS', '1000'))
        self.temperature = float(os.getenv('AI_TEMPERATURE', '0.3'))
        
        # Initialize OpenAI client
        if self.openai_api_key:
            openai.api_key = self.openai_api_key
            self.ai_enabled = True
            logger.info("OpenAI integration enabled")
        else:
            self.ai_enabled = False
            logger.warning("OpenAI API key not found. Using fallback analysis.")
        
        # Emergency keywords that require immediate medical attention
        self.emergency_keywords = [
            'chest pain', 'difficulty breathing', 'severe bleeding', 'unconscious',
            'stroke symptoms', 'heart attack', 'severe allergic reaction', 'poisoning',
            'severe burns', 'broken bones', 'head injury', 'seizure'
        ]
        
        # Medical disclaimer
        self.medical_disclaimer = """
        ⚠️ IMPORTANT MEDICAL DISCLAIMER:
        This AI analysis is for informational purposes only and should not replace professional medical advice.
        Always consult with qualified healthcare professionals for medical diagnosis and treatment.
        In case of emergency, contact emergency services immediately.
        """

    def analyze_symptoms_with_gpt(self, symptoms: str, user_context: Dict = None) -> Dict[str, Any]:
        """
        Analyze symptoms using OpenAI GPT for enhanced medical insights
        """
        try:
            # Check for emergency symptoms first
            emergency_check = self._check_emergency_symptoms(symptoms)
            if emergency_check['is_emergency']:
                return emergency_check
            
            if not self.ai_enabled:
                return self._fallback_analysis(symptoms)
            
            # Prepare the prompt for GPT
            prompt = self._create_medical_prompt(symptoms, user_context)
            
            # Call OpenAI API
            response = openai.ChatCompletion.create(
                model=self.ai_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical AI assistant. Provide helpful symptom analysis while emphasizing the importance of professional medical consultation. Always include appropriate disclaimers."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            # Parse GPT response
            gpt_analysis = response.choices[0].message.content
            
            # Structure the response
            structured_response = self._structure_gpt_response(gpt_analysis, symptoms)
            
            return structured_response
            
        except Exception as e:
            logger.error(f"GPT analysis error: {str(e)}")
            return self._fallback_analysis(symptoms)

    def _create_medical_prompt(self, symptoms: str, user_context: Dict = None) -> str:
        """Create a comprehensive medical analysis prompt for GPT"""
        
        context_info = ""
        if user_context:
            age = user_context.get('age', 'not specified')
            gender = user_context.get('gender', 'not specified')
            medical_history = user_context.get('medical_history', 'none provided')
            context_info = f"\nPatient context: Age: {age}, Gender: {gender}, Medical History: {medical_history}"
        
        prompt = f"""
        Please analyze the following symptoms and provide a comprehensive medical assessment:
        
        Symptoms: {symptoms}
        {context_info}
        
        Please provide your analysis in the following structured format:
        
        1. SYMPTOM ANALYSIS:
        - Primary symptoms identified
        - Severity assessment (mild/moderate/severe)
        - Possible body systems affected
        
        2. POSSIBLE CONDITIONS:
        - Most likely conditions (with confidence levels)
        - Less likely but possible conditions
        - Red flag symptoms requiring immediate attention
        
        3. RECOMMENDED ACTIONS:
        - Immediate care suggestions
        - When to seek medical attention
        - Lifestyle modifications
        
        4. ALLOPATHIC TREATMENT OPTIONS:
        - Over-the-counter medications
        - Prescription medications (general categories)
        - Medical procedures that might be needed
        
        5. NATURAL/ALTERNATIVE APPROACHES:
        - Herbal remedies
        - Home remedies
        - Dietary recommendations
        - Lifestyle changes
        
        6. PREVENTION:
        - How to prevent recurrence
        - Risk factors to avoid
        
        Remember to:
        - Emphasize the importance of professional medical consultation
        - Include appropriate medical disclaimers
        - Highlight any emergency warning signs
        - Provide confidence levels for your assessments
        """
        
        return prompt

    def _structure_gpt_response(self, gpt_analysis: str, original_symptoms: str) -> Dict[str, Any]:
        """Structure the GPT response into a standardized format"""
        
        # Parse the GPT response and extract structured information
        structured_response = {
            "analysis_type": "gpt_enhanced",
            "timestamp": datetime.now().isoformat(),
            "original_symptoms": original_symptoms,
            "ai_confidence": 0.85,  # High confidence for GPT analysis
            "gpt_analysis": gpt_analysis,
            "structured_analysis": self._parse_gpt_sections(gpt_analysis),
            "emergency_assessment": self._check_emergency_symptoms(original_symptoms),
            "recommendations": {
                "immediate_actions": [],
                "medical_consultation": "Recommended within 24-48 hours",
                "follow_up": "Monitor symptoms and seek immediate care if worsening"
            },
            "disclaimer": self.medical_disclaimer,
            "ai_model_used": self.ai_model,
            "analysis_quality": "enhanced"
        }
        
        return structured_response

    def _parse_gpt_sections(self, gpt_text: str) -> Dict[str, Any]:
        """Parse GPT response into structured sections"""
        
        sections = {
            "symptom_analysis": "",
            "possible_conditions": "",
            "recommended_actions": "",
            "allopathic_treatments": "",
            "natural_approaches": "",
            "prevention": ""
        }
        
        # Use regex to extract sections
        section_patterns = {
            "symptom_analysis": r"1\.\s*SYMPTOM ANALYSIS:(.*?)(?=2\.|$)",
            "possible_conditions": r"2\.\s*POSSIBLE CONDITIONS:(.*?)(?=3\.|$)",
            "recommended_actions": r"3\.\s*RECOMMENDED ACTIONS:(.*?)(?=4\.|$)",
            "allopathic_treatments": r"4\.\s*ALLOPATHIC TREATMENT:(.*?)(?=5\.|$)",
            "natural_approaches": r"5\.\s*NATURAL/ALTERNATIVE:(.*?)(?=6\.|$)",
            "prevention": r"6\.\s*PREVENTION:(.*?)$"
        }
        
        for section, pattern in section_patterns.items():
            match = re.search(pattern, gpt_text, re.DOTALL | re.IGNORECASE)
            if match:
                sections[section] = match.group(1).strip()
        
        return sections

    def _check_emergency_symptoms(self, symptoms: str) -> Dict[str, Any]:
        """Check if symptoms indicate a medical emergency"""
        
        symptoms_lower = symptoms.lower()
        emergency_found = []
        
        for keyword in self.emergency_keywords:
            if keyword in symptoms_lower:
                emergency_found.append(keyword)
        
        is_emergency = len(emergency_found) > 0
        
        return {
            "is_emergency": is_emergency,
            "emergency_symptoms": emergency_found,
            "emergency_message": "🚨 SEEK IMMEDIATE MEDICAL ATTENTION 🚨" if is_emergency else "",
            "emergency_actions": [
                "Call emergency services (911/999/112)",
                "Go to nearest emergency room",
                "Do not delay seeking medical care"
            ] if is_emergency else []
        }

    def _fallback_analysis(self, symptoms: str) -> Dict[str, Any]:
        """Fallback analysis when GPT is not available"""
        
        return {
            "analysis_type": "fallback",
            "timestamp": datetime.now().isoformat(),
            "original_symptoms": symptoms,
            "ai_confidence": 0.6,
            "message": "Basic symptom analysis (GPT unavailable)",
            "recommendations": {
                "immediate_actions": ["Rest", "Stay hydrated", "Monitor symptoms"],
                "medical_consultation": "Consult healthcare provider if symptoms persist",
                "follow_up": "Seek medical attention if symptoms worsen"
            },
            "emergency_assessment": self._check_emergency_symptoms(symptoms),
            "disclaimer": self.medical_disclaimer,
            "analysis_quality": "basic"
        }

    def get_medicine_recommendations(self, condition: str, symptoms: str) -> Dict[str, Any]:
        """Get AI-powered medicine recommendations"""
        
        if not self.ai_enabled:
            return {"error": "AI service not available", "recommendations": []}
        
        try:
            prompt = f"""
            Based on the condition '{condition}' and symptoms '{symptoms}', provide medicine recommendations in the following categories:
            
            1. Over-the-counter medications
            2. Prescription medications (general categories)
            3. Natural/herbal remedies
            4. Dosage guidelines (general)
            5. Potential side effects to watch for
            6. Drug interactions to be aware of
            
            Please emphasize the importance of consulting healthcare providers before taking any medications.
            """
            
            response = openai.ChatCompletion.create(
                model=self.ai_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a pharmaceutical AI assistant. Provide medication information while emphasizing professional medical consultation."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=800,
                temperature=0.2
            )
            
            return {
                "recommendations": response.choices[0].message.content,
                "disclaimer": "Always consult healthcare providers before taking medications",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Medicine recommendation error: {str(e)}")
            return {"error": "Unable to generate recommendations", "recommendations": []}

    def get_health_insights(self, user_data: Dict) -> Dict[str, Any]:
        """Generate personalized health insights"""
        
        if not self.ai_enabled:
            return {"insights": ["AI insights not available"], "quality": "basic"}
        
        try:
            prompt = f"""
            Based on the following user health data, provide personalized health insights:
            
            User Data: {json.dumps(user_data, indent=2)}
            
            Please provide:
            1. Health risk assessment
            2. Preventive care recommendations
            3. Lifestyle optimization suggestions
            4. Screening recommendations based on age/gender
            5. Wellness goals
            """
            
            response = openai.ChatCompletion.create(
                model=self.ai_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a health insights AI. Provide personalized health recommendations based on user data."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=600,
                temperature=0.4
            )
            
            return {
                "insights": response.choices[0].message.content,
                "quality": "enhanced",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Health insights error: {str(e)}")
            return {"insights": ["Unable to generate insights"], "quality": "error"}

# Initialize the enhanced AI service
enhanced_ai = EnhancedMedicalAI()
