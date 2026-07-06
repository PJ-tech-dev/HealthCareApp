"""
Gemini AI Service Integration
Provides medical symptom analysis and recommendations using Google's Gemini AI
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import google.generativeai as genai
from dotenv import load_dotenv
import re

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class GeminiMedicalAI:
    def __init__(self):
        self.gemini_api_key = os.getenv('GEMINI_API_KEY')
        self.ai_model = os.getenv('AI_MODEL', 'gemini-1.5-flash')
        self.max_tokens = int(os.getenv('AI_MAX_TOKENS', '1000'))
        self.temperature = float(os.getenv('AI_TEMPERATURE', '0.3'))
        
        # Initialize Gemini client
        if self.gemini_api_key:
            genai.configure(api_key=self.gemini_api_key)
            self.model = genai.GenerativeModel(self.ai_model)
            self.ai_enabled = True
            logger.info(f"Gemini AI integration enabled with model: {self.ai_model}")
        else:
            self.ai_enabled = False
            self.model = None
            logger.warning("Gemini API key not found. Using fallback analysis.")
        
        # Medical disclaimer
        self.medical_disclaimer = """
        IMPORTANT MEDICAL DISCLAIMER: This AI analysis is for informational purposes only 
        and should not replace professional medical advice, diagnosis, or treatment. 
        Always consult with qualified healthcare providers for medical concerns.
        In case of emergency, contact emergency services immediately.
        """
        
        # Emergency keywords for immediate medical attention
        self.emergency_keywords = [
            'chest pain', 'difficulty breathing', 'severe bleeding', 'unconscious',
            'stroke symptoms', 'heart attack', 'severe allergic reaction', 'poisoning',
            'severe burns', 'head injury', 'seizure', 'choking'
        ]

    def analyze_symptoms_with_gemini(self, symptoms: str, user_context: Dict = None) -> Dict:
        """
        Analyze symptoms using Gemini AI
        """
        if not self.ai_enabled:
            return self._fallback_analysis(symptoms)
        
        try:
            # Prepare the prompt for Gemini
            prompt = self._create_medical_prompt(symptoms, user_context or {})
            
            # Configure generation parameters
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=self.max_tokens,
                temperature=self.temperature,
                top_p=0.8,
                top_k=40
            )
            
            # Call Gemini API with appropriate safety settings
            safety_settings = [
                {
                    "category": "HARM_CATEGORY_HARASSMENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_HATE_SPEECH",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                },
                {
                    "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                    "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                }
            ]

            response = self.model.generate_content(
                prompt,
                generation_config=generation_config,
                safety_settings=safety_settings
            )
            
            # Parse Gemini response
            gemini_analysis = response.text
            
            # Structure the response
            structured_response = self._structure_gemini_response(gemini_analysis, symptoms)
            
            return structured_response
            
        except Exception as e:
            logger.error(f"Gemini AI analysis error: {str(e)}")
            return self._fallback_analysis(symptoms, error=str(e))

    def _create_medical_prompt(self, symptoms: str, user_context: Dict) -> str:
        """Create a comprehensive medical analysis prompt for Gemini"""
        
        age = user_context.get('age', 'not specified')
        gender = user_context.get('gender', 'not specified')
        medical_history = user_context.get('medical_history', 'none provided')
        medications = user_context.get('current_medications', 'none provided')
        
        prompt = f"""
        You are a medical AI assistant providing symptom analysis. Please analyze the following symptoms and provide a structured response.

        PATIENT INFORMATION:
        - Symptoms: {symptoms}
        - Age: {age}
        - Gender: {gender}
        - Medical History: {medical_history}
        - Current Medications: {medications}

        Please provide a comprehensive analysis in the following format:

        ## SYMPTOM ANALYSIS
        [Detailed analysis of the reported symptoms]

        ## POSSIBLE CONDITIONS
        [List 3-5 possible conditions that could explain these symptoms, ranked by likelihood]

        ## SEVERITY ASSESSMENT
        [Assess the urgency level: LOW, MODERATE, HIGH, or EMERGENCY]

        ## RECOMMENDATIONS
        [Specific recommendations for next steps]

        ## RED FLAGS
        [Warning signs that would require immediate medical attention]

        ## SELF-CARE MEASURES
        [Safe self-care measures that might help with symptoms]

        ## WHEN TO SEEK CARE
        [Clear guidance on when to see a doctor or seek emergency care]

        Remember to emphasize that this is not a substitute for professional medical advice and encourage consultation with healthcare providers.
        """
        
        return prompt

    def _structure_gemini_response(self, gemini_analysis: str, original_symptoms: str) -> Dict:
        """Structure the Gemini response into a standardized format"""
        
        # Parse the Gemini response and extract structured information
        structured_response = {
            "analysis_type": "gemini_enhanced",
            "timestamp": datetime.now().isoformat(),
            "original_symptoms": original_symptoms,
            "ai_confidence": 0.85,  # High confidence for Gemini analysis
            "gemini_analysis": gemini_analysis,
            "structured_analysis": self._parse_gemini_sections(gemini_analysis),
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

    def _parse_gemini_sections(self, analysis: str) -> Dict:
        """Parse Gemini response into structured sections"""
        sections = {
            "symptom_analysis": "",
            "possible_conditions": [],
            "severity_assessment": "MODERATE",
            "recommendations": [],
            "red_flags": [],
            "self_care": [],
            "when_to_seek_care": ""
        }
        
        try:
            # Extract sections using regex patterns
            if "## SYMPTOM ANALYSIS" in analysis:
                sections["symptom_analysis"] = self._extract_section(analysis, "SYMPTOM ANALYSIS", "POSSIBLE CONDITIONS")
            
            if "## POSSIBLE CONDITIONS" in analysis:
                conditions_text = self._extract_section(analysis, "POSSIBLE CONDITIONS", "SEVERITY ASSESSMENT")
                sections["possible_conditions"] = self._extract_list_items(conditions_text)
            
            if "## SEVERITY ASSESSMENT" in analysis:
                severity_text = self._extract_section(analysis, "SEVERITY ASSESSMENT", "RECOMMENDATIONS")
                sections["severity_assessment"] = self._extract_severity(severity_text)
            
            if "## RECOMMENDATIONS" in analysis:
                rec_text = self._extract_section(analysis, "RECOMMENDATIONS", "RED FLAGS")
                sections["recommendations"] = self._extract_list_items(rec_text)
            
            if "## RED FLAGS" in analysis:
                flags_text = self._extract_section(analysis, "RED FLAGS", "SELF-CARE MEASURES")
                sections["red_flags"] = self._extract_list_items(flags_text)
            
            if "## SELF-CARE MEASURES" in analysis:
                care_text = self._extract_section(analysis, "SELF-CARE MEASURES", "WHEN TO SEEK CARE")
                sections["self_care"] = self._extract_list_items(care_text)
            
            if "## WHEN TO SEEK CARE" in analysis:
                sections["when_to_seek_care"] = self._extract_section(analysis, "WHEN TO SEEK CARE", None)
                
        except Exception as e:
            logger.warning(f"Error parsing Gemini sections: {e}")
        
        return sections

    def _extract_section(self, text: str, start_marker: str, end_marker: str = None) -> str:
        """Extract text between section markers"""
        start_pattern = f"## {start_marker}"
        start_idx = text.find(start_pattern)
        
        if start_idx == -1:
            return ""
        
        start_idx += len(start_pattern)
        
        if end_marker:
            end_pattern = f"## {end_marker}"
            end_idx = text.find(end_pattern, start_idx)
            if end_idx != -1:
                return text[start_idx:end_idx].strip()
        
        return text[start_idx:].strip()

    def _extract_list_items(self, text: str) -> List[str]:
        """Extract list items from text"""
        items = []
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('-') or line.startswith('•') or line.startswith('*'):
                items.append(line[1:].strip())
            elif line and not line.startswith('#'):
                items.append(line)
        return [item for item in items if item]

    def _extract_severity(self, text: str) -> str:
        """Extract severity level from text"""
        text_upper = text.upper()
        if "EMERGENCY" in text_upper:
            return "EMERGENCY"
        elif "HIGH" in text_upper:
            return "HIGH"
        elif "MODERATE" in text_upper:
            return "MODERATE"
        elif "LOW" in text_upper:
            return "LOW"
        return "MODERATE"

    def _check_emergency_symptoms(self, symptoms: str) -> Dict:
        """Check for emergency symptoms"""
        symptoms_lower = symptoms.lower()
        emergency_found = []
        
        for keyword in self.emergency_keywords:
            if keyword in symptoms_lower:
                emergency_found.append(keyword)
        
        return {
            "is_emergency": len(emergency_found) > 0,
            "emergency_keywords_found": emergency_found,
            "emergency_message": "SEEK IMMEDIATE MEDICAL ATTENTION" if emergency_found else None
        }

    def _fallback_analysis(self, symptoms: str, error: str = None) -> Dict:
        """Provide fallback analysis when Gemini is not available"""
        return {
            "analysis_type": "fallback",
            "timestamp": datetime.now().isoformat(),
            "original_symptoms": symptoms,
            "ai_confidence": 0.3,
            "error": error,
            "message": "Gemini AI service not available. Please configure GEMINI_API_KEY.",
            "basic_analysis": f"Reported symptoms: {symptoms}",
            "emergency_assessment": self._check_emergency_symptoms(symptoms),
            "recommendations": {
                "immediate_actions": ["Consult with a healthcare provider"],
                "medical_consultation": "Recommended as soon as possible",
                "follow_up": "Monitor symptoms closely"
            },
            "disclaimer": self.medical_disclaimer,
            "analysis_quality": "basic"
        }

    def get_medicine_recommendations(self, symptoms: str, user_context: Dict = None) -> Dict:
        """Get medicine recommendations using Gemini AI"""
        if not self.ai_enabled:
            return {"error": "Gemini AI not available", "recommendations": []}

        try:
            prompt = f"""
            Based on the following symptoms, provide general information about over-the-counter medications
            that might help alleviate symptoms. Always emphasize consulting healthcare providers.

            Symptoms: {symptoms}
            User Context: {json.dumps(user_context or {}, indent=2)}

            Please provide:
            1. General OTC medication categories that might help
            2. Important warnings and contraindications
            3. When to avoid self-medication
            4. Emphasis on professional medical consultation

            Format as a helpful but cautious response.
            """

            response = self.model.generate_content(prompt)

            return {
                "recommendations": response.text,
                "disclaimer": "Always consult healthcare providers before taking medications",
                "timestamp": datetime.now().isoformat(),
                "ai_model": self.ai_model
            }

        except Exception as e:
            logger.error(f"Medicine recommendation error: {str(e)}")
            return {"error": "Unable to generate recommendations", "recommendations": []}

    def chat_response(self, message: str, context: str = "general", chat_history: List = None, image_data: str = None, user_health_profile: Dict = None) -> Dict:
        """Generate chat response using Gemini AI with optional image analysis"""
        if not self.ai_enabled:
            return {
                "response": "I'm sorry, but the AI chat service is currently unavailable. Please try again later.",
                "confidence": 0.1,
                "error": "Gemini AI not configured"
            }

        try:
            # Build conversation context
            conversation_context = ""
            if chat_history:
                for msg in chat_history[-5:]:  # Last 5 messages for context
                    role = msg.get('role', 'user')
                    content = msg.get('content', '')
                    conversation_context += f"{role.title()}: {content}\n"

            # Build user health profile context
            health_context = ""
            if user_health_profile:
                logger.info(f"Using user health profile: {user_health_profile}")
                health_context = f"""

                USER HEALTH PROFILE:
                Personal Info: Age {user_health_profile.get('personalInfo', {}).get('age', 'unknown')},
                Gender: {user_health_profile.get('personalInfo', {}).get('gender', 'unknown')},
                Height: {user_health_profile.get('personalInfo', {}).get('height', 'unknown')} cm,
                Weight: {user_health_profile.get('personalInfo', {}).get('weight', 'unknown')} kg
                BMI: {user_health_profile.get('personalInfo', {}).get('bmi', 'unknown')}

                Medical History:
                - Blood Type: {user_health_profile.get('medicalHistory', {}).get('bloodType', 'unknown')}
                - Chronic Conditions: {', '.join(user_health_profile.get('medicalHistory', {}).get('chronicConditions', [])) or 'None reported'}
                - Allergies: {', '.join(user_health_profile.get('medicalHistory', {}).get('allergies', [])) or 'None reported'}
                - Current Medications: {', '.join(user_health_profile.get('medicalHistory', {}).get('currentMedications', [])) or 'None reported'}
                - Past Surgeries: {', '.join(user_health_profile.get('medicalHistory', {}).get('pastSurgeries', [])) or 'None reported'}
                - Family History: {', '.join(user_health_profile.get('medicalHistory', {}).get('familyHistory', [])) or 'None reported'}

                Lifestyle:
                - Smoking: {user_health_profile.get('lifestyle', {}).get('smokingStatus', 'unknown')}
                - Alcohol: {user_health_profile.get('lifestyle', {}).get('alcoholConsumption', 'unknown')}
                - Exercise: {user_health_profile.get('lifestyle', {}).get('exerciseFrequency', 'unknown')}
                - Diet: {user_health_profile.get('lifestyle', {}).get('dietType', 'unknown')}
                - Sleep: {user_health_profile.get('lifestyle', {}).get('sleepHours', 'unknown')} hours/night
                - Stress Level: {user_health_profile.get('lifestyle', {}).get('stressLevel', 'unknown')}

                Please use this information to provide personalized health advice and recommendations.
                """

            # Create chat prompt
            if image_data:
                chat_prompt = f"""
                You are a medical AI assistant with expertise in analyzing medical images and symptoms.
                Analyze the provided image for any health-related symptoms, conditions, or concerns.

                Context: {context}
                {health_context}

                Previous conversation:
                {conversation_context}

                User message: {message}

                IMPORTANT: Format your response in a clear, point-wise manner using the following structure:

                ## 🔍 Image Analysis
                • [What you observe in the image]
                • [Key visual findings]

                ## ⚠️ Health Observations
                • [Possible health-related concerns]
                • [Symptoms identified]

                ## 💡 Personalized Recommendations
                • [Specific advice based on user's health profile]
                • [Lifestyle recommendations]
                • [Preventive measures]

                ## 🏥 Medical Guidance
                • [When to see a doctor]
                • [Urgency level assessment]
                • [What to tell your healthcare provider]

                ## ⚡ Important Disclaimers
                • This analysis is for informational purposes only
                • Not a substitute for professional medical diagnosis
                • Always consult healthcare providers for medical concerns

                Use bullet points, clear headings, and organize information logically. Be concise but comprehensive.
                Consider the user's medical history, current medications, and health conditions when providing advice.
                """
            else:
                chat_prompt = f"""
                You are a helpful and empathetic AI health assistant. Provide accurate, helpful health information
                while being professional and caring. Always encourage users to consult healthcare providers for
                serious concerns.

                Context: {context}
                {health_context}

                Previous conversation:
                {conversation_context}

                Current user message: {message}

                IMPORTANT: Format your response in a clear, point-wise manner using the following structure:

                ## 🎯 Understanding Your Query
                • [Brief summary of what you're asking about]
                • [Key health concerns identified]

                ## 💡 Health Information & Advice
                • [Main health information points]
                • [Evidence-based recommendations]
                • [Personalized advice based on user profile]

                ## 🏥 Medical Recommendations
                • [When to see a healthcare provider]
                • [What symptoms to watch for]
                • [Urgency level assessment]

                ## 🌟 Lifestyle & Prevention Tips
                • [Preventive measures]
                • [Lifestyle modifications]
                • [Self-care recommendations]

                ## ⚠️ Important Notes
                • [Key disclaimers]
                • [Safety considerations]
                • [When to seek immediate care]

                Use bullet points, clear headings, and organize information logically. Be concise but comprehensive.
                Consider the user's health profile including chronic conditions, allergies, current medications,
                and lifestyle factors when providing recommendations. Always emphasize consulting healthcare providers
                for serious medical concerns.
                """

            # Configure generation for chat
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=600 if image_data else 500,  # More tokens for image analysis
                temperature=0.7,  # More conversational
                top_p=0.8,
                top_k=40
            )

            # Prepare content for Gemini
            if image_data:
                # Handle image analysis
                import base64
                import io
                from PIL import Image

                # Extract base64 data
                if ',' in image_data:
                    image_data = image_data.split(',')[1]

                # Convert to PIL Image
                image_bytes = base64.b64decode(image_data)
                image = Image.open(io.BytesIO(image_bytes))

                # Generate response with image
                response = self.model.generate_content(
                    [chat_prompt, image],
                    generation_config=generation_config,
                    safety_settings=[
                        {
                            "category": "HARM_CATEGORY_HARASSMENT",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        },
                        {
                            "category": "HARM_CATEGORY_HATE_SPEECH",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        },
                        {
                            "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        },
                        {
                            "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        }
                    ]
                )
            else:
                # Generate text-only response
                response = self.model.generate_content(
                    chat_prompt,
                    generation_config=generation_config,
                    safety_settings=[
                        {
                            "category": "HARM_CATEGORY_HARASSMENT",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        },
                        {
                            "category": "HARM_CATEGORY_HATE_SPEECH",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        },
                        {
                            "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        },
                        {
                            "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                            "threshold": "BLOCK_MEDIUM_AND_ABOVE"
                        }
                    ]
                )

            return {
                "response": response.text,
                "confidence": 0.85 if image_data else 0.8,
                "timestamp": datetime.now().isoformat(),
                "ai_model": self.ai_model,
                "context": context,
                "image_analyzed": bool(image_data)
            }

        except Exception as e:
            logger.error(f"Chat response error: {str(e)}")
            return {
                "response": "I'm sorry, I'm having trouble processing your request right now. Please try again later.",
                "confidence": 0.1,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

# Create global instance
gemini_ai = GeminiMedicalAI()
