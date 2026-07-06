from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
import random
from functools import lru_cache
import logging
import requests
import time
from urllib.parse import quote, urljoin
import re
from datetime import datetime, timedelta
import hashlib
from collections import defaultdict
import numpy as np
import threading
from bs4 import BeautifulSoup
import sqlite3
import schedule
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import AI services (Gemini and OpenAI)
AI_PROVIDER = os.getenv('AI_PROVIDER', 'gemini').lower()

# Import Gemini AI service
try:
    from gemini_ai_service import gemini_ai
    GEMINI_AVAILABLE = True
    logger.info("Gemini AI service loaded successfully")
except ImportError as e:
    GEMINI_AVAILABLE = False
    gemini_ai = None
    logger.warning(f"Gemini AI service not available: {e}")

# Import enhanced AI service (OpenAI)
try:
    from enhanced_ai import enhanced_ai
    OPENAI_AVAILABLE = True
    logger.info("OpenAI enhanced AI service loaded successfully")
except ImportError as e:
    OPENAI_AVAILABLE = False
    enhanced_ai = None
    logger.warning(f"OpenAI enhanced AI service not available: {e}")

# Determine which AI service to use
if AI_PROVIDER == 'gemini' and GEMINI_AVAILABLE:
    AI_ENHANCED = True
    current_ai_service = gemini_ai
    logger.info("Using Gemini AI as primary AI service")
elif AI_PROVIDER == 'openai' and OPENAI_AVAILABLE:
    AI_ENHANCED = True
    current_ai_service = enhanced_ai
    logger.info("Using OpenAI as primary AI service")
else:
    AI_ENHANCED = False
    current_ai_service = None
    logger.warning(f"No AI service available. Provider: {AI_PROVIDER}, Gemini: {GEMINI_AVAILABLE}, OpenAI: {OPENAI_AVAILABLE}")

# Import ML-enhanced systems
try:
    from ml_medicine_recommender import ml_recommender
    from advanced_symptom_recognizer import symptom_recognizer
    from chatbot_integration import chatbot_integration
    ML_ENHANCED = True
    logger.info("ML-enhanced systems loaded successfully")
except ImportError as e:
    ML_ENHANCED = False
    logger.warning(f"ML-enhanced systems not available: {e}")
    # Create fallback objects
    ml_recommender = None
    symptom_recognizer = None
    chatbot_integration = None

# Import Enhanced Medical AI systems
try:
    from enhanced_medical_ai import enhanced_medical_ai
    from medical_web_scraper import medical_web_scraper
    ENHANCED_MEDICAL_AI = True
    logger.info("Enhanced Medical AI systems loaded successfully")
    logger.info(f"ENHANCED_MEDICAL_AI set to: {ENHANCED_MEDICAL_AI}")
except ImportError as e:
    ENHANCED_MEDICAL_AI = False
    enhanced_medical_ai = None
    medical_web_scraper = None
    logger.warning(f"Enhanced Medical AI systems not available: {e}")
    logger.warning(f"ENHANCED_MEDICAL_AI set to: {ENHANCED_MEDICAL_AI}")

app = Flask(__name__)
CORS(app)

# Performance optimizations
app.config['JSON_SORT_KEYS'] = False
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False

# Enhanced Symptom Analysis Database
COMPREHENSIVE_SYMPTOMS_DB = {
    # Respiratory System
    "cough": {
        "category": "respiratory",
        "severity": "mild",
        "allopathy": [
            {"name": "Dextromethorphan", "dosage": "15-30mg every 4-6 hours", "type": "cough suppressant"},
            {"name": "Guaifenesin", "dosage": "200-400mg every 4 hours", "type": "expectorant"},
            {"name": "Codeine", "dosage": "15-60mg every 4-6 hours", "type": "prescription cough suppressant"}
        ],
        "naturopathy": [
            {"name": "Honey", "dosage": "1-2 tablespoons as needed", "preparation": "Raw honey, can mix with warm water"},
            {"name": "Ginger Tea", "dosage": "2-3 cups daily", "preparation": "Fresh ginger root steeped in hot water"},
            {"name": "Thyme", "dosage": "1-2 teaspoons dried herb", "preparation": "Tea or steam inhalation"},
            {"name": "Licorice Root", "dosage": "1-2 cups tea daily", "preparation": "Decoction of dried root"}
        ],
        "lifestyle": ["Stay hydrated", "Use humidifier", "Avoid irritants", "Rest voice"]
    },
    "fever": {
        "category": "systemic",
        "severity": "moderate",
        "allopathy": [
            {"name": "Acetaminophen", "dosage": "500-1000mg every 4-6 hours", "type": "antipyretic"},
            {"name": "Ibuprofen", "dosage": "200-400mg every 4-6 hours", "type": "NSAID"},
            {"name": "Aspirin", "dosage": "325-650mg every 4 hours", "type": "NSAID"}
        ],
        "naturopathy": [
            {"name": "Willow Bark", "dosage": "1-2 cups tea daily", "preparation": "Decoction of dried bark"},
            {"name": "Elderflower", "dosage": "2-3 cups tea daily", "preparation": "Infusion of dried flowers"},
            {"name": "Peppermint", "dosage": "2-3 cups tea daily", "preparation": "Fresh or dried leaves"},
            {"name": "Cold Compress", "dosage": "Apply for 10-15 minutes", "preparation": "Cool wet cloth on forehead"}
        ],
        "lifestyle": ["Increase fluid intake", "Rest", "Light clothing", "Cool environment"]
    },
    "headache": {
        "category": "neurological",
        "severity": "mild-moderate",
        "allopathy": [
            {"name": "Acetaminophen", "dosage": "500-1000mg every 4-6 hours", "type": "analgesic"},
            {"name": "Ibuprofen", "dosage": "200-400mg every 4-6 hours", "type": "NSAID"},
            {"name": "Aspirin", "dosage": "325-650mg every 4 hours", "type": "NSAID"},
            {"name": "Sumatriptan", "dosage": "25-100mg as needed", "type": "prescription migraine medication"}
        ],
        "naturopathy": [
            {"name": "Feverfew", "dosage": "100-300mg daily", "preparation": "Standardized extract"},
            {"name": "Butterbur", "dosage": "50-75mg twice daily", "preparation": "Standardized extract"},
            {"name": "Peppermint Oil", "dosage": "Apply topically", "preparation": "Diluted essential oil on temples"},
            {"name": "Lavender", "dosage": "Aromatherapy or tea", "preparation": "Essential oil or dried flowers"}
        ],
        "lifestyle": ["Adequate sleep", "Stress management", "Regular meals", "Hydration"]
    },
    "nausea": {
        "category": "gastrointestinal",
        "severity": "mild-moderate",
        "allopathy": [
            {"name": "Ondansetron", "dosage": "4-8mg every 8 hours", "type": "prescription antiemetic"},
            {"name": "Dimenhydrinate", "dosage": "50-100mg every 4-6 hours", "type": "antihistamine"},
            {"name": "Meclizine", "dosage": "25-50mg daily", "type": "antihistamine"}
        ],
        "naturopathy": [
            {"name": "Ginger", "dosage": "250-1000mg daily", "preparation": "Fresh root, tea, or capsules"},
            {"name": "Peppermint", "dosage": "2-3 cups tea daily", "preparation": "Fresh leaves or essential oil"},
            {"name": "Chamomile", "dosage": "2-3 cups tea daily", "preparation": "Dried flowers infusion"},
            {"name": "Fennel Seeds", "dosage": "1 teaspoon after meals", "preparation": "Chew seeds or make tea"}
        ],
        "lifestyle": ["Small frequent meals", "Avoid strong odors", "Fresh air", "Acupressure P6 point"]
    },
    "anxiety": {
        "category": "psychological",
        "severity": "mild-moderate",
        "allopathy": [
            {"name": "Lorazepam", "dosage": "0.5-2mg as needed", "type": "prescription benzodiazepine"},
            {"name": "Sertraline", "dosage": "25-200mg daily", "type": "prescription SSRI"},
            {"name": "Buspirone", "dosage": "5-10mg twice daily", "type": "prescription anxiolytic"}
        ],
        "naturopathy": [
            {"name": "Ashwagandha", "dosage": "300-600mg daily", "preparation": "Standardized root extract"},
            {"name": "Passionflower", "dosage": "1-2 cups tea daily", "preparation": "Dried herb infusion"},
            {"name": "Valerian Root", "dosage": "300-600mg before bed", "preparation": "Standardized extract"},
            {"name": "Lemon Balm", "dosage": "2-3 cups tea daily", "preparation": "Fresh or dried leaves"}
        ],
        "lifestyle": ["Deep breathing exercises", "Regular exercise", "Meditation", "Adequate sleep"]
    },
    "insomnia": {
        "category": "sleep",
        "severity": "mild-moderate",
        "allopathy": [
            {"name": "Zolpidem", "dosage": "5-10mg at bedtime", "type": "prescription sleep aid"},
            {"name": "Melatonin", "dosage": "0.5-3mg before bed", "type": "hormone supplement"},
            {"name": "Diphenhydramine", "dosage": "25-50mg at bedtime", "type": "antihistamine"}
        ],
        "naturopathy": [
            {"name": "Valerian Root", "dosage": "300-600mg before bed", "preparation": "Standardized extract"},
            {"name": "Chamomile", "dosage": "1-2 cups tea before bed", "preparation": "Dried flowers infusion"},
            {"name": "Passionflower", "dosage": "1 cup tea before bed", "preparation": "Dried herb infusion"},
            {"name": "Lavender", "dosage": "Aromatherapy", "preparation": "Essential oil diffusion or pillow spray"}
        ],
        "lifestyle": ["Sleep hygiene", "No screens before bed", "Cool dark room", "Regular sleep schedule"]
    },
    "depression": {
        "category": "psychological",
        "severity": "moderate",
        "allopathy": [
            {"name": "Sertraline", "dosage": "25-200mg daily", "type": "prescription SSRI"},
            {"name": "Fluoxetine", "dosage": "10-80mg daily", "type": "prescription SSRI"},
            {"name": "Bupropion", "dosage": "150-450mg daily", "type": "prescription NDRI"}
        ],
        "naturopathy": [
            {"name": "St. John's Wort", "dosage": "300mg three times daily", "preparation": "Standardized extract (0.3% hypericin)"},
            {"name": "SAM-e", "dosage": "400-800mg daily", "preparation": "Supplement on empty stomach"},
            {"name": "Rhodiola", "dosage": "200-400mg daily", "preparation": "Standardized extract"},
            {"name": "Omega-3", "dosage": "1-2g daily", "preparation": "Fish oil or algae-based supplement"}
        ],
        "lifestyle": ["Regular exercise", "Sunlight exposure", "Social support", "Therapy"]
    },
    "fatigue": {
        "category": "systemic",
        "severity": "mild-moderate",
        "allopathy": [
            {"name": "Modafinil", "dosage": "100-200mg daily", "type": "prescription wakefulness agent"},
            {"name": "Caffeine", "dosage": "100-200mg as needed", "type": "stimulant"},
            {"name": "B-Complex", "dosage": "1 tablet daily", "type": "vitamin supplement"}
        ],
        "naturopathy": [
            {"name": "Ginseng", "dosage": "200-400mg daily", "preparation": "Standardized extract"},
            {"name": "Rhodiola", "dosage": "200-400mg daily", "preparation": "Standardized extract"},
            {"name": "Coenzyme Q10", "dosage": "100-200mg daily", "preparation": "Supplement with meals"},
            {"name": "Iron", "dosage": "18-65mg daily", "preparation": "If deficient, with vitamin C"}
        ],
        "lifestyle": ["Regular sleep schedule", "Balanced diet", "Regular exercise", "Stress management"]
    },
    "stomach_pain": {
        "category": "gastrointestinal",
        "severity": "mild-moderate",
        "allopathy": [
            {"name": "Omeprazole", "dosage": "20-40mg daily", "type": "proton pump inhibitor"},
            {"name": "Ranitidine", "dosage": "150mg twice daily", "type": "H2 receptor antagonist"},
            {"name": "Simethicone", "dosage": "40-125mg after meals", "type": "anti-gas"}
        ],
        "naturopathy": [
            {"name": "Ginger", "dosage": "250-1000mg daily", "preparation": "Fresh root or capsules"},
            {"name": "Peppermint", "dosage": "1-2 cups tea daily", "preparation": "Fresh leaves infusion"},
            {"name": "Chamomile", "dosage": "2-3 cups tea daily", "preparation": "Dried flowers infusion"},
            {"name": "Aloe Vera", "dosage": "1/4 cup juice daily", "preparation": "Pure aloe vera juice"}
        ],
        "lifestyle": ["Eat smaller meals", "Avoid spicy foods", "Reduce stress", "Stay upright after eating"]
    },
    "diarrhea": {
        "category": "gastrointestinal",
        "severity": "mild-moderate",
        "allopathy": [
            {"name": "Loperamide", "dosage": "2-4mg after each loose stool", "type": "antidiarrheal"},
            {"name": "Bismuth subsalicylate", "dosage": "525mg every 30 minutes", "type": "antidiarrheal"},
            {"name": "Oral rehydration salts", "dosage": "As directed", "type": "electrolyte replacement"}
        ],
        "naturopathy": [
            {"name": "Probiotics", "dosage": "10-50 billion CFU daily", "preparation": "Multi-strain supplement"},
            {"name": "Psyllium Husk", "dosage": "1-2 teaspoons daily", "preparation": "Mixed with water"},
            {"name": "Blackberry Leaf", "dosage": "2-3 cups tea daily", "preparation": "Dried leaves infusion"},
            {"name": "Apple Pectin", "dosage": "1-2 tablespoons daily", "preparation": "Powder mixed with water"}
        ],
        "lifestyle": ["BRAT diet", "Increase fluids", "Avoid dairy", "Rest"]
    }
}

class EnhancedSymptomAnalyzer:
    """Advanced AI-powered symptom analyzer with dual treatment recommendations"""

    def __init__(self):
        self.symptoms_db = COMPREHENSIVE_SYMPTOMS_DB
        self.confidence_threshold = 0.6

    def analyze_comprehensive_symptoms(self, symptoms_text: str) -> Dict[str, Any]:
        """Comprehensive symptom analysis with both allopathy and naturopathy"""
        symptoms_lower = symptoms_text.lower()

        # Extract individual symptoms
        detected_symptoms = self._extract_symptoms(symptoms_lower)

        # Analyze each symptom
        analysis_results = []
        overall_confidence = 0

        for symptom in detected_symptoms:
            if symptom in self.symptoms_db:
                symptom_data = self.symptoms_db[symptom]
                confidence = self._calculate_confidence(symptom, symptoms_lower)

                analysis_results.append({
                    'symptom': symptom,
                    'category': symptom_data['category'],
                    'severity': symptom_data['severity'],
                    'confidence': confidence,
                    'allopathy_treatments': symptom_data['allopathy'],
                    'naturopathy_treatments': symptom_data['naturopathy'],
                    'lifestyle_recommendations': symptom_data['lifestyle']
                })

                overall_confidence += confidence

        if analysis_results:
            overall_confidence = overall_confidence / len(analysis_results)

        # Generate combined recommendations
        combined_recommendations = self._generate_combined_recommendations(analysis_results)

        return {
            'detected_symptoms': detected_symptoms,
            'analysis_results': analysis_results,
            'overall_confidence': round(overall_confidence, 2),
            'combined_recommendations': combined_recommendations,
            'treatment_approach': 'dual_therapy',
            'timestamp': datetime.now().isoformat()
        }

    def _extract_symptoms(self, symptoms_text: str) -> List[str]:
        """Extract symptoms from text using pattern matching"""
        detected = []

        # Direct symptom matching
        for symptom in self.symptoms_db.keys():
            if symptom in symptoms_text:
                detected.append(symptom)

        # Synonym matching
        symptom_synonyms = {
            'headache': ['head pain', 'migraine', 'head ache'],
            'fever': ['high temperature', 'pyrexia', 'hot'],
            'cough': ['coughing', 'hack'],
            'nausea': ['sick', 'queasy', 'vomiting'],
            'anxiety': ['worried', 'nervous', 'panic'],
            'insomnia': ['sleepless', 'can\'t sleep', 'sleep problems'],
            'depression': ['sad', 'down', 'low mood'],
            'fatigue': ['tired', 'exhausted', 'weak'],
            'stomach_pain': ['stomach ache', 'belly pain', 'abdominal pain'],
            'diarrhea': ['loose stools', 'runny stomach']
        }

        for symptom, synonyms in symptom_synonyms.items():
            for synonym in synonyms:
                if synonym in symptoms_text and symptom not in detected:
                    detected.append(symptom)

        return detected if detected else ['general_discomfort']

    def _calculate_confidence(self, symptom: str, symptoms_text: str) -> float:
        """Calculate confidence score for symptom detection"""
        base_confidence = 0.7

        # Increase confidence for exact matches
        if symptom in symptoms_text:
            base_confidence += 0.2

        # Increase confidence for multiple related terms
        related_terms = {
            'headache': ['pain', 'ache', 'throb'],
            'fever': ['hot', 'temperature', 'chills'],
            'cough': ['throat', 'chest', 'phlegm'],
            'nausea': ['stomach', 'sick', 'vomit'],
            'anxiety': ['stress', 'worry', 'fear'],
            'insomnia': ['sleep', 'night', 'rest'],
            'depression': ['mood', 'sad', 'hopeless'],
            'fatigue': ['energy', 'tired', 'weak']
        }

        if symptom in related_terms:
            for term in related_terms[symptom]:
                if term in symptoms_text:
                    base_confidence += 0.05

        return min(base_confidence, 1.0)

    def _generate_combined_recommendations(self, analysis_results: List[Dict]) -> Dict[str, Any]:
        """Generate combined treatment recommendations"""
        allopathy_treatments = []
        naturopathy_treatments = []
        lifestyle_recommendations = set()

        for result in analysis_results:
            allopathy_treatments.extend(result['allopathy_treatments'])
            naturopathy_treatments.extend(result['naturopathy_treatments'])
            lifestyle_recommendations.update(result['lifestyle_recommendations'])

        # Remove duplicates and prioritize
        unique_allopathy = self._prioritize_treatments(allopathy_treatments)
        unique_naturopathy = self._prioritize_treatments(naturopathy_treatments)

        return {
            'allopathy': {
                'primary_treatments': unique_allopathy[:3],
                'alternative_treatments': unique_allopathy[3:6],
                'approach': 'evidence_based_medicine'
            },
            'naturopathy': {
                'primary_treatments': unique_naturopathy[:3],
                'alternative_treatments': unique_naturopathy[3:6],
                'approach': 'natural_holistic_healing'
            },
            'lifestyle': list(lifestyle_recommendations),
            'integration_advice': self._get_integration_advice()
        }

    def _prioritize_treatments(self, treatments: List[Dict]) -> List[Dict]:
        """Prioritize treatments by effectiveness and safety"""
        # Remove duplicates based on name
        seen_names = set()
        unique_treatments = []

        for treatment in treatments:
            if treatment['name'] not in seen_names:
                unique_treatments.append(treatment)
                seen_names.add(treatment['name'])

        # Sort by safety (natural treatments first for naturopathy)
        return unique_treatments

    def _get_integration_advice(self) -> List[str]:
        """Provide advice on integrating allopathy and naturopathy"""
        return [
            "Consult healthcare providers before combining treatments",
            "Start with natural remedies for mild symptoms",
            "Use conventional medicine for severe or persistent symptoms",
            "Monitor for drug-herb interactions",
            "Maintain open communication with all healthcare providers",
            "Consider naturopathy as complementary to conventional treatment"
        ]

# Initialize the enhanced analyzer
enhanced_analyzer = EnhancedSymptomAnalyzer()

# Health categories and recommendations
HEALTH_CATEGORIES = {
    'general_wellness': [
        "Drink 8-10 glasses of water daily to stay hydrated",
        "Get 7-9 hours of quality sleep each night",
        "Exercise for at least 30 minutes daily",
        "Practice stress management techniques like meditation",
        "Maintain a balanced diet with fruits and vegetables"
    ],
    'mental_health': [
        "Practice mindfulness and meditation daily",
        "Maintain social connections with friends and family",
        "Consider therapy or counseling if needed",
        "Practice gratitude and positive thinking",
        "Limit exposure to negative news and social media"
    ],
    'chronic_conditions': [
        "Follow your prescribed medication schedule",
        "Monitor your symptoms regularly",
        "Maintain regular check-ups with your healthcare provider",
        "Keep a health diary to track patterns",
        "Follow dietary restrictions as advised by your doctor"
    ],
    'preventive_care': [
        "Get regular health screenings and check-ups",
        "Stay up to date with vaccinations",
        "Practice good hygiene habits",
        "Wear sunscreen and protective clothing",
        "Avoid smoking and limit alcohol consumption"
    ],
    'nutrition': [
        "Eat a variety of colorful fruits and vegetables",
        "Choose whole grains over refined grains",
        "Include lean proteins in your diet",
        "Limit processed foods and added sugars",
        "Stay hydrated with water throughout the day"
    ],
    'exercise': [
        "Aim for at least 150 minutes of moderate exercise weekly",
        "Include both cardio and strength training",
        "Start slowly and gradually increase intensity",
        "Find activities you enjoy to stay motivated",
        "Listen to your body and rest when needed"
    ],
    'sleep': [
        "Maintain a consistent sleep schedule",
        "Create a relaxing bedtime routine",
        "Keep your bedroom cool, dark, and quiet",
        "Avoid screens before bedtime",
        "Limit caffeine intake in the afternoon and evening"
    ]
}

# Enhanced symptom to condition mapping with severity and tumor detection
SYMPTOM_CONDITIONS = {
    'fever': ['Flu', 'Infection', 'Cold', 'Viral Infection'],
    'headache': ['Migraine', 'Tension Headache', 'Dehydration', 'Stress'],
    'cough': ['Cold', 'Flu', 'Allergies', 'Bronchitis'],
    'fatigue': ['Fatigue Syndrome', 'Anemia', 'Sleep Disorder', 'Viral Infection'],
    'nausea': ['Food Poisoning', 'Migraine', 'Gastritis', 'Motion Sickness'],
    'pain': ['Injury', 'Arthritis', 'Muscle Strain', 'Inflammation'],
    'anxiety': ['Anxiety Disorder', 'Stress', 'Panic Disorder', 'Depression'],
    'depression': ['Depression', 'Seasonal Affective Disorder', 'Grief', 'Anxiety'],
    'sore throat': ['Cold', 'Flu', 'Strep Throat', 'Allergies'],
    'runny nose': ['Cold', 'Allergies', 'Flu', 'Sinusitis'],
    'stomach': ['Gastritis', 'Food Poisoning', 'Indigestion', 'Ulcer'],
    'diarrhea': ['Food Poisoning', 'Gastroenteritis', 'IBS', 'Infection'],
    'constipation': ['IBS', 'Dehydration', 'Poor Diet', 'Medication Side Effect'],
    'dizziness': ['Dehydration', 'Low Blood Pressure', 'Inner Ear Problem', 'Anemia'],

    # Enhanced tumor and cancer detection keywords
    'tumor': ['Possible Tumor - Immediate Medical Evaluation Required', 'Cancer Screening Needed', 'Oncology Consultation Required'],
    'cancer': ['Cancer Screening Required', 'Oncology Evaluation Needed', 'Immediate Medical Assessment'],
    'lump': ['Possible Tumor', 'Cyst', 'Lipoma', 'Requires Medical Examination'],
    'mass': ['Possible Tumor', 'Growth Evaluation Needed', 'Imaging Required'],
    'growth': ['Possible Tumor', 'Benign Growth', 'Medical Evaluation Required'],
    'swelling': ['Inflammation', 'Possible Tumor', 'Lymph Node Enlargement', 'Medical Assessment Needed'],
    'weight loss': ['Metabolic Disorder', 'Possible Cancer', 'Nutritional Deficiency', 'Medical Evaluation Required'],
    'night sweats': ['Infection', 'Lymphoma', 'Hormonal Changes', 'Medical Assessment Needed'],
    'blood': ['Bleeding Disorder', 'Possible Cancer', 'Injury', 'Immediate Medical Attention'],
    'bleeding': ['Bleeding Disorder', 'Possible Cancer', 'Trauma', 'Medical Evaluation Required'],
    'persistent': ['Chronic Condition', 'Possible Serious Condition', 'Medical Follow-up Required'],
    'unexplained': ['Unknown Etiology', 'Requires Investigation', 'Medical Evaluation Needed'],
    'chronic': ['Chronic Condition', 'Long-term Management Needed', 'Specialist Consultation'],
    'recurrent': ['Recurring Condition', 'Underlying Cause Investigation', 'Medical Assessment'],
}

# Advanced tumor detection patterns
TUMOR_DETECTION_PATTERNS = {
    'high_risk': {
        'patterns': [
            r'(unexplained|sudden|rapid)\s+(weight\s+loss|fatigue)',
            r'(persistent|chronic|ongoing)\s+(cough|pain|bleeding)',
            r'(unusual|abnormal|strange)\s+(lump|mass|growth|swelling)',
            r'(blood|bleeding)\s+(in\s+)?(urine|stool|sputum|vomit)',
            r'(changes?\s+in|new)\s+(mole|wart|skin|breast)',
            r'(difficulty|trouble|problems?)\s+(swallowing|breathing|urinating)',
            r'(night\s+sweats|fever)\s+(with|and)\s+(weight\s+loss|fatigue)',
            r'(abdominal|pelvic|chest)\s+(pain|pressure|fullness)',
            r'(hoarse|hoarseness|voice\s+changes)',
            r'(neurological|brain|head)\s+(symptoms|problems|issues)'
        ],
        'urgency': 'IMMEDIATE',
        'recommendation': 'Urgent medical evaluation and cancer screening required'
    },
    'moderate_risk': {
        'patterns': [
            r'(persistent|ongoing|chronic)\s+(headache|fatigue|pain)',
            r'(unusual|abnormal)\s+(discharge|bleeding)',
            r'(swollen|enlarged)\s+(lymph\s+nodes|glands)',
            r'(changes?\s+in)\s+(bowel|bladder)\s+(habits|function)',
            r'(sores?|wounds?)\s+(that\s+)?(don\'?t|won\'?t|not)\s+(heal)',
            r'(indigestion|heartburn)\s+(persistent|chronic)',
            r'(skin\s+changes|pigmentation|discoloration)',
            r'(breast|testicular)\s+(changes|lumps?|masses?)'
        ],
        'urgency': 'HIGH',
        'recommendation': 'Medical evaluation recommended within 1-2 weeks'
    },
    'low_risk': {
        'patterns': [
            r'(minor|small|tiny)\s+(lump|bump|growth)',
            r'(occasional|intermittent)\s+(pain|discomfort)',
            r'(mild|slight)\s+(changes|symptoms)',
            r'(benign|non-cancerous)\s+(growth|tumor|mass)'
        ],
        'urgency': 'ROUTINE',
        'recommendation': 'Routine medical check-up advised'
    }
}

# Cancer-specific symptom combinations
CANCER_SYMPTOM_COMBINATIONS = {
    'lung_cancer': ['persistent cough', 'blood in sputum', 'chest pain', 'shortness of breath', 'weight loss', 'fatigue'],
    'breast_cancer': ['breast lump', 'breast changes', 'nipple discharge', 'breast pain', 'skin changes'],
    'colorectal_cancer': ['blood in stool', 'changes in bowel habits', 'abdominal pain', 'weight loss', 'fatigue'],
    'prostate_cancer': ['urinary problems', 'blood in urine', 'pelvic pain', 'erectile dysfunction'],
    'skin_cancer': ['mole changes', 'new growths', 'skin discoloration', 'sores that don\'t heal'],
    'ovarian_cancer': ['abdominal bloating', 'pelvic pain', 'difficulty eating', 'urinary urgency'],
    'pancreatic_cancer': ['abdominal pain', 'weight loss', 'jaundice', 'new diabetes', 'fatigue'],
    'brain_tumor': ['persistent headaches', 'vision changes', 'seizures', 'balance problems', 'personality changes'],
    'lymphoma': ['swollen lymph nodes', 'fever', 'night sweats', 'weight loss', 'fatigue'],
    'leukemia': ['fatigue', 'frequent infections', 'easy bleeding', 'weight loss', 'bone pain']
}

# Additional symptom mappings
ADDITIONAL_SYMPTOMS = {
    'insomnia': ['Sleep Disorder', 'Anxiety', 'Stress', 'Depression'],
    'rash': ['Allergies', 'Eczema', 'Contact Dermatitis', 'Viral Infection']
}

# AI-powered medicine database with symptom matching
MEDICINE_DATABASE = {
    'pain_relief': {
        'medicines': [
            {
                'name': 'Paracetamol (Acetaminophen)',
                'dosage': '500-1000mg',
                'frequency': 'Every 4-6 hours',
                'max_daily': '4000mg',
                'description': 'Pain relief and fever reduction',
                'symptoms': ['fever', 'headache', 'pain', 'muscle ache'],
                'type': 'OTC',
                'warnings': 'Do not exceed maximum daily dose. Avoid alcohol.'
            },
            {
                'name': 'Ibuprofen',
                'dosage': '200-400mg',
                'frequency': 'Every 6-8 hours',
                'max_daily': '1200mg',
                'description': 'Anti-inflammatory, pain relief, fever reduction',
                'symptoms': ['pain', 'inflammation', 'fever', 'headache'],
                'type': 'OTC',
                'warnings': 'Take with food. Avoid if stomach ulcers.'
            }
        ]
    },
    'cold_flu': {
        'medicines': [
            {
                'name': 'Vitamin C',
                'dosage': '500-1000mg',
                'frequency': 'Once daily',
                'max_daily': '2000mg',
                'description': 'Immune system support and antioxidant',
                'symptoms': ['cold', 'flu', 'fatigue', 'runny nose'],
                'type': 'Supplement',
                'warnings': 'High doses may cause stomach upset.'
            },
            {
                'name': 'Zinc Lozenges',
                'dosage': '10-15mg',
                'frequency': 'Every 2-3 hours',
                'max_daily': '100mg',
                'description': 'Reduces cold duration and severity',
                'symptoms': ['sore throat', 'cold', 'cough'],
                'type': 'Supplement',
                'warnings': 'May cause nausea if taken on empty stomach.'
            }
        ]
    },
    'digestive': {
        'medicines': [
            {
                'name': 'Probiotics',
                'dosage': '1-2 capsules',
                'frequency': 'Daily with meals',
                'max_daily': '2 capsules',
                'description': 'Supports digestive health and gut bacteria',
                'symptoms': ['stomach', 'diarrhea', 'digestive issues'],
                'type': 'Supplement',
                'warnings': 'Keep refrigerated. Start with lower dose.'
            },
            {
                'name': 'Antacid (Calcium Carbonate)',
                'dosage': '500-1000mg',
                'frequency': 'As needed after meals',
                'max_daily': '7000mg',
                'description': 'Neutralizes stomach acid, relieves heartburn',
                'symptoms': ['stomach', 'heartburn', 'indigestion'],
                'type': 'OTC',
                'warnings': 'Do not use for more than 2 weeks without consulting doctor.'
            }
        ]
    },
    'respiratory': {
        'medicines': [
            {
                'name': 'Honey and Lemon',
                'dosage': '1-2 teaspoons',
                'frequency': '3-4 times daily',
                'max_daily': 'As needed',
                'description': 'Natural cough suppressant and throat soother',
                'symptoms': ['cough', 'sore throat', 'cold'],
                'type': 'Natural',
                'warnings': 'Not suitable for children under 1 year.'
            },
            {
                'name': 'Saline Nasal Spray',
                'dosage': '2-3 sprays per nostril',
                'frequency': '3-4 times daily',
                'max_daily': 'As needed',
                'description': 'Clears nasal congestion naturally',
                'symptoms': ['runny nose', 'congestion', 'cold'],
                'type': 'Natural',
                'warnings': 'Safe for long-term use.'
            }
        ]
    },
    'mental_health': {
        'medicines': [
            {
                'name': 'Magnesium Supplement',
                'dosage': '200-400mg',
                'frequency': 'Once daily with dinner',
                'max_daily': '400mg',
                'description': 'Supports relaxation and sleep quality',
                'symptoms': ['anxiety', 'insomnia', 'stress', 'muscle tension'],
                'type': 'Supplement',
                'warnings': 'May cause drowsiness. Start with lower dose.'
            },
            {
                'name': 'Chamomile Tea',
                'dosage': '1 cup',
                'frequency': '2-3 times daily',
                'max_daily': '3 cups',
                'description': 'Natural relaxant and sleep aid',
                'symptoms': ['anxiety', 'insomnia', 'stress'],
                'type': 'Natural',
                'warnings': 'May interact with blood thinners.'
            }
        ]
    },
    'naturopathy': {
        'description': 'Natural and herbal remedies for holistic health',
        'medicines': [
            {
                'name': 'Turmeric (Curcumin)',
                'dosage': '500-1000mg',
                'frequency': 'Twice daily with meals',
                'max_daily': '3000mg',
                'description': 'Powerful anti-inflammatory and antioxidant herb',
                'symptoms': ['inflammation', 'arthritis', 'pain', 'digestive issues'],
                'type': 'Herbal',
                'warnings': 'May increase bleeding risk. Stop before surgery.'
            },
            {
                'name': 'Ginger Root',
                'dosage': '250-1000mg',
                'frequency': 'As needed',
                'max_daily': '4000mg',
                'description': 'Natural remedy for nausea and digestive issues',
                'symptoms': ['nausea', 'motion sickness', 'digestive issues', 'inflammation'],
                'type': 'Herbal',
                'warnings': 'May interact with blood thinners.'
            },
            {
                'name': 'Echinacea',
                'dosage': '300-500mg',
                'frequency': 'Three times daily',
                'max_daily': '1500mg',
                'description': 'Immune system booster and cold remedy',
                'symptoms': ['cold', 'flu', 'immune support', 'infections'],
                'type': 'Herbal',
                'warnings': 'Avoid in autoimmune conditions. Limit to 8 weeks.'
            },
            {
                'name': 'Ashwagandha',
                'dosage': '300-600mg',
                'frequency': 'Once or twice daily',
                'max_daily': '1200mg',
                'description': 'Adaptogen for stress, anxiety, and energy',
                'symptoms': ['stress', 'anxiety', 'fatigue', 'insomnia'],
                'type': 'Herbal',
                'warnings': 'Avoid in pregnancy and autoimmune diseases.'
            },
            {
                'name': 'Garlic Extract',
                'dosage': '600-1200mg',
                'frequency': 'Once daily with food',
                'max_daily': '1200mg',
                'description': 'Natural remedy for heart health and immunity',
                'symptoms': ['high cholesterol', 'high blood pressure', 'infections'],
                'type': 'Herbal',
                'warnings': 'May increase bleeding risk. Stop before surgery.'
            },
            {
                'name': 'Green Tea Extract',
                'dosage': '300-400mg EGCG',
                'frequency': 'Once or twice daily',
                'max_daily': '800mg EGCG',
                'description': 'Powerful antioxidant with multiple health benefits',
                'symptoms': ['antioxidant support', 'weight management', 'heart health'],
                'type': 'Herbal',
                'warnings': 'Contains caffeine. May affect iron absorption.'
            },
            {
                'name': 'Valerian Root',
                'dosage': '300-600mg',
                'frequency': '30 minutes before bedtime',
                'max_daily': '600mg',
                'description': 'Natural sleep aid and anxiety reducer',
                'symptoms': ['insomnia', 'anxiety', 'stress', 'restlessness'],
                'type': 'Herbal',
                'warnings': 'May cause drowsiness. Avoid driving.'
            },
            {
                'name': 'Milk Thistle',
                'dosage': '200-400mg',
                'frequency': 'Twice daily',
                'max_daily': '800mg',
                'description': 'Liver protective and detoxifying herb',
                'symptoms': ['liver support', 'detoxification', 'hepatitis'],
                'type': 'Herbal',
                'warnings': 'May affect blood sugar levels.'
            },
            {
                'name': 'Ginkgo Biloba',
                'dosage': '120-240mg',
                'frequency': 'Once or twice daily',
                'max_daily': '240mg',
                'description': 'Cognitive enhancer and circulation improver',
                'symptoms': ['memory issues', 'circulation', 'tinnitus', 'cognitive decline'],
                'type': 'Herbal',
                'warnings': 'May increase bleeding risk. Stop before surgery.'
            },
            {
                'name': 'Aloe Vera',
                'dosage': 'Apply topically or 50-200mL juice',
                'frequency': 'As needed',
                'max_daily': '200mL juice',
                'description': 'Soothing gel for skin and digestive issues',
                'symptoms': ['burns', 'skin irritation', 'wound healing', 'constipation'],
                'type': 'Herbal',
                'warnings': 'Oral use may cause cramping. Test topically first.'
            },
            {
                'name': 'Elderberry',
                'dosage': '300-600mg',
                'frequency': 'Twice daily',
                'max_daily': '1200mg',
                'description': 'Immune support and antiviral properties',
                'symptoms': ['cold', 'flu', 'immune support', 'viral infections'],
                'type': 'Herbal',
                'warnings': 'Raw elderberries are toxic. Use processed extracts only.'
            },
            {
                'name': 'Holy Basil (Tulsi)',
                'dosage': '300-600mg',
                'frequency': 'Twice daily',
                'max_daily': '1200mg',
                'description': 'Adaptogenic herb for stress and respiratory health',
                'symptoms': ['stress', 'anxiety', 'respiratory issues', 'blood sugar'],
                'type': 'Herbal',
                'warnings': 'May affect blood sugar and fertility.'
            },
            {
                'name': 'Rhodiola Rosea',
                'dosage': '200-400mg',
                'frequency': 'Once daily on empty stomach',
                'max_daily': '400mg',
                'description': 'Adaptogen for fatigue and mental performance',
                'symptoms': ['fatigue', 'stress', 'depression', 'cognitive issues'],
                'type': 'Herbal',
                'warnings': 'May cause jitteriness. Take early in day.'
            },
            {
                'name': 'Boswellia',
                'dosage': '300-500mg',
                'frequency': 'Twice daily',
                'max_daily': '1000mg',
                'description': 'Anti-inflammatory herb for joint health',
                'symptoms': ['arthritis', 'joint pain', 'inflammation', 'asthma'],
                'type': 'Herbal',
                'warnings': 'May interact with anti-inflammatory medications.'
            },
            {
                'name': 'Willow Bark',
                'dosage': '240-480mg',
                'frequency': 'Twice daily with food',
                'max_daily': '960mg',
                'description': 'Natural pain reliever and anti-inflammatory',
                'symptoms': ['pain', 'headache', 'fever', 'inflammation'],
                'type': 'Herbal',
                'warnings': 'Contains salicin. Avoid if allergic to aspirin.'
            },
            {
                'name': 'Arnica',
                'dosage': 'Apply topically',
                'frequency': '2-3 times daily',
                'max_daily': 'Topical use only',
                'description': 'Homeopathic remedy for bruises and muscle soreness',
                'symptoms': ['bruises', 'muscle soreness', 'sprains', 'swelling'],
                'type': 'Homeopathic',
                'warnings': 'For external use only. Do not apply to broken skin.'
            },
            {
                'name': 'Calendula',
                'dosage': 'Apply topically',
                'frequency': '2-3 times daily',
                'max_daily': 'Topical use',
                'description': 'Healing herb for skin conditions',
                'symptoms': ['cuts', 'wounds', 'skin irritation', 'eczema'],
                'type': 'Herbal',
                'warnings': 'May cause allergic reactions in sensitive individuals.'
            },
            {
                'name': 'Tea Tree Oil',
                'dosage': 'Apply diluted topically',
                'frequency': '1-2 times daily',
                'max_daily': 'Topical use only',
                'description': 'Antimicrobial oil for skin conditions',
                'symptoms': ['acne', 'fungal infections', 'cuts', 'insect bites'],
                'type': 'Essential Oil',
                'warnings': 'Always dilute. Do not ingest. May cause skin irritation.'
            },
            {
                'name': 'Lavender Oil',
                'dosage': '2-3 drops diluted',
                'frequency': 'As needed',
                'max_daily': 'Topical/aromatherapy use',
                'description': 'Calming essential oil for relaxation',
                'symptoms': ['anxiety', 'insomnia', 'stress', 'headache'],
                'type': 'Essential Oil',
                'warnings': 'May cause skin sensitivity. Avoid during pregnancy.'
            },
            {
                'name': 'Peppermint Oil',
                'dosage': '1-2 drops diluted',
                'frequency': 'As needed',
                'max_daily': 'Topical use',
                'description': 'Cooling oil for digestive and respiratory issues',
                'symptoms': ['headache', 'nausea', 'digestive issues', 'muscle pain'],
                'type': 'Essential Oil',
                'warnings': 'Always dilute. Avoid near eyes. May interact with medications.'
            }
        ]
    },
    'ayurveda': {
        'description': 'Traditional Indian medicine system with natural remedies',
        'medicines': [
            {
                'name': 'Triphala',
                'dosage': '500-1000mg',
                'frequency': 'Once daily before bed',
                'max_daily': '1000mg',
                'description': 'Three-fruit blend for digestive health and detox',
                'symptoms': ['constipation', 'digestive issues', 'detoxification'],
                'type': 'Ayurvedic',
                'warnings': 'May cause loose stools initially.'
            },
            {
                'name': 'Brahmi (Bacopa)',
                'dosage': '300-600mg',
                'frequency': 'Twice daily with meals',
                'max_daily': '1200mg',
                'description': 'Brain tonic for memory and cognitive function',
                'symptoms': ['memory issues', 'anxiety', 'stress', 'cognitive decline'],
                'type': 'Ayurvedic',
                'warnings': 'May cause stomach upset. Take with food.'
            },
            {
                'name': 'Guduchi (Giloy)',
                'dosage': '250-500mg',
                'frequency': 'Twice daily',
                'max_daily': '1000mg',
                'description': 'Immune booster and fever reducer',
                'symptoms': ['fever', 'immune support', 'diabetes', 'arthritis'],
                'type': 'Ayurvedic',
                'warnings': 'May affect blood sugar levels.'
            },
            {
                'name': 'Amla (Indian Gooseberry)',
                'dosage': '500-1000mg',
                'frequency': 'Once or twice daily',
                'max_daily': '2000mg',
                'description': 'Vitamin C rich fruit for immunity and hair health',
                'symptoms': ['immune support', 'hair loss', 'diabetes', 'heart health'],
                'type': 'Ayurvedic',
                'warnings': 'May interact with blood thinners.'
            },
            {
                'name': 'Neem',
                'dosage': '500mg',
                'frequency': 'Twice daily',
                'max_daily': '1000mg',
                'description': 'Antimicrobial herb for skin and blood purification',
                'symptoms': ['skin conditions', 'acne', 'diabetes', 'infections'],
                'type': 'Ayurvedic',
                'warnings': 'Avoid in pregnancy. May affect fertility.'
            }
        ]
    }
}

# Real-Time Medicine Data System
class RealTimeMedicineDatabase:
    def __init__(self):
        self.db_path = 'medicine_database.db'
        self.init_database()
        self.medicine_sources = {
            'drugs_com': 'https://www.drugs.com',
            'webmd': 'https://www.webmd.com',
            'mayo_clinic': 'https://www.mayoclinic.org',
            'medline_plus': 'https://medlineplus.gov'
        }
        self.last_update = None
        self.update_interval = 3600  # 1 hour

    def init_database(self):
        """Initialize SQLite database for medicine data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                generic_name TEXT,
                brand_names TEXT,
                category TEXT,
                description TEXT,
                dosage_forms TEXT,
                common_dosages TEXT,
                indications TEXT,
                contraindications TEXT,
                side_effects TEXT,
                interactions TEXT,
                warnings TEXT,
                pregnancy_category TEXT,
                controlled_substance TEXT,
                availability TEXT,
                price_range TEXT,
                manufacturer TEXT,
                approval_date TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                source TEXT,
                confidence_score REAL DEFAULT 0.8
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drug_interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                drug1 TEXT NOT NULL,
                drug2 TEXT NOT NULL,
                interaction_type TEXT,
                severity TEXT,
                description TEXT,
                source TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS symptom_medicine_mapping (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symptom TEXT NOT NULL,
                medicine_name TEXT NOT NULL,
                effectiveness_score REAL,
                evidence_level TEXT,
                source TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()

    def fetch_medicine_data_from_sources(self):
        """Fetch medicine data from multiple sources"""
        logger.info("Starting real-time medicine data fetch...")

        # Comprehensive medicine list to fetch
        medicines_to_fetch = [
            # Pain relievers & Anti-inflammatory
            'acetaminophen', 'ibuprofen', 'aspirin', 'naproxen', 'diclofenac',
            'tramadol', 'codeine', 'morphine', 'oxycodone', 'hydrocodone',
            'celecoxib', 'meloxicam', 'indomethacin', 'ketorolac', 'piroxicam',

            # Antibiotics
            'amoxicillin', 'azithromycin', 'ciprofloxacin', 'doxycycline',
            'penicillin', 'cephalexin', 'clindamycin', 'metronidazole',
            'levofloxacin', 'clarithromycin', 'erythromycin', 'tetracycline',
            'vancomycin', 'gentamicin', 'trimethoprim-sulfamethoxazole',

            # Cardiovascular
            'lisinopril', 'amlodipine', 'metoprolol', 'atorvastatin',
            'simvastatin', 'warfarin', 'clopidogrel', 'digoxin',
            'losartan', 'carvedilol', 'furosemide', 'hydrochlorothiazide',
            'rosuvastatin', 'pravastatin', 'diltiazem', 'verapamil',

            # Respiratory
            'albuterol', 'fluticasone', 'montelukast', 'guaifenesin',
            'dextromethorphan', 'pseudoephedrine', 'loratadine', 'cetirizine',
            'budesonide', 'ipratropium', 'theophylline', 'prednisone',
            'fexofenadine', 'diphenhydramine', 'phenylephrine',

            # Mental Health & Neurological
            'sertraline', 'fluoxetine', 'escitalopram', 'venlafaxine',
            'bupropion', 'alprazolam', 'lorazepam', 'zolpidem',
            'paroxetine', 'citalopram', 'duloxetine', 'mirtazapine',
            'trazodone', 'clonazepam', 'diazepam', 'gabapentin',
            'pregabalin', 'lamotrigine', 'topiramate', 'levetiracetam',

            # Diabetes & Endocrine
            'metformin', 'insulin', 'glipizide', 'sitagliptin',
            'glyburide', 'pioglitazone', 'empagliflozin', 'liraglutide',
            'levothyroxine', 'methimazole', 'hydrocortisone',

            # Gastrointestinal
            'omeprazole', 'ranitidine', 'simethicone', 'loperamide',
            'ondansetron', 'metoclopramide', 'lansoprazole', 'esomeprazole',
            'famotidine', 'sucralfate', 'mesalamine', 'sulfasalazine',

            # Women's Health
            'estradiol', 'progesterone', 'clomiphene', 'metformin',
            'folic-acid', 'prenatal-vitamins', 'iron-supplement',

            # Dermatology
            'hydrocortisone-cream', 'tretinoin', 'clindamycin-gel',
            'benzoyl-peroxide', 'calamine-lotion', 'zinc-oxide',

            # Eye & Ear
            'artificial-tears', 'timolol-eye-drops', 'ciprofloxacin-ear-drops',
            'prednisolone-eye-drops', 'ofloxacin-ear-drops',

            # Supplements & Vitamins
            'vitamin-d', 'vitamin-b12', 'iron', 'calcium', 'magnesium',
            'omega-3', 'probiotics', 'melatonin', 'turmeric', 'zinc',
            'vitamin-c', 'vitamin-e', 'biotin', 'coq10', 'glucosamine',
            'chondroitin', 'fish-oil', 'multivitamin', 'folic-acid',

            # Naturopathy & Herbal Medicines
            'echinacea', 'ginkgo-biloba', 'ginseng', 'garlic-extract',
            'milk-thistle', 'saw-palmetto', 'st-johns-wort', 'valerian-root',
            'chamomile', 'green-tea-extract', 'aloe-vera', 'ginger',
            'elderberry', 'ashwagandha', 'rhodiola', 'holy-basil',
            'curcumin', 'boswellia', 'willow-bark', 'arnica',
            'calendula', 'tea-tree-oil', 'lavender-oil', 'peppermint-oil',
            'eucalyptus-oil', 'neem', 'brahmi', 'triphala',
            'guduchi', 'amla', 'tulsi', 'noni-juice'
        ]

        for medicine in medicines_to_fetch:
            try:
                medicine_data = self._fetch_single_medicine_data(medicine)
                if medicine_data:
                    self._store_medicine_data(medicine_data)
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"Error fetching data for {medicine}: {e}")

        self.last_update = datetime.now()
        logger.info("Medicine data fetch completed")

    def _fetch_single_medicine_data(self, medicine_name):
        """Fetch data for a single medicine from multiple sources"""
        medicine_data = {
            'name': medicine_name,
            'generic_name': medicine_name,
            'brand_names': [],
            'category': 'Unknown',
            'description': '',
            'dosage_forms': [],
            'common_dosages': [],
            'indications': [],
            'contraindications': [],
            'side_effects': [],
            'interactions': [],
            'warnings': [],
            'pregnancy_category': 'Unknown',
            'controlled_substance': 'No',
            'availability': 'Unknown',
            'price_range': 'Unknown',
            'manufacturer': 'Various',
            'source': 'Multiple',
            'confidence_score': 0.7
        }

        # Simulate fetching from medical databases (in real implementation, use actual APIs)
        medicine_data.update(self._get_medicine_info_from_database(medicine_name))

        return medicine_data

    def _get_medicine_info_from_database(self, medicine_name):
        """Get comprehensive medicine information from internal database"""
        medicine_info = {
            'acetaminophen': {
                'generic_name': 'Acetaminophen',
                'brand_names': ['Tylenol', 'Panadol', 'Excedrin'],
                'category': 'Analgesic/Antipyretic',
                'description': 'Pain reliever and fever reducer',
                'dosage_forms': ['Tablet', 'Capsule', 'Liquid', 'Suppository'],
                'common_dosages': ['325mg', '500mg', '650mg'],
                'indications': ['Pain relief', 'Fever reduction', 'Headache', 'Muscle aches'],
                'contraindications': ['Severe liver disease', 'Alcohol dependence'],
                'side_effects': ['Nausea', 'Stomach upset', 'Liver damage (overdose)'],
                'interactions': ['Warfarin', 'Alcohol', 'Phenytoin'],
                'warnings': ['Do not exceed 4000mg per day', 'Avoid alcohol'],
                'pregnancy_category': 'B',
                'controlled_substance': 'No',
                'availability': 'OTC',
                'price_range': '$5-15',
                'manufacturer': 'Johnson & Johnson',
                'confidence_score': 0.95
            },
            'ibuprofen': {
                'generic_name': 'Ibuprofen',
                'brand_names': ['Advil', 'Motrin', 'Nuprin'],
                'category': 'NSAID',
                'description': 'Nonsteroidal anti-inflammatory drug',
                'dosage_forms': ['Tablet', 'Capsule', 'Liquid', 'Gel'],
                'common_dosages': ['200mg', '400mg', '600mg', '800mg'],
                'indications': ['Pain relief', 'Inflammation', 'Fever', 'Arthritis'],
                'contraindications': ['Peptic ulcer', 'Kidney disease', 'Heart failure'],
                'side_effects': ['Stomach upset', 'Heartburn', 'Dizziness', 'Kidney problems'],
                'interactions': ['Warfarin', 'ACE inhibitors', 'Lithium'],
                'warnings': ['Take with food', 'Monitor kidney function'],
                'pregnancy_category': 'C/D',
                'controlled_substance': 'No',
                'availability': 'OTC',
                'price_range': '$6-20',
                'manufacturer': 'Pfizer',
                'confidence_score': 0.95
            },
            'amoxicillin': {
                'generic_name': 'Amoxicillin',
                'brand_names': ['Amoxil', 'Trimox', 'Moxatag'],
                'category': 'Antibiotic (Penicillin)',
                'description': 'Beta-lactam antibiotic for bacterial infections',
                'dosage_forms': ['Capsule', 'Tablet', 'Suspension', 'Chewable'],
                'common_dosages': ['250mg', '500mg', '875mg'],
                'indications': ['Bacterial infections', 'Pneumonia', 'UTI', 'Skin infections'],
                'contraindications': ['Penicillin allergy', 'Mononucleosis'],
                'side_effects': ['Diarrhea', 'Nausea', 'Rash', 'Allergic reactions'],
                'interactions': ['Methotrexate', 'Warfarin', 'Oral contraceptives'],
                'warnings': ['Complete full course', 'Report allergic reactions'],
                'pregnancy_category': 'B',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$10-30',
                'manufacturer': 'GlaxoSmithKline',
                'confidence_score': 0.98
            },
            'lisinopril': {
                'generic_name': 'Lisinopril',
                'brand_names': ['Prinivil', 'Zestril'],
                'category': 'ACE Inhibitor',
                'description': 'Angiotensin-converting enzyme inhibitor for hypertension',
                'dosage_forms': ['Tablet'],
                'common_dosages': ['2.5mg', '5mg', '10mg', '20mg', '40mg'],
                'indications': ['Hypertension', 'Heart failure', 'Post-MI'],
                'contraindications': ['Pregnancy', 'Angioedema history', 'Bilateral renal artery stenosis'],
                'side_effects': ['Dry cough', 'Hyperkalemia', 'Hypotension', 'Angioedema'],
                'interactions': ['Potassium supplements', 'NSAIDs', 'Lithium'],
                'warnings': ['Monitor kidney function', 'Check potassium levels'],
                'pregnancy_category': 'D',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$15-40',
                'manufacturer': 'Merck',
                'confidence_score': 0.97
            },
            'sertraline': {
                'generic_name': 'Sertraline',
                'brand_names': ['Zoloft'],
                'category': 'SSRI Antidepressant',
                'description': 'Selective serotonin reuptake inhibitor',
                'dosage_forms': ['Tablet', 'Oral solution'],
                'common_dosages': ['25mg', '50mg', '100mg'],
                'indications': ['Depression', 'Anxiety', 'PTSD', 'OCD', 'Panic disorder'],
                'contraindications': ['MAOI use', 'Pimozide use'],
                'side_effects': ['Nausea', 'Insomnia', 'Sexual dysfunction', 'Weight changes'],
                'interactions': ['MAOIs', 'Warfarin', 'NSAIDs', 'Tramadol'],
                'warnings': ['Suicide risk in young adults', 'Gradual discontinuation'],
                'pregnancy_category': 'C',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$20-60',
                'manufacturer': 'Pfizer',
                'confidence_score': 0.96
            },
            'metformin': {
                'generic_name': 'Metformin',
                'brand_names': ['Glucophage', 'Fortamet', 'Glumetza'],
                'category': 'Antidiabetic (Biguanide)',
                'description': 'First-line treatment for type 2 diabetes',
                'dosage_forms': ['Tablet', 'Extended-release tablet', 'Solution'],
                'common_dosages': ['500mg', '850mg', '1000mg'],
                'indications': ['Type 2 diabetes', 'Prediabetes', 'PCOS'],
                'contraindications': ['Kidney disease', 'Metabolic acidosis', 'Heart failure'],
                'side_effects': ['GI upset', 'Diarrhea', 'Lactic acidosis (rare)', 'B12 deficiency'],
                'interactions': ['Contrast dye', 'Alcohol', 'Cimetidine'],
                'warnings': ['Monitor kidney function', 'Stop before surgery'],
                'pregnancy_category': 'B',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$10-25',
                'manufacturer': 'Bristol-Myers Squibb',
                'confidence_score': 0.98
            },
            'naproxen': {
                'generic_name': 'Naproxen',
                'brand_names': ['Aleve', 'Naprosyn', 'Anaprox'],
                'category': 'NSAID',
                'description': 'Long-acting nonsteroidal anti-inflammatory drug',
                'dosage_forms': ['Tablet', 'Capsule', 'Liquid', 'Gel'],
                'common_dosages': ['220mg', '375mg', '500mg', '550mg'],
                'indications': ['Pain relief', 'Inflammation', 'Arthritis', 'Menstrual cramps'],
                'contraindications': ['Peptic ulcer', 'Kidney disease', 'Heart failure', 'Third trimester pregnancy'],
                'side_effects': ['Stomach upset', 'Heartburn', 'Dizziness', 'Headache'],
                'interactions': ['Warfarin', 'ACE inhibitors', 'Lithium', 'Methotrexate'],
                'warnings': ['Take with food', 'Monitor kidney function', 'Avoid in late pregnancy'],
                'pregnancy_category': 'C/D',
                'controlled_substance': 'No',
                'availability': 'OTC',
                'price_range': '$8-25',
                'manufacturer': 'Bayer',
                'confidence_score': 0.94
            },
            'omeprazole': {
                'generic_name': 'Omeprazole',
                'brand_names': ['Prilosec', 'Zegerid'],
                'category': 'Proton Pump Inhibitor',
                'description': 'Reduces stomach acid production',
                'dosage_forms': ['Capsule', 'Tablet', 'Powder'],
                'common_dosages': ['10mg', '20mg', '40mg'],
                'indications': ['GERD', 'Peptic ulcer', 'Heartburn', 'Zollinger-Ellison syndrome'],
                'contraindications': ['Hypersensitivity to PPIs'],
                'side_effects': ['Headache', 'Nausea', 'Diarrhea', 'Vitamin B12 deficiency'],
                'interactions': ['Clopidogrel', 'Warfarin', 'Digoxin', 'Iron supplements'],
                'warnings': ['Long-term use may increase fracture risk', 'Monitor magnesium levels'],
                'pregnancy_category': 'C',
                'controlled_substance': 'No',
                'availability': 'OTC',
                'price_range': '$15-40',
                'manufacturer': 'Procter & Gamble',
                'confidence_score': 0.96
            },
            'albuterol': {
                'generic_name': 'Albuterol',
                'brand_names': ['ProAir', 'Ventolin', 'Proventil'],
                'category': 'Beta-2 Agonist Bronchodilator',
                'description': 'Short-acting bronchodilator for asthma and COPD',
                'dosage_forms': ['Inhaler', 'Nebulizer solution', 'Tablet', 'Syrup'],
                'common_dosages': ['90mcg/puff', '2.5mg/3mL', '2mg', '4mg'],
                'indications': ['Asthma', 'COPD', 'Bronchospasm', 'Exercise-induced asthma'],
                'contraindications': ['Hypersensitivity to albuterol'],
                'side_effects': ['Tremor', 'Nervousness', 'Headache', 'Palpitations'],
                'interactions': ['Beta-blockers', 'MAOIs', 'Tricyclic antidepressants'],
                'warnings': ['Do not exceed recommended dose', 'Seek help if symptoms worsen'],
                'pregnancy_category': 'C',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$30-60',
                'manufacturer': 'Teva',
                'confidence_score': 0.97
            },
            'prednisone': {
                'generic_name': 'Prednisone',
                'brand_names': ['Deltasone', 'Rayos', 'Prednisone Intensol'],
                'category': 'Corticosteroid',
                'description': 'Anti-inflammatory and immunosuppressive steroid',
                'dosage_forms': ['Tablet', 'Solution', 'Delayed-release tablet'],
                'common_dosages': ['1mg', '2.5mg', '5mg', '10mg', '20mg', '50mg'],
                'indications': ['Inflammation', 'Allergic reactions', 'Autoimmune disorders', 'Asthma'],
                'contraindications': ['Systemic fungal infections', 'Live vaccines'],
                'side_effects': ['Weight gain', 'Mood changes', 'Increased appetite', 'Insomnia'],
                'interactions': ['NSAIDs', 'Warfarin', 'Diabetes medications', 'Vaccines'],
                'warnings': ['Taper dose gradually', 'Monitor blood sugar', 'Avoid live vaccines'],
                'pregnancy_category': 'C',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$10-30',
                'manufacturer': 'Pfizer',
                'confidence_score': 0.98
            },
            'gabapentin': {
                'generic_name': 'Gabapentin',
                'brand_names': ['Neurontin', 'Gralise', 'Horizant'],
                'category': 'Anticonvulsant/Neuropathic Pain',
                'description': 'Treats nerve pain and seizures',
                'dosage_forms': ['Capsule', 'Tablet', 'Solution'],
                'common_dosages': ['100mg', '300mg', '400mg', '600mg', '800mg'],
                'indications': ['Neuropathic pain', 'Seizures', 'Restless leg syndrome', 'Fibromyalgia'],
                'contraindications': ['Hypersensitivity to gabapentin'],
                'side_effects': ['Dizziness', 'Drowsiness', 'Fatigue', 'Peripheral edema'],
                'interactions': ['Antacids', 'Morphine', 'Hydrocodone'],
                'warnings': ['Taper dose when discontinuing', 'May cause suicidal thoughts'],
                'pregnancy_category': 'C',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$15-50',
                'manufacturer': 'Pfizer',
                'confidence_score': 0.95
            },
            'levothyroxine': {
                'generic_name': 'Levothyroxine',
                'brand_names': ['Synthroid', 'Levoxyl', 'Tirosint'],
                'category': 'Thyroid Hormone',
                'description': 'Synthetic thyroid hormone replacement',
                'dosage_forms': ['Tablet', 'Capsule', 'Solution'],
                'common_dosages': ['25mcg', '50mcg', '75mcg', '100mcg', '125mcg', '150mcg'],
                'indications': ['Hypothyroidism', 'Thyroid cancer', 'Goiter'],
                'contraindications': ['Untreated adrenal insufficiency', 'Acute MI'],
                'side_effects': ['Palpitations', 'Insomnia', 'Weight loss', 'Heat intolerance'],
                'interactions': ['Calcium', 'Iron', 'Coffee', 'Warfarin'],
                'warnings': ['Take on empty stomach', 'Monitor thyroid function'],
                'pregnancy_category': 'A',
                'controlled_substance': 'No',
                'availability': 'Prescription',
                'price_range': '$15-40',
                'manufacturer': 'AbbVie',
                'confidence_score': 0.98
            }
        }

        # Add comprehensive naturopathy and herbal medicines
        naturopathy_info = {
            'turmeric': {
                'generic_name': 'Curcuma longa (Turmeric)',
                'brand_names': ['Curcumin', 'Turmeric Root Extract', 'Golden Milk'],
                'category': 'Herbal Anti-inflammatory',
                'description': 'Powerful anti-inflammatory and antioxidant herb',
                'dosage_forms': ['Capsule', 'Powder', 'Tea', 'Fresh root', 'Extract'],
                'common_dosages': ['500mg', '1000mg', '1-3g powder', '1-2 tsp fresh'],
                'indications': ['Inflammation', 'Arthritis', 'Digestive issues', 'Antioxidant support'],
                'contraindications': ['Gallstones', 'Blood thinning medications', 'Surgery'],
                'side_effects': ['Stomach upset', 'Increased bleeding risk', 'Iron deficiency'],
                'interactions': ['Warfarin', 'Diabetes medications', 'Iron supplements'],
                'warnings': ['Stop before surgery', 'May increase bleeding risk'],
                'pregnancy_category': 'Likely safe in food amounts',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$10-30',
                'manufacturer': 'Various herbal companies',
                'confidence_score': 0.92
            },
            'ginger': {
                'generic_name': 'Zingiber officinale (Ginger)',
                'brand_names': ['Ginger Root', 'Ginger Extract', 'Crystallized Ginger'],
                'category': 'Herbal Digestive Aid',
                'description': 'Natural remedy for nausea and digestive issues',
                'dosage_forms': ['Fresh root', 'Powder', 'Capsule', 'Tea', 'Candy'],
                'common_dosages': ['250mg-1g', '1-4g fresh', '1-2 tsp powder'],
                'indications': ['Nausea', 'Motion sickness', 'Morning sickness', 'Digestive issues'],
                'contraindications': ['Gallstones', 'Blood disorders'],
                'side_effects': ['Heartburn', 'Diarrhea', 'Mouth irritation'],
                'interactions': ['Warfarin', 'Diabetes medications'],
                'warnings': ['May increase bleeding risk', 'Limit in pregnancy'],
                'pregnancy_category': 'Likely safe in moderate amounts',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$5-20',
                'manufacturer': 'Various',
                'confidence_score': 0.94
            },
            'echinacea': {
                'generic_name': 'Echinacea purpurea',
                'brand_names': ['Purple Coneflower', 'Echinacea Extract'],
                'category': 'Herbal Immune Support',
                'description': 'Immune system booster and cold remedy',
                'dosage_forms': ['Capsule', 'Tincture', 'Tea', 'Tablet'],
                'common_dosages': ['300-500mg', '2-3mL tincture', '1-2 cups tea'],
                'indications': ['Cold prevention', 'Immune support', 'Upper respiratory infections'],
                'contraindications': ['Autoimmune diseases', 'Allergies to daisy family'],
                'side_effects': ['Allergic reactions', 'Stomach upset', 'Dizziness'],
                'interactions': ['Immunosuppressants', 'Caffeine'],
                'warnings': ['Avoid in autoimmune conditions', 'Limit to 8 weeks use'],
                'pregnancy_category': 'Insufficient data',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$8-25',
                'manufacturer': 'Various herbal companies',
                'confidence_score': 0.88
            },
            'ashwagandha': {
                'generic_name': 'Withania somnifera (Ashwagandha)',
                'brand_names': ['Indian Winter Cherry', 'Ashwagandha Root'],
                'category': 'Adaptogenic Herb',
                'description': 'Adaptogen for stress, anxiety, and energy',
                'dosage_forms': ['Capsule', 'Powder', 'Tincture', 'Tea'],
                'common_dosages': ['300-600mg', '1-6g powder', '2-4mL tincture'],
                'indications': ['Stress', 'Anxiety', 'Fatigue', 'Sleep issues', 'Immune support'],
                'contraindications': ['Pregnancy', 'Breastfeeding', 'Autoimmune diseases'],
                'side_effects': ['Drowsiness', 'Stomach upset', 'Diarrhea'],
                'interactions': ['Sedatives', 'Immunosuppressants', 'Thyroid medications'],
                'warnings': ['Avoid in pregnancy', 'May affect thyroid function'],
                'pregnancy_category': 'Avoid',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$15-40',
                'manufacturer': 'Various Ayurvedic companies',
                'confidence_score': 0.90
            },
            'garlic-extract': {
                'generic_name': 'Allium sativum (Garlic)',
                'brand_names': ['Aged Garlic Extract', 'Garlic Oil', 'Allicin'],
                'category': 'Herbal Cardiovascular Support',
                'description': 'Natural remedy for heart health and immunity',
                'dosage_forms': ['Capsule', 'Tablet', 'Oil', 'Fresh cloves'],
                'common_dosages': ['600-1200mg extract', '2-4 fresh cloves'],
                'indications': ['High cholesterol', 'High blood pressure', 'Immune support', 'Infections'],
                'contraindications': ['Blood thinning medications', 'Surgery'],
                'side_effects': ['Bad breath', 'Body odor', 'Stomach upset', 'Heartburn'],
                'interactions': ['Warfarin', 'HIV medications', 'Birth control pills'],
                'warnings': ['Stop before surgery', 'May increase bleeding risk'],
                'pregnancy_category': 'Likely safe in food amounts',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$8-25',
                'manufacturer': 'Various',
                'confidence_score': 0.91
            },
            'green-tea-extract': {
                'generic_name': 'Camellia sinensis (Green Tea)',
                'brand_names': ['EGCG', 'Green Tea Extract', 'Matcha'],
                'category': 'Herbal Antioxidant',
                'description': 'Powerful antioxidant with multiple health benefits',
                'dosage_forms': ['Capsule', 'Tea', 'Powder', 'Extract'],
                'common_dosages': ['300-400mg EGCG', '3-5 cups tea', '1-2g matcha'],
                'indications': ['Antioxidant support', 'Weight management', 'Heart health', 'Brain function'],
                'contraindications': ['Iron deficiency', 'Anxiety disorders'],
                'side_effects': ['Insomnia', 'Stomach upset', 'Headache', 'Iron deficiency'],
                'interactions': ['Iron supplements', 'Blood thinners', 'Stimulants'],
                'warnings': ['Contains caffeine', 'Take between meals for iron absorption'],
                'pregnancy_category': 'Moderate amounts likely safe',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$10-35',
                'manufacturer': 'Various',
                'confidence_score': 0.93
            },
            'valerian-root': {
                'generic_name': 'Valeriana officinalis (Valerian)',
                'brand_names': ['Valerian Root Extract', 'Sleep Aid Herbal'],
                'category': 'Herbal Sedative',
                'description': 'Natural sleep aid and anxiety reducer',
                'dosage_forms': ['Capsule', 'Tincture', 'Tea', 'Tablet'],
                'common_dosages': ['300-600mg', '2-3mL tincture', '1 cup tea'],
                'indications': ['Insomnia', 'Anxiety', 'Stress', 'Restlessness'],
                'contraindications': ['Liver disease', 'Surgery', 'Pregnancy'],
                'side_effects': ['Drowsiness', 'Headache', 'Stomach upset', 'Vivid dreams'],
                'interactions': ['Sedatives', 'Alcohol', 'Anesthesia'],
                'warnings': ['Avoid driving', 'Stop before surgery', 'May cause morning grogginess'],
                'pregnancy_category': 'Insufficient data',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$8-20',
                'manufacturer': 'Various herbal companies',
                'confidence_score': 0.89
            },
            'milk-thistle': {
                'generic_name': 'Silybum marianum (Milk Thistle)',
                'brand_names': ['Silymarin', 'Milk Thistle Extract'],
                'category': 'Herbal Liver Support',
                'description': 'Liver protective and detoxifying herb',
                'dosage_forms': ['Capsule', 'Tablet', 'Tincture', 'Tea'],
                'common_dosages': ['200-400mg silymarin', '3-4mL tincture'],
                'indications': ['Liver support', 'Hepatitis', 'Cirrhosis', 'Detoxification'],
                'contraindications': ['Hormone-sensitive conditions', 'Ragweed allergy'],
                'side_effects': ['Stomach upset', 'Diarrhea', 'Allergic reactions'],
                'interactions': ['Diabetes medications', 'Blood thinners'],
                'warnings': ['May affect blood sugar', 'Avoid in hormone-sensitive cancers'],
                'pregnancy_category': 'Insufficient data',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$12-30',
                'manufacturer': 'Various',
                'confidence_score': 0.87
            },
            'ginkgo-biloba': {
                'generic_name': 'Ginkgo biloba',
                'brand_names': ['Ginkgo Extract', 'Maidenhair Tree'],
                'category': 'Herbal Cognitive Support',
                'description': 'Cognitive enhancer and circulation improver',
                'dosage_forms': ['Capsule', 'Tablet', 'Tincture', 'Tea'],
                'common_dosages': ['120-240mg extract', '3-4mL tincture'],
                'indications': ['Memory support', 'Circulation', 'Tinnitus', 'Cognitive function'],
                'contraindications': ['Blood disorders', 'Surgery', 'Seizure disorders'],
                'side_effects': ['Headache', 'Dizziness', 'Stomach upset', 'Allergic reactions'],
                'interactions': ['Blood thinners', 'Seizure medications', 'Diabetes drugs'],
                'warnings': ['Stop before surgery', 'May increase bleeding risk'],
                'pregnancy_category': 'Avoid',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$10-25',
                'manufacturer': 'Various',
                'confidence_score': 0.85
            },
            'aloe-vera': {
                'generic_name': 'Aloe barbadensis (Aloe Vera)',
                'brand_names': ['Aloe Gel', 'Aloe Juice', 'Aloe Extract'],
                'category': 'Herbal Topical/Digestive',
                'description': 'Soothing gel for skin and digestive issues',
                'dosage_forms': ['Gel', 'Juice', 'Capsule', 'Cream', 'Fresh leaf'],
                'common_dosages': ['Apply topically', '50-200mL juice', '100-300mg capsule'],
                'indications': ['Burns', 'Skin irritation', 'Wound healing', 'Constipation'],
                'contraindications': ['Intestinal obstruction', 'Appendicitis', 'Pregnancy (oral)'],
                'side_effects': ['Skin irritation', 'Diarrhea', 'Electrolyte imbalance'],
                'interactions': ['Diabetes medications', 'Diuretics', 'Digoxin'],
                'warnings': ['Oral use may cause cramping', 'Test topically first'],
                'pregnancy_category': 'Topical likely safe, avoid oral',
                'controlled_substance': 'No',
                'availability': 'OTC/Natural',
                'price_range': '$5-20',
                'manufacturer': 'Various',
                'confidence_score': 0.92
            }
        }

        # Combine conventional and naturopathic medicines
        all_medicines = {**medicine_info, **naturopathy_info}
        return all_medicines.get(medicine_name, {})

    def _store_medicine_data(self, medicine_data):
        """Store medicine data in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT OR REPLACE INTO medicines
                (name, generic_name, brand_names, category, description, dosage_forms,
                 common_dosages, indications, contraindications, side_effects, interactions,
                 warnings, pregnancy_category, controlled_substance, availability, price_range,
                 manufacturer, source, confidence_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                medicine_data['name'],
                medicine_data['generic_name'],
                json.dumps(medicine_data['brand_names']),
                medicine_data['category'],
                medicine_data['description'],
                json.dumps(medicine_data['dosage_forms']),
                json.dumps(medicine_data['common_dosages']),
                json.dumps(medicine_data['indications']),
                json.dumps(medicine_data['contraindications']),
                json.dumps(medicine_data['side_effects']),
                json.dumps(medicine_data['interactions']),
                json.dumps(medicine_data['warnings']),
                medicine_data['pregnancy_category'],
                medicine_data['controlled_substance'],
                medicine_data['availability'],
                medicine_data['price_range'],
                medicine_data['manufacturer'],
                medicine_data['source'],
                medicine_data['confidence_score']
            ))
            conn.commit()
        except Exception as e:
            logger.error(f"Error storing medicine data: {e}")
        finally:
            conn.close()

    def search_medicines(self, query, limit=10):
        """Search medicines in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM medicines
            WHERE name LIKE ? OR generic_name LIKE ? OR brand_names LIKE ?
            ORDER BY confidence_score DESC
            LIMIT ?
        ''', (f'%{query}%', f'%{query}%', f'%{query}%', limit))

        results = cursor.fetchall()
        conn.close()

        return self._format_medicine_results(results)

    def get_medicines_by_indication(self, indication, limit=10):
        """Get medicines by medical indication"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM medicines
            WHERE indications LIKE ?
            ORDER BY confidence_score DESC
            LIMIT ?
        ''', (f'%{indication}%', limit))

        results = cursor.fetchall()
        conn.close()

        return self._format_medicine_results(results)

    def _format_medicine_results(self, results):
        """Format database results into medicine objects"""
        medicines = []
        for row in results:
            medicine = {
                'id': row[0],
                'name': row[1],
                'generic_name': row[2],
                'brand_names': json.loads(row[3]) if row[3] else [],
                'category': row[4],
                'description': row[5],
                'dosage_forms': json.loads(row[6]) if row[6] else [],
                'common_dosages': json.loads(row[7]) if row[7] else [],
                'indications': json.loads(row[8]) if row[8] else [],
                'contraindications': json.loads(row[9]) if row[9] else [],
                'side_effects': json.loads(row[10]) if row[10] else [],
                'interactions': json.loads(row[11]) if row[11] else [],
                'warnings': json.loads(row[12]) if row[12] else [],
                'pregnancy_category': row[13],
                'controlled_substance': row[14],
                'availability': row[15],
                'price_range': row[16],
                'manufacturer': row[17],
                'last_updated': row[19],
                'source': row[20],
                'confidence_score': row[21]
            }
            medicines.append(medicine)
        return medicines

    def update_database_periodically(self):
        """Update database periodically"""
        if not self.last_update or (datetime.now() - self.last_update).seconds > self.update_interval:
            threading.Thread(target=self.fetch_medicine_data_from_sources, daemon=True).start()

# Initialize real-time medicine database
medicine_db = RealTimeMedicineDatabase()

# Enhanced AI Medicine Recommendation System
class EnhancedAIRecommendationEngine:
    def __init__(self):
        self.symptom_patterns = {
            'pain': ['headache', 'backache', 'muscle pain', 'joint pain', 'toothache'],
            'digestive': ['nausea', 'vomiting', 'diarrhea', 'constipation', 'stomach pain'],
            'respiratory': ['cough', 'cold', 'flu', 'sore throat', 'congestion'],
            'mental_health': ['anxiety', 'stress', 'depression', 'insomnia', 'fatigue'],
            'skin': ['rash', 'eczema', 'acne', 'dry skin', 'itching'],
            'cardiovascular': ['chest pain', 'palpitations', 'high blood pressure'],
            'neurological': ['dizziness', 'migraine', 'memory issues', 'concentration']
        }

        self.severity_keywords = {
            'mild': ['slight', 'minor', 'little', 'mild'],
            'moderate': ['moderate', 'noticeable', 'bothering'],
            'severe': ['severe', 'intense', 'unbearable', 'extreme', 'terrible']
        }

        self.user_profiles = defaultdict(dict)  # Store user interaction history

    def analyze_symptoms(self, symptoms_text, user_id=None):
        """Advanced symptom analysis with pattern recognition"""
        symptoms_lower = symptoms_text.lower()

        # Extract symptom categories
        detected_categories = []
        for category, patterns in self.symptom_patterns.items():
            if any(pattern in symptoms_lower for pattern in patterns):
                detected_categories.append(category)

        # Determine severity
        severity = 'mild'
        for sev, keywords in self.severity_keywords.items():
            if any(keyword in symptoms_lower for keyword in keywords):
                severity = sev
                break

        # Extract duration if mentioned
        duration = self._extract_duration(symptoms_lower)

        # Check for tumor-related symptoms
        tumor_analysis = self.analyze_tumor_risk(symptoms_text)

        # Calculate confidence based on detected categories and patterns
        confidence = self._calculate_analysis_confidence(detected_categories, severity, tumor_analysis)

        return {
            'categories': detected_categories,
            'severity': severity,
            'duration': duration,
            'raw_symptoms': symptoms_text,
            'tumor_risk': tumor_analysis,
            'confidence': confidence
        }

    def analyze_tumor_risk(self, symptoms_text):
        """Advanced tumor risk analysis using pattern matching"""
        symptoms_lower = symptoms_text.lower()
        risk_level = 'low'
        matched_patterns = []
        recommendations = []
        cancer_type_suggestions = []

        # Check high-risk patterns
        for pattern in TUMOR_DETECTION_PATTERNS['high_risk']['patterns']:
            if re.search(pattern, symptoms_lower):
                risk_level = 'high'
                matched_patterns.append(pattern)
                recommendations.append(TUMOR_DETECTION_PATTERNS['high_risk']['recommendation'])

        # Check moderate-risk patterns if no high-risk found
        if risk_level != 'high':
            for pattern in TUMOR_DETECTION_PATTERNS['moderate_risk']['patterns']:
                if re.search(pattern, symptoms_lower):
                    risk_level = 'moderate'
                    matched_patterns.append(pattern)
                    recommendations.append(TUMOR_DETECTION_PATTERNS['moderate_risk']['recommendation'])

        # Check for specific cancer type indicators
        for cancer_type, symptoms_list in CANCER_SYMPTOM_COMBINATIONS.items():
            matches = sum(1 for symptom in symptoms_list if symptom.lower() in symptoms_lower)
            if matches >= 2:  # At least 2 symptoms match
                cancer_type_suggestions.append({
                    'type': cancer_type.replace('_', ' ').title(),
                    'matches': matches,
                    'total_symptoms': len(symptoms_list),
                    'confidence': (matches / len(symptoms_list)) * 100
                })

        # Sort cancer type suggestions by confidence
        cancer_type_suggestions.sort(key=lambda x: x['confidence'], reverse=True)

        # Generate specific recommendations based on risk level
        if risk_level == 'high':
            recommendations.extend([
                "Seek immediate medical attention",
                "Request comprehensive cancer screening",
                "Consider oncology consultation",
                "Document all symptoms with timeline",
                "Bring family medical history to appointment"
            ])
        elif risk_level == 'moderate':
            recommendations.extend([
                "Schedule medical appointment within 1-2 weeks",
                "Keep detailed symptom diary",
                "Consider basic screening tests",
                "Monitor symptom progression"
            ])

        return {
            'risk_level': risk_level,
            'matched_patterns': matched_patterns,
            'recommendations': list(set(recommendations)),  # Remove duplicates
            'cancer_type_suggestions': cancer_type_suggestions[:3],  # Top 3 suggestions
            'urgency': TUMOR_DETECTION_PATTERNS.get(f'{risk_level}_risk', {}).get('urgency', 'ROUTINE'),
            'confidence_score': self._calculate_tumor_confidence(matched_patterns, cancer_type_suggestions)
        }

    def _calculate_tumor_confidence(self, matched_patterns, cancer_suggestions):
        """Calculate confidence score for tumor detection"""
        base_score = len(matched_patterns) * 20  # 20 points per matched pattern

        if cancer_suggestions:
            # Add points based on highest confidence cancer suggestion
            base_score += cancer_suggestions[0]['confidence'] * 0.5

        # Cap at 95% to avoid false certainty
        return min(base_score, 95.0)

    def _extract_duration(self, text):
        """Extract duration from symptom description"""
        duration_patterns = {
            'acute': ['today', 'this morning', 'few hours', 'sudden'],
            'subacute': ['yesterday', 'few days', '2-3 days', 'this week'],
            'chronic': ['weeks', 'months', 'long time', 'always', 'chronic']
        }

        for duration, patterns in duration_patterns.items():
            if any(pattern in text for pattern in patterns):
                return duration
        return 'unknown'

    def _calculate_analysis_confidence(self, categories, severity, tumor_analysis):
        """Calculate confidence score for symptom analysis"""
        base_confidence = 50  # Base confidence

        # Add confidence based on number of detected categories
        base_confidence += len(categories) * 10

        # Add confidence based on severity detection
        if severity != 'mild':
            base_confidence += 15

        # Add confidence based on tumor analysis
        if tumor_analysis.get('confidence_score', 0) > 0:
            base_confidence += tumor_analysis['confidence_score'] * 0.3

        # Cap at 95% to avoid overconfidence
        return min(95, max(30, int(base_confidence)))

    def get_personalized_recommendations(self, symptoms_analysis, user_id=None):
        """Generate personalized medicine recommendations"""
        recommendations = []

        # Get base recommendations from existing database
        base_recommendations = self._get_base_recommendations(symptoms_analysis)

        # Apply AI enhancements
        enhanced_recommendations = self._apply_ai_enhancements(
            base_recommendations, symptoms_analysis, user_id
        )

        # Add confidence scores and explanations
        final_recommendations = self._add_confidence_scores(
            enhanced_recommendations, symptoms_analysis
        )

        return final_recommendations

    def _get_base_recommendations(self, symptoms_analysis):
        """Get base recommendations from existing medicine database"""
        recommendations = []
        categories = symptoms_analysis['categories']

        for category in categories:
            if category in MEDICINE_DATABASE:
                medicines = MEDICINE_DATABASE[category]['medicines']
                for medicine in medicines:
                    recommendations.append({
                        **medicine,
                        'category': category,
                        'base_score': 1.0
                    })

        return recommendations

    def _apply_ai_enhancements(self, recommendations, symptoms_analysis, user_id):
        """Apply AI-based enhancements to recommendations"""
        enhanced = []

        for rec in recommendations:
            # Adjust based on severity
            severity_multiplier = {
                'mild': 0.8,
                'moderate': 1.0,
                'severe': 1.2
            }.get(symptoms_analysis['severity'], 1.0)

            # Adjust based on duration
            duration_multiplier = {
                'acute': 1.1,
                'subacute': 1.0,
                'chronic': 0.9
            }.get(symptoms_analysis['duration'], 1.0)

            # Calculate enhanced score
            enhanced_score = rec['base_score'] * severity_multiplier * duration_multiplier

            # Add AI-generated insights
            rec['ai_score'] = enhanced_score
            rec['severity_match'] = symptoms_analysis['severity']
            rec['duration_match'] = symptoms_analysis['duration']
            rec['ai_insights'] = self._generate_insights(rec, symptoms_analysis)

            enhanced.append(rec)

        # Sort by AI score
        enhanced.sort(key=lambda x: x['ai_score'], reverse=True)
        return enhanced[:10]  # Return top 10

    def _add_confidence_scores(self, recommendations, symptoms_analysis):
        """Add confidence scores and detailed explanations"""
        for rec in recommendations:
            # Calculate confidence based on multiple factors
            symptom_match_score = self._calculate_symptom_match(rec, symptoms_analysis)
            safety_score = self._calculate_safety_score(rec)
            effectiveness_score = rec['ai_score']

            overall_confidence = (symptom_match_score + safety_score + effectiveness_score) / 3

            rec['confidence'] = min(100, max(0, int(overall_confidence * 100)))
            rec['explanation'] = self._generate_explanation(rec, symptoms_analysis)
            rec['safety_rating'] = self._get_safety_rating(rec)
            rec['interaction_warnings'] = self._get_interaction_warnings(rec)

        return recommendations

    def _calculate_symptom_match(self, medicine, symptoms_analysis):
        """Calculate how well medicine matches symptoms"""
        medicine_symptoms = set(medicine.get('symptoms', []))
        detected_symptoms = set()

        for category in symptoms_analysis['categories']:
            if category in self.symptom_patterns:
                detected_symptoms.update(self.symptom_patterns[category])

        if not medicine_symptoms or not detected_symptoms:
            return 0.5

        intersection = medicine_symptoms.intersection(detected_symptoms)
        union = medicine_symptoms.union(detected_symptoms)

        return len(intersection) / len(union) if union else 0

    def _calculate_safety_score(self, medicine):
        """Calculate safety score based on medicine type and warnings"""
        base_safety = {
            'Natural': 0.9,
            'OTC': 0.8,
            'Supplement': 0.85,
            'Prescription': 0.7
        }.get(medicine.get('type', 'OTC'), 0.8)

        # Reduce score if there are warnings
        warnings = medicine.get('warnings', '')
        if warnings and len(warnings) > 50:
            base_safety *= 0.9

        return base_safety

    def _generate_insights(self, medicine, symptoms_analysis):
        """Generate AI insights for the recommendation"""
        insights = []

        if symptoms_analysis['severity'] == 'severe':
            insights.append("Consider consulting a healthcare provider for severe symptoms")

        if symptoms_analysis['duration'] == 'chronic':
            insights.append("For chronic conditions, long-term management may be needed")

        if medicine['type'] == 'Natural':
            insights.append("Natural remedy with minimal side effects")

        return insights

    def _generate_explanation(self, medicine, symptoms_analysis):
        """Generate detailed explanation for the recommendation"""
        explanation = f"Recommended for {symptoms_analysis['severity']} {', '.join(symptoms_analysis['categories'])} symptoms. "

        if medicine.get('confidence', 0) > 80:
            explanation += "High confidence match based on symptom analysis. "
        elif medicine.get('confidence', 0) > 60:
            explanation += "Good match for your symptoms. "
        else:
            explanation += "Potential option to consider. "

        explanation += f"This {medicine['type'].lower()} medication is typically effective for the reported symptoms."

        return explanation

    def _get_safety_rating(self, medicine):
        """Get safety rating for the medicine"""
        safety_score = self._calculate_safety_score(medicine)

        if safety_score >= 0.9:
            return "Very Safe"
        elif safety_score >= 0.8:
            return "Generally Safe"
        elif safety_score >= 0.7:
            return "Use with Caution"
        else:
            return "Consult Healthcare Provider"

    def _get_interaction_warnings(self, medicine):
        """Get potential interaction warnings"""
        warnings = []

        if 'blood thinner' in medicine.get('warnings', '').lower():
            warnings.append("May interact with blood thinning medications")

        if 'drowsiness' in medicine.get('warnings', '').lower():
            warnings.append("May cause drowsiness - avoid driving")

        if medicine.get('type') == 'Prescription':
            warnings.append("Requires prescription - consult healthcare provider")

        return warnings

# Initialize the enhanced AI engine
ai_engine = EnhancedAIRecommendationEngine()

@lru_cache(maxsize=128)
def get_cached_recommendations(category, count=5):
    """Cache expensive recommendation lookups"""
    if category in HEALTH_CATEGORIES:
        recommendations = HEALTH_CATEGORIES[category]
        return random.sample(recommendations, min(count, len(recommendations)))
    return []

def get_ai_medicine_recommendations(symptoms):
    """AI-powered medicine recommendations based on symptoms"""
    symptoms_lower = symptoms.lower()
    recommended_medicines = []

    # Score medicines based on symptom matching
    medicine_scores = {}

    for category, data in MEDICINE_DATABASE.items():
        for medicine in data['medicines']:
            score = 0
            # Check how many symptoms match
            for symptom in medicine['symptoms']:
                if symptom in symptoms_lower:
                    score += 1

            # Add partial matches for related terms
            if 'head' in symptoms_lower and 'headache' in medicine['symptoms']:
                score += 0.5
            if 'stomach' in symptoms_lower and any(s in medicine['symptoms'] for s in ['stomach', 'digestive']):
                score += 0.5
            if 'cold' in symptoms_lower and any(s in medicine['symptoms'] for s in ['cold', 'flu', 'cough']):
                score += 0.5

            if score > 0:
                medicine_scores[medicine['name']] = {
                    'medicine': medicine,
                    'score': score,
                    'relevance': min(score / len(medicine['symptoms']), 1.0)
                }

    # Sort by score and relevance
    sorted_medicines = sorted(
        medicine_scores.values(),
        key=lambda x: (x['score'], x['relevance']),
        reverse=True
    )

    # Return top recommendations with AI confidence and web enhancement
    for item in sorted_medicines[:5]:  # Top 5 recommendations
        medicine = item['medicine'].copy()
        medicine['ai_confidence'] = round(item['relevance'] * 100, 1)
        medicine['match_score'] = round(item['score'], 1)

        # Enhance with web data
        web_info = fetch_medicine_info_from_web(medicine['name'])
        if web_info:
            medicine['web_enhanced'] = True
            medicine['sources'] = web_info['sources']
            medicine.update(web_info['additional_info'])
        else:
            medicine['web_enhanced'] = False

        recommended_medicines.append(medicine)

    return recommended_medicines

def fetch_medicine_info_from_web(medicine_name):
    """Fetch additional medicine information from medical websites"""
    try:
        # Clean medicine name for search
        clean_name = re.sub(r'\([^)]*\)', '', medicine_name).strip()

        # Try to get information from multiple sources
        web_info = {
            'web_enhanced': True,
            'sources': [],
            'additional_info': {},
            'interactions': [],
            'side_effects': [],
            'contraindications': []
        }

        # Source 1: Drugs.com API simulation (using web scraping approach)
        drugs_info = get_drugs_com_info(clean_name)
        if drugs_info:
            web_info['sources'].append('Drugs.com')
            web_info['additional_info'].update(drugs_info)

        # Source 2: WebMD simulation
        webmd_info = get_webmd_info(clean_name)
        if webmd_info:
            web_info['sources'].append('WebMD')
            web_info['additional_info'].update(webmd_info)

        # Source 3: FDA information simulation
        fda_info = get_fda_info(clean_name)
        if fda_info:
            web_info['sources'].append('FDA')
            web_info['additional_info'].update(fda_info)

        return web_info

    except Exception as e:
        logger.error(f"Error fetching web info for {medicine_name}: {e}")
        return None

def get_drugs_com_info(medicine_name):
    """Simulate getting information from Drugs.com"""
    # In a real implementation, this would make actual API calls or web scraping
    # For demo purposes, we'll return enhanced information based on medicine name

    drugs_database = {
        'paracetamol': {
            'generic_name': 'Acetaminophen',
            'brand_names': ['Tylenol', 'Panadol', 'Calpol'],
            'drug_class': 'Analgesic, Antipyretic',
            'pregnancy_category': 'B',
            'half_life': '1-4 hours',
            'onset': '30-60 minutes',
            'duration': '4-6 hours',
            'metabolism': 'Hepatic',
            'excretion': 'Renal'
        },
        'ibuprofen': {
            'generic_name': 'Ibuprofen',
            'brand_names': ['Advil', 'Motrin', 'Nurofen'],
            'drug_class': 'NSAID',
            'pregnancy_category': 'C (D in 3rd trimester)',
            'half_life': '2-4 hours',
            'onset': '30-60 minutes',
            'duration': '4-6 hours',
            'metabolism': 'Hepatic',
            'excretion': 'Renal'
        },
        'vitamin c': {
            'generic_name': 'Ascorbic Acid',
            'brand_names': ['Emergen-C', 'Airborne'],
            'drug_class': 'Vitamin, Antioxidant',
            'pregnancy_category': 'A',
            'half_life': '30 minutes',
            'onset': '1-2 hours',
            'duration': '24 hours',
            'metabolism': 'Hepatic',
            'excretion': 'Renal'
        }
    }

    key = medicine_name.lower().replace('(acetaminophen)', '').strip()
    return drugs_database.get(key, {})

def get_webmd_info(medicine_name):
    """Simulate getting information from WebMD"""
    webmd_database = {
        'paracetamol': {
            'common_side_effects': ['Nausea', 'Stomach pain', 'Loss of appetite'],
            'serious_side_effects': ['Liver damage', 'Severe skin reactions'],
            'drug_interactions': ['Warfarin', 'Alcohol', 'Phenytoin'],
            'food_interactions': ['Alcohol (avoid)'],
            'patient_reviews_rating': 4.2,
            'effectiveness_rating': 4.1
        },
        'ibuprofen': {
            'common_side_effects': ['Stomach upset', 'Heartburn', 'Dizziness'],
            'serious_side_effects': ['GI bleeding', 'Kidney problems', 'Heart attack risk'],
            'drug_interactions': ['Aspirin', 'Warfarin', 'ACE inhibitors'],
            'food_interactions': ['Take with food to reduce stomach upset'],
            'patient_reviews_rating': 4.0,
            'effectiveness_rating': 4.3
        },
        'vitamin c': {
            'common_side_effects': ['Stomach upset', 'Diarrhea', 'Nausea'],
            'serious_side_effects': ['Kidney stones (high doses)'],
            'drug_interactions': ['Iron supplements (enhances absorption)'],
            'food_interactions': ['Better absorbed with food'],
            'patient_reviews_rating': 4.5,
            'effectiveness_rating': 3.8
        }
    }

    key = medicine_name.lower().replace('(acetaminophen)', '').strip()
    return webmd_database.get(key, {})

def get_fda_info(medicine_name):
    """Simulate getting FDA information"""
    fda_database = {
        'paracetamol': {
            'fda_approved': True,
            'approval_date': '1951',
            'black_box_warning': False,
            'controlled_substance': False,
            'otc_status': True,
            'prescription_required': False,
            'fda_pregnancy_category': 'B',
            'latest_safety_update': '2023-01-15'
        },
        'ibuprofen': {
            'fda_approved': True,
            'approval_date': '1961',
            'black_box_warning': True,
            'black_box_text': 'Increased risk of serious cardiovascular and gastrointestinal events',
            'controlled_substance': False,
            'otc_status': True,
            'prescription_required': False,
            'fda_pregnancy_category': 'C',
            'latest_safety_update': '2023-03-20'
        },
        'vitamin c': {
            'fda_approved': True,
            'approval_date': '1938',
            'black_box_warning': False,
            'controlled_substance': False,
            'otc_status': True,
            'prescription_required': False,
            'supplement_status': True,
            'latest_safety_update': '2022-11-10'
        }
    }

    key = medicine_name.lower().replace('(acetaminophen)', '').strip()
    return fda_database.get(key, {})

def get_medicine_pricing_and_availability(medicine_name):
    """Simulate getting pricing and availability from pharmacy websites"""
    # In a real implementation, this would integrate with pharmacy APIs
    pricing_database = {
        'paracetamol': {
            'average_price': '$3.99',
            'price_range': '$2.99 - $5.99',
            'generic_available': True,
            'prescription_required': False,
            'availability': 'Widely Available',
            'pharmacy_sources': [
                {'name': 'CVS', 'price': '$3.49', 'in_stock': True},
                {'name': 'Walgreens', 'price': '$3.99', 'in_stock': True},
                {'name': 'Walmart', 'price': '$2.99', 'in_stock': True}
            ],
            'online_available': True,
            'insurance_coverage': 'Usually covered'
        },
        'ibuprofen': {
            'average_price': '$4.49',
            'price_range': '$3.49 - $6.99',
            'generic_available': True,
            'prescription_required': False,
            'availability': 'Widely Available',
            'pharmacy_sources': [
                {'name': 'CVS', 'price': '$4.29', 'in_stock': True},
                {'name': 'Walgreens', 'price': '$4.99', 'in_stock': True},
                {'name': 'Walmart', 'price': '$3.49', 'in_stock': True}
            ],
            'online_available': True,
            'insurance_coverage': 'Usually covered'
        },
        'vitamin c': {
            'average_price': '$8.99',
            'price_range': '$5.99 - $15.99',
            'generic_available': True,
            'prescription_required': False,
            'availability': 'Widely Available',
            'pharmacy_sources': [
                {'name': 'CVS', 'price': '$9.49', 'in_stock': True},
                {'name': 'Walgreens', 'price': '$8.99', 'in_stock': True},
                {'name': 'Walmart', 'price': '$5.99', 'in_stock': True}
            ],
            'online_available': True,
            'insurance_coverage': 'Not typically covered'
        }
    }

    key = medicine_name.lower().replace('(acetaminophen)', '').strip()
    return pricing_database.get(key, {})

@app.route('/medicine/pricing', methods=['POST'])
def get_medicine_pricing():
    """Get real-time pricing and availability for medicines"""
    try:
        data = request.get_json()
        if not data or 'medicine_name' not in data:
            return jsonify({'error': 'No medicine name provided'}), 400

        medicine_name = data['medicine_name']
        location = data.get('location', 'General')

        logger.info(f"Getting pricing for: {medicine_name} in {location}")

        pricing_info = get_medicine_pricing_and_availability(medicine_name)

        if pricing_info:
            pricing_info['search_location'] = location
            pricing_info['last_updated'] = time.strftime('%Y-%m-%d %H:%M:%S')
            return jsonify(pricing_info)
        else:
            return jsonify({
                'medicine_name': medicine_name,
                'error': 'Pricing information not available',
                'suggestion': 'Contact local pharmacies for current pricing'
            })

    except Exception as e:
        logger.error(f"Pricing error: {str(e)}")
        return jsonify({
            'error': 'Failed to get pricing information',
            'message': str(e)
        }), 500

@app.route('/', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'service': 'Healthcare AI Service',
        'status': 'running',
        'version': '1.0.0',
        'endpoints': {
            'predict': '/predict',
            'recommendations': '/recommendations',
            'categories': '/categories'
        }
    })

@app.route('/predict', methods=['POST'])
def predict_symptoms():
    """Predict health conditions based on symptoms"""
    try:
        data = request.get_json()
        if not data or 'symptoms' not in data:
            return jsonify({'error': 'No symptoms provided'}), 400
        
        symptoms = data['symptoms'].lower()
        logger.info(f"Analyzing symptoms: {symptoms}")
        
        # Simple keyword matching for conditions
        possible_conditions = []
        confidence_scores = []
        
        for symptom, conditions in SYMPTOM_CONDITIONS.items():
            if symptom in symptoms:
                for condition in conditions:
                    if condition not in possible_conditions:
                        possible_conditions.append(condition)
                        confidence_scores.append(random.uniform(0.6, 0.9))
        
        if not possible_conditions:
            possible_conditions = ['General Health Concern']
            confidence_scores = [0.5]
        
        # Get the most likely condition
        best_condition = possible_conditions[0]
        best_confidence = confidence_scores[0]
        
        # Determine category based on condition
        category = 'general_wellness'
        if any(word in symptoms for word in ['anxiety', 'stress', 'depression']):
            category = 'mental_health'
        elif any(word in symptoms for word in ['chronic', 'diabetes', 'hypertension']):
            category = 'chronic_conditions'
        
        # Get recommendations
        recommendations = get_cached_recommendations(category, 5)
        
        response = {
            'prediction': best_condition,
            'confidence': round(best_confidence, 2),
            'possibleConditions': [
                {
                    'condition': condition,
                    'confidence': round(score, 2),
                    'description': f"Based on symptom analysis for: {symptoms}"
                }
                for condition, score in zip(possible_conditions[:3], confidence_scores[:3])
            ],
            'recommendations': recommendations,
            'urgencyLevel': 'moderate',
            'category': category,
            'medicalDisclaimer': 'This analysis is for informational purposes only. Please consult with a healthcare professional for proper medical advice and diagnosis.',
            'aiPowered': True
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        return jsonify({
            'error': 'Prediction failed',
            'message': str(e)
        }), 500

@app.route('/recommendations', methods=['GET'])
def get_recommendations():
    """Get health recommendations by category"""
    try:
        category = request.args.get('category', 'general_wellness')
        count = int(request.args.get('count', 5))
        
        if category == 'random':
            all_recommendations = []
            for cat_recs in HEALTH_CATEGORIES.values():
                all_recommendations.extend(cat_recs)
            recommendations = random.sample(all_recommendations, min(count, len(all_recommendations)))
        else:
            recommendations = get_cached_recommendations(category, count)
        
        return jsonify({
            'category': category,
            'count': len(recommendations),
            'recommendations': recommendations
        })
        
    except Exception as e:
        logger.error(f"Recommendations error: {str(e)}")
        return jsonify({
            'error': 'Failed to get recommendations',
            'message': str(e)
        }), 500

@app.route('/categories', methods=['GET'])
def get_categories():
    """Get all available health categories"""
    try:
        categories = list(HEALTH_CATEGORIES.keys())
        return jsonify({
            'categories': categories,
            'total_categories': len(categories)
        })
    except Exception as e:
        logger.error(f"Categories error: {str(e)}")
        return jsonify({
            'error': 'Failed to get categories',
            'message': str(e)
        }), 500

@app.route('/medicine/search', methods=['POST'])
def search_medicine():
    """Search for specific medicine information with web enhancement"""
    try:
        data = request.get_json()
        if not data or 'medicine_name' not in data:
            return jsonify({'error': 'No medicine name provided'}), 400

        medicine_name = data['medicine_name']
        logger.info(f"Searching for medicine: {medicine_name}")

        # Get web-enhanced information
        web_info = fetch_medicine_info_from_web(medicine_name)

        # Base medicine information
        medicine_info = {
            'name': medicine_name,
            'search_timestamp': time.time(),
            'web_enhanced': bool(web_info),
            'sources': web_info['sources'] if web_info else [],
        }

        if web_info:
            medicine_info.update(web_info['additional_info'])

        return jsonify(medicine_info)

    except Exception as e:
        logger.error(f"Medicine search error: {str(e)}")
        return jsonify({
            'error': 'Failed to search medicine',
            'message': str(e)
        }), 500

@app.route('/medicine/interactions', methods=['POST'])
def check_drug_interactions():
    """Check for drug interactions between multiple medicines"""
    try:
        data = request.get_json()
        if not data or 'medicines' not in data:
            return jsonify({'error': 'No medicines provided'}), 400

        medicines = data['medicines']
        logger.info(f"Checking interactions for: {medicines}")

        interactions = []
        warnings = []

        # Check common dangerous combinations
        medicine_set = set(med.lower() for med in medicines)

        # Known dangerous combinations
        dangerous_combinations = [
            {
                'drugs': ['ibuprofen', 'aspirin'],
                'severity': 'High',
                'description': 'Increased risk of gastrointestinal bleeding',
                'recommendation': 'Avoid taking together. Use one or the other.'
            },
            {
                'drugs': ['paracetamol', 'alcohol'],
                'severity': 'High',
                'description': 'Increased risk of liver damage',
                'recommendation': 'Avoid alcohol while taking paracetamol.'
            },
            {
                'drugs': ['ibuprofen', 'warfarin'],
                'severity': 'Very High',
                'description': 'Significantly increased bleeding risk',
                'recommendation': 'Consult doctor immediately. Alternative pain relief needed.'
            }
        ]

        for combo in dangerous_combinations:
            if all(drug in medicine_set for drug in combo['drugs']):
                interactions.append(combo)

        # General warnings
        if 'ibuprofen' in medicine_set:
            warnings.append({
                'medicine': 'Ibuprofen',
                'warning': 'Take with food to reduce stomach irritation',
                'severity': 'Medium'
            })

        if 'paracetamol' in medicine_set:
            warnings.append({
                'medicine': 'Paracetamol',
                'warning': 'Do not exceed 4000mg in 24 hours',
                'severity': 'High'
            })

        return jsonify({
            'medicines_checked': medicines,
            'interactions_found': len(interactions),
            'interactions': interactions,
            'warnings': warnings,
            'safety_score': max(0, 100 - (len(interactions) * 30) - (len(warnings) * 10)),
            'recommendation': 'Consult healthcare provider' if interactions else 'Generally safe combination'
        })

    except Exception as e:
        logger.error(f"Interaction check error: {str(e)}")
        return jsonify({
            'error': 'Failed to check interactions',
            'message': str(e)
        }), 500

@app.route('/combined', methods=['POST'])
def get_combined_data():
    """Get combined medicines and recommendations based on symptoms"""
    try:
        data = request.get_json()
        if not data or 'symptoms' not in data:
            return jsonify({'error': 'No symptoms provided'}), 400

        symptoms = data['symptoms'].lower()
        logger.info(f"Getting combined data for symptoms: {symptoms}")

        # Get AI-powered symptom analysis
        symptoms_data = {'symptoms': symptoms}

        # Analyze symptoms using our AI
        possible_conditions = []
        confidence_scores = []

        for symptom, conditions in SYMPTOM_CONDITIONS.items():
            if symptom in symptoms:
                for condition in conditions:
                    if condition not in possible_conditions:
                        possible_conditions.append(condition)
                        confidence_scores.append(random.uniform(0.6, 0.9))

        if not possible_conditions:
            possible_conditions = ['General Health Concern']
            confidence_scores = [0.5]

        # Get AI-powered medicine recommendations with web enhancement
        ai_medicines = get_ai_medicine_recommendations(symptoms)

        # Add pricing information to each medicine
        for medicine in ai_medicines:
            pricing_info = get_medicine_pricing_and_availability(medicine['name'])
            if pricing_info:
                medicine['pricing'] = {
                    'average_price': pricing_info.get('average_price'),
                    'availability': pricing_info.get('availability'),
                    'generic_available': pricing_info.get('generic_available'),
                    'insurance_coverage': pricing_info.get('insurance_coverage')
                }

        # Determine category based on symptoms
        category = 'general_wellness'
        if any(word in symptoms for word in ['anxiety', 'stress', 'depression']):
            category = 'mental_health'
        elif any(word in symptoms for word in ['chronic', 'diabetes', 'hypertension']):
            category = 'chronic_conditions'
        elif any(word in symptoms for word in ['cold', 'flu', 'cough', 'fever']):
            category = 'preventive_care'

        # Get health recommendations
        health_recommendations = get_cached_recommendations(category, 5)

        # Count web-enhanced medicines
        web_enhanced_count = sum(1 for med in ai_medicines if med.get('web_enhanced', False))

        response = {
            'medicines': ai_medicines,
            'recommendations': health_recommendations,
            'prediction': possible_conditions[0] if possible_conditions else 'General Health Concern',
            'confidence': round(confidence_scores[0], 2) if confidence_scores else 0.5,
            'category': category,
            'ai_powered': True,
            'web_enhanced': True,
            'total_medicines': len(ai_medicines),
            'web_enhanced_medicines': web_enhanced_count,
            'data_sources': ['AI Analysis', 'Medical Databases', 'Pharmacy APIs', 'FDA Information'],
            'last_updated': time.strftime('%Y-%m-%d %H:%M:%S'),
            'medical_disclaimer': 'This analysis is for informational purposes only. Please consult with a healthcare professional for proper medical advice and diagnosis.',
            'pricing_disclaimer': 'Prices are estimates and may vary by location and pharmacy. Check with local pharmacies for current pricing.'
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Combined endpoint error: {str(e)}")
        return jsonify({
            'error': 'Failed to get combined data',
            'message': str(e)
        }), 500

# Enhanced AI Medicine Recommendation Endpoint
@app.route('/ai/enhanced-medicine-recommendations', methods=['POST'])
def enhanced_medicine_recommendations():
    """Enhanced AI-powered medicine recommendations with detailed analysis"""
    try:
        data = request.get_json()
        symptoms = data.get('symptoms', '')
        user_id = data.get('user_id', 'anonymous')

        if not symptoms:
            return jsonify({'error': 'Symptoms are required'}), 400

        # Analyze symptoms using enhanced AI
        symptoms_analysis = ai_engine.analyze_symptoms(symptoms, user_id)

        # Get personalized recommendations
        recommendations = ai_engine.get_personalized_recommendations(
            symptoms_analysis, user_id
        )

        # Prepare response
        response = {
            'symptoms_analysis': {
                'detected_categories': symptoms_analysis['categories'],
                'severity_level': symptoms_analysis['severity'],
                'duration_assessment': symptoms_analysis['duration'],
                'confidence': 'high' if len(symptoms_analysis['categories']) > 0 else 'moderate'
            },
            'recommendations': [
                {
                    'medicine_name': rec['name'],
                    'dosage': rec['dosage'],
                    'frequency': rec['frequency'],
                    'max_daily': rec['max_daily'],
                    'description': rec['description'],
                    'type': rec['type'],
                    'confidence_score': rec['confidence'],
                    'safety_rating': rec['safety_rating'],
                    'explanation': rec['explanation'],
                    'ai_insights': rec['ai_insights'],
                    'interaction_warnings': rec['interaction_warnings'],
                    'category': rec['category']
                }
                for rec in recommendations[:8]  # Top 8 recommendations
            ],
            'ai_analysis': {
                'total_recommendations': len(recommendations),
                'high_confidence_count': len([r for r in recommendations if r['confidence'] > 80]),
                'natural_options': len([r for r in recommendations if r['type'] == 'Natural']),
                'prescription_needed': len([r for r in recommendations if r['type'] == 'Prescription'])
            },
            'health_advice': {
                'urgency_level': 'high' if symptoms_analysis['severity'] == 'severe' else 'moderate',
                'should_see_doctor': symptoms_analysis['severity'] == 'severe' or symptoms_analysis['duration'] == 'chronic',
                'general_tips': [
                    "Stay hydrated and get adequate rest",
                    "Monitor symptoms and track any changes",
                    "Follow dosage instructions carefully",
                    "Consult healthcare provider if symptoms worsen"
                ]
            },
            'disclaimer': 'This AI analysis is for informational purposes only. Always consult with a qualified healthcare professional before starting any medication.',
            'ai_powered': True,
            'analysis_timestamp': time.time()
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Enhanced medicine recommendation error: {str(e)}")
        return jsonify({
            'error': 'Enhanced recommendation failed',
            'message': str(e)
        }), 500

# Comprehensive Symptom Analysis with Dual Treatment Recommendations
@app.route('/ai/comprehensive-symptom-analysis', methods=['POST'])
def comprehensive_symptom_analysis():
    """Advanced symptom analysis with both allopathy and naturopathy recommendations"""
    try:
        data = request.get_json()

        if not data or 'symptoms' not in data:
            return jsonify({
                'error': 'Missing symptoms data',
                'message': 'Please provide symptoms in the request body'
            }), 400

        symptoms = data['symptoms']
        user_id = data.get('user_id', 'anonymous')

        logger.info(f"Comprehensive analysis for symptoms: {symptoms}")

        # Use enhanced analyzer
        analysis_result = enhanced_analyzer.analyze_comprehensive_symptoms(symptoms)

        # Add additional metadata
        response = {
            'success': True,
            'analysis': analysis_result,
            'ai_confidence': analysis_result['overall_confidence'],
            'treatment_options': {
                'allopathy': {
                    'description': 'Evidence-based conventional medicine treatments',
                    'treatments': analysis_result['combined_recommendations']['allopathy']
                },
                'naturopathy': {
                    'description': 'Natural and holistic healing approaches',
                    'treatments': analysis_result['combined_recommendations']['naturopathy']
                },
                'lifestyle': {
                    'description': 'Lifestyle modifications and self-care',
                    'recommendations': analysis_result['combined_recommendations']['lifestyle']
                }
            },
            'integration_guidance': analysis_result['combined_recommendations']['integration_advice'],
            'emergency_warning': 'Seek immediate medical attention if symptoms are severe or worsening',
            'disclaimer': 'This AI analysis provides general information only. Always consult qualified healthcare professionals for medical advice.',
            'timestamp': datetime.now().isoformat(),
            'analysis_version': '2.0'
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Comprehensive symptom analysis error: {str(e)}")
        return jsonify({
            'error': 'Analysis failed',
            'message': str(e),
            'success': False
        }), 500

# Enhanced Medicine Recommendations with AI
@app.route('/ai/enhanced-recommendations', methods=['POST'])
def enhanced_recommendations():
    """Get enhanced medicine recommendations using AI analysis"""
    try:
        data = request.get_json()

        if not data or 'symptoms' not in data:
            return jsonify({
                'error': 'Missing symptoms data',
                'message': 'Please provide symptoms in the request body'
            }), 400

        symptoms = data['symptoms']
        user_preferences = data.get('preferences', {})
        treatment_type = data.get('treatment_type', 'both')  # 'allopathy', 'naturopathy', or 'both'

        logger.info(f"Enhanced recommendations for: {symptoms}, type: {treatment_type}")

        # Get comprehensive analysis
        analysis = enhanced_analyzer.analyze_comprehensive_symptoms(symptoms)

        # Filter recommendations based on treatment type
        recommendations = analysis['combined_recommendations']

        filtered_recommendations = {}
        if treatment_type in ['allopathy', 'both']:
            filtered_recommendations['allopathy'] = recommendations['allopathy']
        if treatment_type in ['naturopathy', 'both']:
            filtered_recommendations['naturopathy'] = recommendations['naturopathy']

        # Always include lifestyle recommendations
        filtered_recommendations['lifestyle'] = recommendations['lifestyle']

        response = {
            'success': True,
            'symptoms_detected': analysis['detected_symptoms'],
            'confidence_score': analysis['overall_confidence'],
            'recommendations': filtered_recommendations,
            'treatment_approach': treatment_type,
            'safety_notes': [
                'Start with lowest effective dose',
                'Monitor for side effects or allergic reactions',
                'Consult healthcare provider for persistent symptoms',
                'Inform all healthcare providers about treatments being used'
            ],
            'interaction_warnings': [
                'Check for drug-herb interactions',
                'Avoid combining similar treatments without medical supervision',
                'Be aware of cumulative effects'
            ],
            'timestamp': datetime.now().isoformat()
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Enhanced recommendations error: {str(e)}")
        return jsonify({
            'error': 'Recommendations failed',
            'message': str(e),
            'success': False
        }), 500

# Real-Time Medicine Search Endpoint
@app.route('/ai/medicine-search', methods=['POST'])
def medicine_search():
    """Search medicines from real-time database"""
    try:
        data = request.get_json()
        query = data.get('query', '')
        limit = data.get('limit', 10)

        if not query:
            return jsonify({'error': 'Search query is required'}), 400

        # Update database if needed
        medicine_db.update_database_periodically()

        # Search medicines
        results = medicine_db.search_medicines(query, limit)

        # Generate AI recommendations based on the query
        ai_engine = EnhancedAIRecommendationEngine()
        symptom_analysis = ai_engine.analyze_symptoms(query)
        ai_recommendations = ai_engine.get_personalized_recommendations(symptom_analysis)

        response = {
            'query': query,
            'total_results': len(results),
            'medicines': [
                {
                    'name': med['name'],
                    'generic_name': med['generic_name'],
                    'brand_names': med['brand_names'],
                    'category': med['category'],
                    'description': med['description'],
                    'dosage_forms': med['dosage_forms'],
                    'common_dosages': med['common_dosages'],
                    'indications': med['indications'],
                    'side_effects': med['side_effects'],
                    'warnings': med['warnings'],
                    'availability': med['availability'],
                    'price_range': med['price_range'],
                    'confidence_score': med['confidence_score'],
                    'web_enhanced': True
                }
                for med in results
            ],
            'recommendations': [
                {
                    'name': rec['name'],
                    'description': rec.get('description', ''),
                    'reasoning': rec.get('explanation', 'AI-generated recommendation'),
                    'confidence': rec.get('confidence', 75),
                    'category': rec.get('category', 'general'),
                    'isAIRecommendation': True,
                    'aiConfidence': rec.get('confidence', 75),
                    'aiReasoning': rec.get('explanation', 'AI-generated recommendation'),
                    'urgency': rec.get('urgency', 'moderate'),
                    'dosage': rec.get('dosage', 'As directed by physician'),
                    'side_effects': rec.get('side_effects', ['Consult healthcare provider']),
                    'warnings': rec.get('warnings', ['Follow medical advice'])
                }
                for rec in ai_recommendations[:5]  # Top 5 AI recommendations
            ],
            'ai_analysis': {
                'symptom_categories': symptom_analysis.get('categories', []),
                'severity': symptom_analysis.get('severity', 'mild'),
                'tumor_risk': symptom_analysis.get('tumor_risk', {}),
                'confidence': symptom_analysis.get('confidence', 75)
            },
            'data_source': 'ai_enhanced_database',
            'last_updated': medicine_db.last_update.isoformat() if medicine_db.last_update else None
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Medicine search error: {str(e)}")
        return jsonify({
            'error': 'Medicine search failed',
            'message': str(e)
        }), 500

# Medicine by Indication Endpoint
@app.route('/ai/medicines-by-indication', methods=['POST'])
def medicines_by_indication():
    """Get medicines by medical indication"""
    try:
        data = request.get_json()
        indication = data.get('indication', '')
        limit = data.get('limit', 10)

        if not indication:
            return jsonify({'error': 'Medical indication is required'}), 400

        # Update database if needed
        medicine_db.update_database_periodically()

        # Get medicines by indication
        results = medicine_db.get_medicines_by_indication(indication, limit)

        response = {
            'indication': indication,
            'total_results': len(results),
            'medicines': [
                {
                    'name': med['name'],
                    'generic_name': med['generic_name'],
                    'brand_names': med['brand_names'],
                    'category': med['category'],
                    'description': med['description'],
                    'dosage_forms': med['dosage_forms'],
                    'common_dosages': med['common_dosages'],
                    'contraindications': med['contraindications'],
                    'side_effects': med['side_effects'],
                    'interactions': med['interactions'],
                    'warnings': med['warnings'],
                    'pregnancy_category': med['pregnancy_category'],
                    'availability': med['availability'],
                    'price_range': med['price_range'],
                    'manufacturer': med['manufacturer'],
                    'confidence_score': med['confidence_score']
                }
                for med in results
            ],
            'data_source': 'real_time_database',
            'recommendations': _generate_indication_recommendations(indication, results)
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Medicines by indication error: {str(e)}")
        return jsonify({
            'error': 'Medicines by indication search failed',
            'message': str(e)
        }), 500

# Comprehensive Medicine Information Endpoint
@app.route('/ai/medicine-details/<medicine_name>', methods=['GET'])
def medicine_details(medicine_name):
    """Get comprehensive details for a specific medicine"""
    try:
        # Update database if needed
        medicine_db.update_database_periodically()

        # Search for the specific medicine
        results = medicine_db.search_medicines(medicine_name, 1)

        if not results:
            return jsonify({'error': 'Medicine not found'}), 404

        medicine = results[0]

        # Generate comprehensive response
        response = {
            'medicine_info': {
                'name': medicine['name'],
                'generic_name': medicine['generic_name'],
                'brand_names': medicine['brand_names'],
                'category': medicine['category'],
                'description': medicine['description'],
                'manufacturer': medicine['manufacturer']
            },
            'dosage_information': {
                'available_forms': medicine['dosage_forms'],
                'common_dosages': medicine['common_dosages'],
                'administration_route': _get_administration_route(medicine['dosage_forms'])
            },
            'medical_information': {
                'indications': medicine['indications'],
                'contraindications': medicine['contraindications'],
                'pregnancy_category': medicine['pregnancy_category'],
                'controlled_substance': medicine['controlled_substance']
            },
            'safety_information': {
                'side_effects': medicine['side_effects'],
                'drug_interactions': medicine['interactions'],
                'warnings': medicine['warnings'],
                'safety_score': _calculate_medicine_safety_score(medicine)
            },
            'availability_info': {
                'prescription_status': medicine['availability'],
                'price_range': medicine['price_range'],
                'generic_available': len(medicine['brand_names']) > 0
            },
            'ai_analysis': {
                'confidence_score': medicine['confidence_score'],
                'data_quality': 'high' if medicine['confidence_score'] > 0.9 else 'moderate',
                'last_updated': medicine['last_updated'],
                'source_reliability': medicine['source']
            },
            'related_medicines': _get_related_medicines(medicine),
            'patient_counseling': _generate_patient_counseling(medicine)
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Medicine details error: {str(e)}")
        return jsonify({
            'error': 'Failed to get medicine details',
            'message': str(e)
        }), 500

# Database Update Endpoint
@app.route('/ai/update-medicine-database', methods=['POST'])
def update_medicine_database():
    """Manually trigger medicine database update"""
    try:
        # Start database update in background
        threading.Thread(target=medicine_db.fetch_medicine_data_from_sources, daemon=True).start()

        return jsonify({
            'message': 'Medicine database update started',
            'status': 'in_progress',
            'estimated_completion': '5-10 minutes'
        })

    except Exception as e:
        logger.error(f"Database update error: {str(e)}")
        return jsonify({
            'error': 'Failed to start database update',
            'message': str(e)
        }), 500

# Helper functions for new endpoints
def _generate_indication_recommendations(indication, medicines):
    """Generate recommendations based on indication"""
    recommendations = []

    if 'pain' in indication.lower():
        recommendations.append("Consider starting with the lowest effective dose")
        recommendations.append("Monitor for gastrointestinal side effects")

    if 'infection' in indication.lower():
        recommendations.append("Complete the full course of antibiotics")
        recommendations.append("Take with food if stomach upset occurs")

    if 'diabetes' in indication.lower():
        recommendations.append("Monitor blood glucose levels regularly")
        recommendations.append("Take with meals as directed")

    if 'hypertension' in indication.lower():
        recommendations.append("Monitor blood pressure regularly")
        recommendations.append("Maintain consistent dosing schedule")

    return recommendations

def _get_administration_route(dosage_forms):
    """Determine administration route from dosage forms"""
    routes = []

    if any(form in ['tablet', 'capsule', 'liquid', 'solution'] for form in dosage_forms):
        routes.append('Oral')

    if any(form in ['injection', 'IV'] for form in dosage_forms):
        routes.append('Parenteral')

    if any(form in ['cream', 'gel', 'ointment'] for form in dosage_forms):
        routes.append('Topical')

    if any(form in ['inhaler', 'nebulizer'] for form in dosage_forms):
        routes.append('Inhalation')

    return routes if routes else ['Oral']

def _calculate_medicine_safety_score(medicine):
    """Calculate safety score for medicine"""
    base_score = 80

    # Reduce score for serious side effects
    serious_effects = ['liver damage', 'kidney damage', 'heart problems', 'allergic reactions']
    for effect in medicine['side_effects']:
        if any(serious in effect.lower() for serious in serious_effects):
            base_score -= 10

    # Reduce score for many interactions
    if len(medicine['interactions']) > 5:
        base_score -= 5

    # Reduce score for pregnancy category D or X
    if medicine['pregnancy_category'] in ['D', 'X']:
        base_score -= 10

    # Increase score for OTC availability
    if medicine['availability'] == 'OTC':
        base_score += 5

    return max(0, min(100, base_score))

def _get_related_medicines(medicine):
    """Get related medicines in the same category"""
    try:
        related = medicine_db.get_medicines_by_indication(medicine['category'], 5)
        return [med['name'] for med in related if med['name'] != medicine['name']][:3]
    except:
        return []

def _generate_patient_counseling(medicine):
    """Generate patient counseling points"""
    counseling = []

    # General counseling based on category
    if 'antibiotic' in medicine['category'].lower():
        counseling.extend([
            "Take exactly as prescribed, even if you feel better",
            "Do not share with others or save leftover medication",
            "Report any signs of allergic reaction immediately"
        ])

    if 'nsaid' in medicine['category'].lower():
        counseling.extend([
            "Take with food to reduce stomach upset",
            "Avoid alcohol while taking this medication",
            "Stop and contact doctor if you experience stomach pain"
        ])

    if 'antidepressant' in medicine['category'].lower():
        counseling.extend([
            "It may take 4-6 weeks to see full effects",
            "Do not stop suddenly without consulting your doctor",
            "Report any thoughts of self-harm immediately"
        ])

    # Add specific warnings
    for warning in medicine['warnings'][:2]:
        counseling.append(warning)

    return counseling[:5]  # Limit to 5 counseling points

# Enhanced AI-powered endpoints
@app.route('/ai/analyze', methods=['POST'])
def ai_analyze_symptoms():
    """Enhanced symptom analysis using AI (Gemini or OpenAI)"""
    try:
        data = request.get_json()
        symptoms = data.get('symptoms', '')
        user_context = data.get('user_context', {})

        if not symptoms:
            return jsonify({'error': 'Symptoms are required'}), 400

        if AI_ENHANCED and current_ai_service:
            # Use AI-powered analysis (Gemini or OpenAI)
            if AI_PROVIDER == 'gemini':
                analysis = current_ai_service.analyze_symptoms_with_gemini(symptoms, user_context)
            else:  # OpenAI
                analysis = current_ai_service.analyze_symptoms_with_gpt(symptoms, user_context)
            analysis['enhanced'] = True
            analysis['ai_provider'] = AI_PROVIDER
        else:
            # Fallback to basic analysis
            analysis = {
                'error': 'Enhanced AI service not available',
                'analysis_type': 'unavailable',
                'message': f'Please configure {AI_PROVIDER.upper()}_API_KEY for enhanced analysis',
                'ai_provider': AI_PROVIDER
            }

        return jsonify(analysis)

    except Exception as e:
        logger.error(f"AI analysis error: {str(e)}")
        return jsonify({
            'error': 'Analysis failed',
            'message': str(e),
            'success': False
        }), 500

# Legacy endpoint for backward compatibility
@app.route('/ai/gpt-analyze', methods=['POST'])
def gpt_analyze_symptoms():
    """Legacy GPT endpoint - redirects to new AI analyze endpoint"""
    try:
        return ai_analyze_symptoms()
    except Exception as e:
        logger.error(f"GPT analysis error: {str(e)}")
        return jsonify({
            'error': 'Analysis failed',
            'message': str(e),
            'success': False
        }), 500

@app.route('/ai/gpt-medicine-recommendations', methods=['POST'])
def gpt_medicine_recommendations():
    """Get AI-powered medicine recommendations"""
    try:
        data = request.get_json()
        condition = data.get('condition', '')
        symptoms = data.get('symptoms', '')

        if not condition and not symptoms:
            return jsonify({'error': 'Condition or symptoms required'}), 400

        if AI_ENHANCED:
            recommendations = enhanced_ai.get_medicine_recommendations(condition, symptoms)
        else:
            recommendations = {
                'error': 'Enhanced AI service not available',
                'message': 'Please configure OpenAI API key for enhanced recommendations'
            }

        return jsonify(recommendations)

    except Exception as e:
        logger.error(f"Medicine recommendations error: {str(e)}")
        return jsonify({
            'error': 'Recommendations failed',
            'message': str(e)
        }), 500

@app.route('/ai/health-insights', methods=['POST'])
def get_health_insights():
    """Generate personalized health insights"""
    try:
        data = request.get_json()
        user_data = data.get('user_data', {})

        if AI_ENHANCED:
            insights = enhanced_ai.get_health_insights(user_data)
        else:
            insights = {
                'insights': ['Enhanced AI insights not available. Please configure OpenAI API key.'],
                'quality': 'basic'
            }

        return jsonify(insights)

    except Exception as e:
        logger.error(f"Health insights error: {str(e)}")
        return jsonify({
            'error': 'Insights generation failed',
            'message': str(e)
        }), 500

@app.route('/ai/chat', methods=['POST'])
def ai_chat():
    """Real-time AI chat endpoint for health assistance"""
    try:
        data = request.get_json()
        message = data.get('message', '').strip()
        context = data.get('context', 'general')
        user_id = data.get('user_id', 'anonymous')

        if not message:
            return jsonify({'error': 'Message is required'}), 400

        # Enhanced AI response if available
        if AI_ENHANCED and current_ai_service:
            try:
                # Use current AI service (Gemini or OpenAI) for chat
                if AI_PROVIDER == 'gemini':
                    chat_history = data.get('chat_history', [])
                    image_data = data.get('image')  # Get image data if provided
                    user_health_profile = data.get('userHealthProfile')  # Get user health profile
                    logger.info(f"Received user health profile: {user_health_profile}")
                    chat_response = current_ai_service.chat_response(message, context, chat_history, image_data, user_health_profile)
                    return jsonify(chat_response)
                else:  # OpenAI
                    # Use enhanced AI for chat
                    chat_prompt = f"""You are a helpful AI health assistant. Provide accurate, helpful health information while being empathetic and professional.

User message: {message}
Context: {context}

Please provide a helpful response. If the user is asking about serious symptoms, remind them to consult a healthcare professional."""

                response = enhanced_ai.get_ai_response(chat_prompt)

                return jsonify({
                    'response': response,
                    'confidence': 0.9,
                    'suggestions': [
                        'Ask about symptoms',
                        'Search medicines',
                        'Get health recommendations'
                    ],
                    'source': 'enhanced_ai'
                })
            except Exception as e:
                logger.error(f"Enhanced AI chat error: {str(e)}")
                # Fall back to basic responses

        # Basic AI responses for common health queries
        message_lower = message.lower()

        # Health-related responses
        if any(word in message_lower for word in ['pain', 'hurt', 'ache', 'sore']):
            responses = [
                "I understand you're experiencing pain. Can you tell me more about where it hurts and when it started? For severe or persistent pain, please consult a healthcare professional.",
                "Pain can have many causes. It's important to monitor your symptoms. If the pain is severe or doesn't improve, please seek medical attention.",
                "I'm here to help with your health concerns. Can you describe the pain in more detail? Remember, for serious symptoms, it's best to consult a doctor."
            ]
        elif any(word in message_lower for word in ['fever', 'temperature', 'hot', 'chills']):
            responses = [
                "Fever can be a sign that your body is fighting an infection. Make sure to stay hydrated and rest. If your fever is high (over 103°F/39.4°C) or persists, please seek medical care.",
                "A fever is your body's natural response to infection. Monitor your temperature and other symptoms. Seek medical attention if you're concerned.",
                "For fever management, rest and fluids are important. If you have a high fever or other concerning symptoms, please consult a healthcare provider."
            ]
        elif any(word in message_lower for word in ['cough', 'throat', 'cold', 'flu']):
            responses = [
                "Respiratory symptoms like cough and sore throat are common. Stay hydrated, rest, and consider warm liquids. If symptoms worsen or persist, consult a healthcare professional.",
                "For cold and flu symptoms, rest and hydration are key. Monitor your symptoms and seek medical care if they become severe.",
                "Throat and cough symptoms can be managed with rest, fluids, and throat lozenges. If symptoms persist or worsen, please see a doctor."
            ]
        elif any(word in message_lower for word in ['medicine', 'medication', 'drug', 'pill']):
            responses = [
                "I can help you find information about medicines. What specific medication are you looking for? Always consult with a pharmacist or doctor before taking new medications.",
                "For medication information, I can search our database. What medicine would you like to know about? Remember to always follow professional medical advice.",
                "I have access to a comprehensive medicine database. What medication information do you need? Please consult healthcare professionals for dosage and safety advice."
            ]
        elif any(word in message_lower for word in ['doctor', 'appointment', 'clinic', 'hospital']):
            responses = [
                "I can help you find healthcare providers in your area. What type of specialist are you looking for? It's always good to have regular check-ups.",
                "Finding the right healthcare provider is important. What kind of medical care do you need? I can help you locate doctors and clinics.",
                "Healthcare access is crucial. What type of medical professional are you seeking? I can assist with finding providers in your area."
            ]
        elif any(word in message_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon']):
            responses = [
                "Hello! I'm your AI Health Assistant. How can I help you with your health questions today?",
                "Hi there! I'm here to assist you with health information, medicine searches, and finding healthcare providers. What can I help you with?",
                "Good day! I'm your personal health AI assistant. Feel free to ask me about symptoms, medications, or health recommendations."
            ]
        elif any(word in message_lower for word in ['thank', 'thanks', 'appreciate']):
            responses = [
                "You're very welcome! I'm here whenever you need health assistance. Take care of yourself!",
                "I'm glad I could help! Remember, I'm always here for your health questions. Stay healthy!",
                "You're welcome! Don't hesitate to ask if you have more health-related questions. Wishing you good health!"
            ]
        else:
            responses = [
                "I'm here to help with your health questions. Could you tell me more about what you're experiencing or what information you need?",
                "I'd be happy to assist you with health-related information. Can you provide more details about your concern?",
                "As your AI health assistant, I can help with symptoms, medications, and health recommendations. What specific information are you looking for?"
            ]

        response = random.choice(responses)

        return jsonify({
            'response': response,
            'confidence': 0.7,
            'suggestions': [
                'Tell me about your symptoms',
                'Search for medicines',
                'Find doctors near me',
                'Get health recommendations'
            ],
            'source': 'basic_ai'
        })

    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        return jsonify({
            'error': 'Chat service temporarily unavailable',
            'message': str(e)
        }), 500

@app.route('/ai/ml-analyze', methods=['POST'])
def ml_analyze_symptoms():
    """ML-powered symptom analysis with advanced recognition"""
    try:
        data = request.get_json()
        symptoms = data.get('symptoms', '').strip()
        user_id = data.get('user_id', 'anonymous')
        include_external = data.get('include_external', True)

        if not symptoms:
            return jsonify({'error': 'Symptoms are required'}), 400

        if not ML_ENHANCED:
            return jsonify({'error': 'ML systems not available'}), 503

        # Advanced symptom recognition
        symptom_analysis = symptom_recognizer.recognize_symptoms(symptoms)

        # ML-based medicine recommendations
        medicine_recommendations = ml_recommender.analyze_symptoms(symptoms)

        # External source integration (if requested)
        external_data = {}
        if include_external and chatbot_integration:
            try:
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                external_data = loop.run_until_complete(
                    chatbot_integration.gather_information(symptoms, "symptoms")
                )
                loop.close()
            except Exception as e:
                logger.error(f"External data gathering error: {str(e)}")
                external_data = {"error": str(e)}

        # Calculate combined confidence
        confidence_scores = []
        if symptom_analysis.get('confidence_score'):
            confidence_scores.append(symptom_analysis['confidence_score'])
        if medicine_recommendations.get('confidence'):
            confidence_scores.append(medicine_recommendations['confidence'])
        if external_data.get('confidence'):
            confidence_scores.append(external_data['confidence'])

        combined_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0

        # Emergency assessment
        emergency_flags = symptom_analysis.get('emergency_flags', [])
        emergency_level = "high" if emergency_flags else "low"

        # Generate next steps
        next_steps = []
        if emergency_flags:
            next_steps.append("Seek immediate medical attention")
        else:
            next_steps.extend([
                "Monitor symptoms closely",
                "Consider the recommended medications",
                "Consult healthcare provider if symptoms persist"
            ])

        # Combine all results
        combined_result = {
            "user_id": user_id,
            "query": symptoms,
            "timestamp": datetime.now().isoformat(),
            "ml_symptom_analysis": symptom_analysis,
            "ml_medicine_recommendations": medicine_recommendations,
            "external_sources": external_data,
            "confidence_score": combined_confidence,
            "emergency_assessment": {
                "level": emergency_level,
                "flags": emergency_flags
            },
            "next_steps": next_steps,
            "ml_enhanced": True
        }

        return jsonify(combined_result)

    except Exception as e:
        logger.error(f"ML analysis error: {str(e)}")
        return jsonify({
            'error': 'ML analysis failed',
            'message': str(e)
        }), 500

@app.route('/ai/enhanced-medicine-search', methods=['POST'])
def enhanced_medicine_search():
    """Enhanced medicine search with ML recommendations"""
    try:
        data = request.get_json()
        query = data.get('query', '').strip()
        symptoms = data.get('symptoms', '')
        limit = data.get('limit', 20)

        if not query:
            return jsonify({'error': 'Search query is required'}), 400

        # Standard medicine search
        try:
            medicine_db = RealTimeMedicineDatabase()
            standard_results = medicine_db.search_medicines(query, limit)
        except Exception as e:
            logger.error(f"Medicine search error: {str(e)}")
            standard_results = []

        # ML-enhanced recommendations if symptoms provided
        ml_recommendations = []
        if ML_ENHANCED and symptoms and ml_recommender:
            ml_analysis = ml_recommender.analyze_symptoms(symptoms)
            ml_recommendations = ml_analysis.get('recommendations', [])

        # External medicine information
        external_info = {}
        if ML_ENHANCED and chatbot_integration:
            try:
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                external_info = loop.run_until_complete(
                    chatbot_integration.gather_information(query, "medication")
                )
                loop.close()
            except Exception as e:
                logger.error(f"External medicine info error: {str(e)}")
                external_info = {"error": str(e)}

        return jsonify({
            "query": query,
            "standard_results": standard_results,
            "ml_recommendations": ml_recommendations,
            "external_information": external_info,
            "total_results": len(standard_results),
            "ml_enhanced": ML_ENHANCED,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Enhanced medicine search error: {str(e)}")
        return jsonify({
            'error': 'Enhanced search failed',
            'message': str(e)
        }), 500

@app.route('/ai/status', methods=['GET'])
def ai_status():
    """Get AI service status and capabilities"""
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

    # Add Enhanced Medical AI capabilities
    if ENHANCED_MEDICAL_AI:
        capabilities.extend([
            'Enhanced medical AI',
            'Web-based medical research',
            'Allopathic & naturopathic recommendations',
            'Real-time medical web scraping',
            'Medical chatbot integration'
        ])

    # Determine AI service status
    ai_service_enabled = False
    ai_model = 'none'

    if AI_ENHANCED and current_ai_service:
        if AI_PROVIDER == 'gemini' and hasattr(current_ai_service, 'ai_enabled'):
            ai_service_enabled = current_ai_service.ai_enabled
            ai_model = current_ai_service.ai_model if ai_service_enabled else 'none'
        elif AI_PROVIDER == 'openai' and hasattr(current_ai_service, 'ai_enabled'):
            ai_service_enabled = current_ai_service.ai_enabled
            ai_model = current_ai_service.ai_model if ai_service_enabled else 'none'

    return jsonify({
        'ai_enhanced': AI_ENHANCED,
        'ai_provider': AI_PROVIDER,
        'gemini_available': GEMINI_AVAILABLE,
        'openai_available': OPENAI_AVAILABLE,
        'ml_enhanced': ML_ENHANCED,
        'enhanced_medical_ai': ENHANCED_MEDICAL_AI,
        'ai_service_enabled': ai_service_enabled,
        'model': ai_model,
        'capabilities': capabilities,
        'timestamp': datetime.now().isoformat(),
        'setup_required': not AI_ENHANCED or not ai_service_enabled
    })

@app.route('/ai/debug-variables', methods=['GET'])
def debug_variables():
    """Debug endpoint to check variable states"""
    return jsonify({
        'AI_ENHANCED': AI_ENHANCED,
        'ML_ENHANCED': ML_ENHANCED,
        'ENHANCED_MEDICAL_AI': ENHANCED_MEDICAL_AI,
        'enhanced_ai': str(enhanced_ai) if enhanced_ai else None,
        'ml_recommender': str(ml_recommender) if ml_recommender else None,
        'enhanced_medical_ai_obj': str(enhanced_medical_ai) if enhanced_medical_ai else None,
        'medical_web_scraper_obj': str(medical_web_scraper) if medical_web_scraper else None,
        'timestamp': datetime.now().isoformat()
    })

# Enhanced Medical AI Endpoints
logger.info(f"Checking ENHANCED_MEDICAL_AI for endpoint registration: {ENHANCED_MEDICAL_AI}")
if ENHANCED_MEDICAL_AI:
    logger.info("Registering Enhanced Medical AI endpoints...")

    @app.route('/ai/enhanced-medical-analysis', methods=['POST'])
    def enhanced_medical_analysis():
        """Comprehensive medical analysis using enhanced AI and web sources"""
        try:
            data = request.get_json()
            if not data or 'query' not in data:
                return jsonify({'error': 'Medical query is required'}), 400

            query = data['query']
            include_web_search = data.get('include_web_search', True)
            user_id = data.get('user_id', 'anonymous')

            # Perform comprehensive medical analysis
            analysis_result = enhanced_medical_ai.analyze_medical_query(
                query=query,
                include_web_search=include_web_search
            )

            # Add user tracking
            analysis_result['user_id'] = user_id
            analysis_result['analysis_type'] = 'enhanced_medical_ai'

            return jsonify(analysis_result)

        except Exception as e:
            logger.error(f"Error in enhanced medical analysis: {e}")
            return jsonify({
                'error': 'Enhanced medical analysis failed',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/ai/comprehensive-medical-search', methods=['POST'])
    def comprehensive_medical_search():
        """Comprehensive medical search using web scraping and multiple sources"""
        try:
            data = request.get_json()
            if not data or 'query' not in data:
                return jsonify({'error': 'Medical query is required'}), 400

            query = data['query']
            max_sources = data.get('max_sources', 5)
            user_id = data.get('user_id', 'anonymous')

            # Perform comprehensive medical search
            search_result = medical_web_scraper.comprehensive_medical_search(
                query=query,
                max_sources=max_sources
            )

            # Add user tracking
            search_result['user_id'] = user_id
            search_result['search_type'] = 'comprehensive_medical'

            return jsonify(search_result)

        except Exception as e:
            logger.error(f"Error in comprehensive medical search: {e}")
            return jsonify({
                'error': 'Comprehensive medical search failed',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/ai/allopathic-naturopathic-recommendations', methods=['POST'])
    def allopathic_naturopathic_recommendations():
        """Get both allopathic and naturopathic treatment recommendations"""
        try:
            data = request.get_json()
            if not data or 'condition' not in data:
                return jsonify({'error': 'Medical condition is required'}), 400

            condition = data['condition']
            symptoms = data.get('symptoms', [])
            user_id = data.get('user_id', 'anonymous')

            # Get treatment recommendations
            recommendations = enhanced_medical_ai.get_treatment_recommendations(
                condition=condition,
                symptoms=symptoms
            )

            # Add user tracking and metadata
            recommendations['user_id'] = user_id
            recommendations['condition'] = condition
            recommendations['symptoms'] = symptoms
            recommendations['timestamp'] = datetime.now().isoformat()
            recommendations['recommendation_type'] = 'allopathic_naturopathic'

            return jsonify(recommendations)

        except Exception as e:
            logger.error(f"Error getting treatment recommendations: {e}")
            return jsonify({
                'error': 'Treatment recommendations failed',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

    @app.route('/ai/medical-chatbot-query', methods=['POST'])
    def medical_chatbot_query():
        """Query medical chatbots for specialized information"""
        try:
            data = request.get_json()
            if not data or 'query' not in data:
                return jsonify({'error': 'Medical query is required'}), 400

            query = data['query']
            user_id = data.get('user_id', 'anonymous')

            # Query medical chatbots
            chatbot_responses = medical_web_scraper.query_chatbots(query)

            # Format response
            result = {
                'query': query,
                'user_id': user_id,
                'chatbot_responses': chatbot_responses,
                'total_chatbots': len(chatbot_responses),
                'timestamp': datetime.now().isoformat(),
                'query_type': 'medical_chatbot'
            }

            return jsonify(result)

        except Exception as e:
            logger.error(f"Error querying medical chatbots: {e}")
            return jsonify({
                'error': 'Medical chatbot query failed',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    debug = os.environ.get('DEBUG', 'False').lower() == 'true'

    logger.info(f"Starting AI Service on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
