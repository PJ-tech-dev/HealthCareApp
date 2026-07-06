"""
Enhanced AI/ML Medicine Recommendation System
Uses machine learning for intelligent medicine recommendations based on symptoms
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import pickle
import json
import logging
from datetime import datetime
import sqlite3
import re
from typing import Dict, List, Tuple, Any

logger = logging.getLogger(__name__)

class MLMedicineRecommender:
    def __init__(self):
        self.symptom_vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        self.medicine_vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words='english'
        )
        self.symptom_classifier = RandomForestClassifier(
            n_estimators=100,
            random_state=42
        )
        self.medicine_encoder = LabelEncoder()
        self.is_trained = False
        self.symptom_medicine_matrix = None
        self.medicine_data = {}
        self.symptom_patterns = {}
        
        # Initialize the system
        self._initialize_data()
        self._train_models()
    
    def _initialize_data(self):
        """Initialize comprehensive medical data"""
        # Enhanced symptom-medicine mapping
        self.medical_knowledge_base = {
            # Respiratory System
            "cough": {
                "medicines": ["Dextromethorphan", "Guaifenesin", "Codeine", "Honey"],
                "severity": "mild",
                "category": "respiratory",
                "related_symptoms": ["throat_pain", "congestion", "fever"]
            },
            "fever": {
                "medicines": ["Paracetamol", "Ibuprofen", "Aspirin", "Acetaminophen"],
                "severity": "moderate",
                "category": "general",
                "related_symptoms": ["headache", "body_ache", "chills"]
            },
            "headache": {
                "medicines": ["Ibuprofen", "Paracetamol", "Aspirin", "Sumatriptan"],
                "severity": "mild",
                "category": "neurological",
                "related_symptoms": ["nausea", "light_sensitivity", "neck_pain"]
            },
            "stomach_pain": {
                "medicines": ["Antacid", "Omeprazole", "Ranitidine", "Simethicone"],
                "severity": "moderate",
                "category": "gastrointestinal",
                "related_symptoms": ["nausea", "vomiting", "bloating"]
            },
            "nausea": {
                "medicines": ["Ondansetron", "Metoclopramide", "Ginger", "Dramamine"],
                "severity": "mild",
                "category": "gastrointestinal",
                "related_symptoms": ["vomiting", "dizziness", "stomach_pain"]
            },
            "diarrhea": {
                "medicines": ["Loperamide", "Bismuth_subsalicylate", "ORS", "Probiotics"],
                "severity": "moderate",
                "category": "gastrointestinal",
                "related_symptoms": ["dehydration", "stomach_cramps", "fever"]
            },
            "constipation": {
                "medicines": ["Psyllium", "Docusate", "Bisacodyl", "Lactulose"],
                "severity": "mild",
                "category": "gastrointestinal",
                "related_symptoms": ["bloating", "stomach_pain", "gas"]
            },
            "anxiety": {
                "medicines": ["Lorazepam", "Alprazolam", "Sertraline", "Chamomile_tea"],
                "severity": "moderate",
                "category": "mental_health",
                "related_symptoms": ["insomnia", "palpitations", "sweating"]
            },
            "insomnia": {
                "medicines": ["Melatonin", "Zolpidem", "Diphenhydramine", "Valerian"],
                "severity": "mild",
                "category": "sleep",
                "related_symptoms": ["anxiety", "fatigue", "irritability"]
            },
            "allergies": {
                "medicines": ["Cetirizine", "Loratadine", "Diphenhydramine", "Fexofenadine"],
                "severity": "mild",
                "category": "immune",
                "related_symptoms": ["runny_nose", "sneezing", "itchy_eyes"]
            }
        }
        
        # Medicine database with detailed information
        self.medicine_database = {
            "Paracetamol": {
                "generic_name": "Acetaminophen",
                "category": "Analgesic/Antipyretic",
                "dosage": "500-1000mg every 4-6 hours",
                "max_daily": "4000mg",
                "side_effects": ["Liver damage (overdose)", "Nausea"],
                "contraindications": ["Liver disease", "Alcohol dependency"],
                "interactions": ["Warfarin", "Alcohol"],
                "effectiveness_score": 0.85
            },
            "Ibuprofen": {
                "generic_name": "Ibuprofen",
                "category": "NSAID",
                "dosage": "200-400mg every 4-6 hours",
                "max_daily": "1200mg",
                "side_effects": ["Stomach upset", "Kidney problems"],
                "contraindications": ["Kidney disease", "Heart disease"],
                "interactions": ["Blood thinners", "ACE inhibitors"],
                "effectiveness_score": 0.88
            },
            "Dextromethorphan": {
                "generic_name": "Dextromethorphan",
                "category": "Cough suppressant",
                "dosage": "15-30mg every 4-6 hours",
                "max_daily": "120mg",
                "side_effects": ["Drowsiness", "Dizziness"],
                "contraindications": ["MAO inhibitors", "Pregnancy"],
                "interactions": ["SSRIs", "MAOIs"],
                "effectiveness_score": 0.75
            }
        }
    
    def _train_models(self):
        """Train ML models on medical data"""
        try:
            # Prepare training data
            symptoms_list = []
            medicines_list = []
            
            for symptom, data in self.medical_knowledge_base.items():
                for medicine in data["medicines"]:
                    symptoms_list.append(symptom.replace("_", " "))
                    medicines_list.append(medicine)
            
            # Create feature vectors
            if len(symptoms_list) > 0:
                symptom_features = self.symptom_vectorizer.fit_transform(symptoms_list)
                medicine_labels = self.medicine_encoder.fit_transform(medicines_list)
                
                # Train classifier
                X_train, X_test, y_train, y_test = train_test_split(
                    symptom_features, medicine_labels, test_size=0.2, random_state=42
                )
                
                self.symptom_classifier.fit(X_train, y_train)
                self.is_trained = True
                
                logger.info("ML models trained successfully")
            
        except Exception as e:
            logger.error(f"Error training ML models: {str(e)}")
            self.is_trained = False
    
    def analyze_symptoms(self, symptoms_text: str) -> Dict[str, Any]:
        """Analyze symptoms using ML and return recommendations"""
        try:
            # Preprocess symptoms
            processed_symptoms = self._preprocess_symptoms(symptoms_text)
            
            # Extract key symptoms
            detected_symptoms = self._extract_symptoms(processed_symptoms)
            
            # Get ML-based recommendations
            ml_recommendations = self._get_ml_recommendations(processed_symptoms)
            
            # Get rule-based recommendations
            rule_recommendations = self._get_rule_based_recommendations(detected_symptoms)
            
            # Combine and rank recommendations
            combined_recommendations = self._combine_recommendations(
                ml_recommendations, rule_recommendations
            )
            
            # Calculate confidence score
            confidence = self._calculate_confidence(detected_symptoms, combined_recommendations)
            
            return {
                "detected_symptoms": detected_symptoms,
                "recommendations": combined_recommendations[:5],  # Top 5
                "confidence": confidence,
                "severity_assessment": self._assess_severity(detected_symptoms),
                "emergency_flags": self._check_emergency_symptoms(symptoms_text),
                "lifestyle_recommendations": self._get_lifestyle_recommendations(detected_symptoms)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing symptoms: {str(e)}")
            return {
                "error": "Analysis failed",
                "detected_symptoms": [],
                "recommendations": [],
                "confidence": 0.0
            }
    
    def _preprocess_symptoms(self, text: str) -> str:
        """Preprocess symptom text for analysis"""
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^a-zA-Z\s]', ' ', text)
        
        # Replace common variations
        replacements = {
            'tummy': 'stomach',
            'belly': 'stomach',
            'head ache': 'headache',
            'back ache': 'backache',
            'runny nose': 'congestion',
            'stuffy nose': 'congestion',
            'cant sleep': 'insomnia',
            'trouble sleeping': 'insomnia'
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text.strip()
    
    def _extract_symptoms(self, text: str) -> List[str]:
        """Extract symptoms from processed text"""
        detected = []
        
        for symptom in self.medical_knowledge_base.keys():
            symptom_words = symptom.replace("_", " ").split()
            if all(word in text for word in symptom_words):
                detected.append(symptom)
        
        return detected
    
    def _get_ml_recommendations(self, symptoms_text: str) -> List[Dict[str, Any]]:
        """Get recommendations using ML model"""
        if not self.is_trained:
            return []
        
        try:
            # Vectorize input
            symptom_vector = self.symptom_vectorizer.transform([symptoms_text])
            
            # Get predictions with probabilities
            probabilities = self.symptom_classifier.predict_proba(symptom_vector)[0]
            classes = self.symptom_classifier.classes_
            
            # Get top predictions
            top_indices = np.argsort(probabilities)[-5:][::-1]
            
            recommendations = []
            for idx in top_indices:
                if probabilities[idx] > 0.1:  # Minimum confidence threshold
                    medicine = self.medicine_encoder.inverse_transform([classes[idx]])[0]
                    recommendations.append({
                        "medicine": medicine,
                        "confidence": float(probabilities[idx]),
                        "source": "ml_model"
                    })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"ML recommendation error: {str(e)}")
            return []
    
    def _get_rule_based_recommendations(self, symptoms: List[str]) -> List[Dict[str, Any]]:
        """Get recommendations using rule-based system"""
        recommendations = []
        
        for symptom in symptoms:
            if symptom in self.medical_knowledge_base:
                data = self.medical_knowledge_base[symptom]
                for medicine in data["medicines"]:
                    # Calculate rule-based confidence
                    confidence = 0.8 if medicine in self.medicine_database else 0.6
                    
                    recommendations.append({
                        "medicine": medicine,
                        "confidence": confidence,
                        "source": "rule_based",
                        "symptom": symptom,
                        "category": data["category"]
                    })
        
        return recommendations
    
    def _combine_recommendations(self, ml_recs: List[Dict], rule_recs: List[Dict]) -> List[Dict]:
        """Combine ML and rule-based recommendations"""
        combined = {}
        
        # Add ML recommendations
        for rec in ml_recs:
            medicine = rec["medicine"]
            combined[medicine] = {
                "medicine": medicine,
                "ml_confidence": rec["confidence"],
                "rule_confidence": 0.0,
                "combined_confidence": rec["confidence"] * 0.6,  # Weight ML lower
                "sources": ["ml_model"]
            }
        
        # Add rule-based recommendations
        for rec in rule_recs:
            medicine = rec["medicine"]
            if medicine in combined:
                combined[medicine]["rule_confidence"] = rec["confidence"]
                combined[medicine]["combined_confidence"] = (
                    combined[medicine]["ml_confidence"] * 0.4 + 
                    rec["confidence"] * 0.6
                )
                combined[medicine]["sources"].append("rule_based")
            else:
                combined[medicine] = {
                    "medicine": medicine,
                    "ml_confidence": 0.0,
                    "rule_confidence": rec["confidence"],
                    "combined_confidence": rec["confidence"] * 0.8,
                    "sources": ["rule_based"],
                    "category": rec.get("category", "unknown")
                }
        
        # Sort by combined confidence
        sorted_recs = sorted(
            combined.values(), 
            key=lambda x: x["combined_confidence"], 
            reverse=True
        )
        
        # Add detailed information
        for rec in sorted_recs:
            medicine = rec["medicine"]
            if medicine in self.medicine_database:
                rec.update(self.medicine_database[medicine])
        
        return sorted_recs
    
    def _calculate_confidence(self, symptoms: List[str], recommendations: List[Dict]) -> float:
        """Calculate overall confidence in recommendations"""
        if not symptoms or not recommendations:
            return 0.0
        
        # Base confidence on number of symptoms detected
        symptom_confidence = min(len(symptoms) * 0.2, 0.8)
        
        # Average recommendation confidence
        if recommendations:
            avg_rec_confidence = np.mean([r["combined_confidence"] for r in recommendations])
        else:
            avg_rec_confidence = 0.0
        
        return (symptom_confidence + avg_rec_confidence) / 2
    
    def _assess_severity(self, symptoms: List[str]) -> str:
        """Assess severity of symptoms"""
        if not symptoms:
            return "unknown"
        
        severity_scores = []
        for symptom in symptoms:
            if symptom in self.medical_knowledge_base:
                severity = self.medical_knowledge_base[symptom]["severity"]
                if severity == "mild":
                    severity_scores.append(1)
                elif severity == "moderate":
                    severity_scores.append(2)
                elif severity == "severe":
                    severity_scores.append(3)
        
        if not severity_scores:
            return "unknown"
        
        avg_severity = np.mean(severity_scores)
        if avg_severity <= 1.3:
            return "mild"
        elif avg_severity <= 2.3:
            return "moderate"
        else:
            return "severe"
    
    def _check_emergency_symptoms(self, text: str) -> List[str]:
        """Check for emergency symptoms"""
        emergency_keywords = [
            "chest pain", "difficulty breathing", "severe headache",
            "unconscious", "seizure", "severe bleeding", "stroke",
            "heart attack", "can't breathe", "choking"
        ]
        
        text_lower = text.lower()
        detected_emergencies = []
        
        for keyword in emergency_keywords:
            if keyword in text_lower:
                detected_emergencies.append(keyword)
        
        return detected_emergencies
    
    def _get_lifestyle_recommendations(self, symptoms: List[str]) -> List[str]:
        """Get lifestyle recommendations based on symptoms"""
        recommendations = []
        
        lifestyle_map = {
            "headache": ["Stay hydrated", "Get adequate sleep", "Manage stress"],
            "insomnia": ["Maintain sleep schedule", "Avoid caffeine", "Create bedtime routine"],
            "anxiety": ["Practice deep breathing", "Regular exercise", "Limit caffeine"],
            "stomach_pain": ["Eat smaller meals", "Avoid spicy foods", "Stay hydrated"],
            "constipation": ["Increase fiber intake", "Drink more water", "Regular exercise"]
        }
        
        for symptom in symptoms:
            if symptom in lifestyle_map:
                recommendations.extend(lifestyle_map[symptom])
        
        return list(set(recommendations))  # Remove duplicates

# Global instance
ml_recommender = MLMedicineRecommender()
