"""
Advanced Symptom Recognizer using NLP and Machine Learning
Recognizes symptoms from natural language with high accuracy
"""

import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from typing import Dict, List, Tuple, Any
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)

# Try to import spaCy, but make it optional
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    spacy = None

class AdvancedSymptomRecognizer:
    def __init__(self):
        self.symptom_patterns = {}
        self.symptom_synonyms = {}
        self.body_parts = {}
        self.severity_indicators = {}
        self.temporal_indicators = {}
        self.vectorizer = TfidfVectorizer(max_features=1000, ngram_range=(1, 3))
        
        # Try to load spaCy model
        if SPACY_AVAILABLE:
            try:
                self.nlp = spacy.load("en_core_web_sm")
                self.spacy_available = True
            except OSError:
                logger.warning("spaCy model not available, using basic NLP")
                self.nlp = None
                self.spacy_available = False
        else:
            logger.warning("spaCy not installed, using basic NLP only")
            self.nlp = None
            self.spacy_available = False
        
        self._initialize_medical_knowledge()
        self._train_vectorizer()
    
    def _initialize_medical_knowledge(self):
        """Initialize comprehensive medical knowledge base"""
        
        # Symptom patterns with variations
        self.symptom_patterns = {
            "headache": [
                r"\b(head\s*ache|headache|migraine|head\s*pain|cranial\s*pain)\b",
                r"\b(my\s*head\s*(hurts|aches|is\s*paining))\b",
                r"\b(pain\s*in\s*(my\s*)?head)\b"
            ],
            "fever": [
                r"\b(fever|temperature|hot|burning\s*up|feverish)\b",
                r"\b(high\s*temperature|elevated\s*temperature)\b",
                r"\b(feeling\s*(hot|warm|feverish))\b"
            ],
            "cough": [
                r"\b(cough|coughing|hacking|whooping)\b",
                r"\b(persistent\s*cough|dry\s*cough|wet\s*cough)\b",
                r"\b(can't\s*stop\s*coughing)\b"
            ],
            "sore_throat": [
                r"\b(sore\s*throat|throat\s*pain|scratchy\s*throat)\b",
                r"\b(throat\s*(hurts|aches|is\s*sore))\b",
                r"\b(pain\s*when\s*swallowing)\b"
            ],
            "nausea": [
                r"\b(nausea|nauseous|queasy|sick\s*to\s*stomach)\b",
                r"\b(feeling\s*(sick|nauseous|queasy))\b",
                r"\b(want\s*to\s*(vomit|throw\s*up))\b"
            ],
            "vomiting": [
                r"\b(vomit|vomiting|throwing\s*up|puking)\b",
                r"\b(can't\s*keep\s*food\s*down)\b"
            ],
            "diarrhea": [
                r"\b(diarrhea|loose\s*stools|watery\s*stools)\b",
                r"\b(frequent\s*bowel\s*movements)\b"
            ],
            "constipation": [
                r"\b(constipation|constipated|can't\s*poop)\b",
                r"\b(hard\s*to\s*pass\s*stool)\b"
            ],
            "stomach_pain": [
                r"\b(stomach\s*(ache|pain)|belly\s*(ache|pain)|abdominal\s*pain)\b",
                r"\b(tummy\s*(ache|pain|hurts))\b",
                r"\b(pain\s*in\s*(my\s*)?(stomach|belly|abdomen))\b"
            ],
            "back_pain": [
                r"\b(back\s*(ache|pain)|lower\s*back\s*pain)\b",
                r"\b(my\s*back\s*(hurts|aches))\b",
                r"\b(pain\s*in\s*(my\s*)?back)\b"
            ],
            "chest_pain": [
                r"\b(chest\s*pain|chest\s*ache|heart\s*pain)\b",
                r"\b(pain\s*in\s*(my\s*)?chest)\b",
                r"\b(tight\s*chest|chest\s*tightness)\b"
            ],
            "shortness_of_breath": [
                r"\b(short\s*of\s*breath|shortness\s*of\s*breath|can't\s*breathe)\b",
                r"\b(difficulty\s*breathing|hard\s*to\s*breathe)\b",
                r"\b(breathless|winded)\b"
            ],
            "dizziness": [
                r"\b(dizzy|dizziness|lightheaded|light\s*headed)\b",
                r"\b(feeling\s*(dizzy|faint|woozy))\b",
                r"\b(room\s*spinning|vertigo)\b"
            ],
            "fatigue": [
                r"\b(tired|fatigue|exhausted|worn\s*out)\b",
                r"\b(feeling\s*(tired|exhausted|drained))\b",
                r"\b(no\s*energy|low\s*energy)\b"
            ],
            "insomnia": [
                r"\b(can't\s*sleep|insomnia|sleepless)\b",
                r"\b(trouble\s*sleeping|difficulty\s*sleeping)\b",
                r"\b(unable\s*to\s*sleep)\b"
            ],
            "anxiety": [
                r"\b(anxiety|anxious|worried|nervous)\b",
                r"\b(feeling\s*(anxious|worried|nervous))\b",
                r"\b(panic|panicking)\b"
            ],
            "depression": [
                r"\b(depression|depressed|sad|down)\b",
                r"\b(feeling\s*(depressed|sad|down|low))\b"
            ],
            "rash": [
                r"\b(rash|skin\s*irritation|red\s*spots)\b",
                r"\b(itchy\s*skin|skin\s*redness)\b"
            ],
            "joint_pain": [
                r"\b(joint\s*pain|arthritis|stiff\s*joints)\b",
                r"\b(knee\s*pain|elbow\s*pain|wrist\s*pain)\b"
            ]
        }
        
        # Severity indicators
        self.severity_indicators = {
            "mild": ["slight", "little", "minor", "mild", "barely"],
            "moderate": ["moderate", "noticeable", "uncomfortable", "bothering"],
            "severe": ["severe", "intense", "excruciating", "unbearable", "terrible", "awful", "horrible"],
            "emergency": ["can't breathe", "chest pain", "severe bleeding", "unconscious", "seizure"]
        }
        
        # Temporal indicators
        self.temporal_indicators = {
            "acute": ["sudden", "suddenly", "just started", "came on quickly"],
            "chronic": ["for weeks", "for months", "ongoing", "persistent", "chronic"],
            "intermittent": ["comes and goes", "on and off", "sometimes", "occasionally"]
        }
        
        # Body parts mapping
        self.body_parts = {
            "head": ["head", "skull", "cranium"],
            "throat": ["throat", "neck"],
            "chest": ["chest", "breast", "thorax"],
            "stomach": ["stomach", "belly", "tummy", "abdomen"],
            "back": ["back", "spine"],
            "arms": ["arm", "shoulder", "elbow", "wrist", "hand"],
            "legs": ["leg", "thigh", "knee", "ankle", "foot"],
            "joints": ["joint", "joints", "knees", "elbows", "wrists"]
        }
    
    def _train_vectorizer(self):
        """Train vectorizer on symptom descriptions"""
        symptom_texts = []
        for symptom, patterns in self.symptom_patterns.items():
            for pattern in patterns:
                # Convert regex to readable text
                text = re.sub(r'\\b|\(|\)|\||\?|\*|\+|\[|\]', ' ', pattern)
                text = re.sub(r'\s+', ' ', text).strip()
                symptom_texts.append(text)
        
        if symptom_texts:
            self.vectorizer.fit(symptom_texts)
    
    def recognize_symptoms(self, text: str) -> Dict[str, Any]:
        """Recognize symptoms from natural language text"""
        try:
            # Preprocess text
            processed_text = self._preprocess_text(text)
            
            # Extract symptoms using multiple methods
            regex_symptoms = self._extract_symptoms_regex(processed_text)
            nlp_symptoms = self._extract_symptoms_nlp(processed_text)
            similarity_symptoms = self._extract_symptoms_similarity(processed_text)
            
            # Combine and score symptoms
            all_symptoms = self._combine_symptom_results(
                regex_symptoms, nlp_symptoms, similarity_symptoms
            )
            
            # Extract additional information
            severity = self._extract_severity(processed_text)
            temporal = self._extract_temporal_info(processed_text)
            body_parts = self._extract_body_parts(processed_text)
            
            # Calculate confidence scores
            for symptom in all_symptoms:
                symptom["confidence"] = self._calculate_confidence(
                    symptom, processed_text
                )
            
            # Sort by confidence
            all_symptoms.sort(key=lambda x: x["confidence"], reverse=True)
            
            return {
                "symptoms": all_symptoms[:10],  # Top 10 symptoms
                "severity": severity,
                "temporal_pattern": temporal,
                "affected_body_parts": body_parts,
                "emergency_flags": self._check_emergency_symptoms(processed_text),
                "confidence_score": self._calculate_overall_confidence(all_symptoms),
                "processed_text": processed_text
            }
            
        except Exception as e:
            logger.error(f"Error recognizing symptoms: {str(e)}")
            return {
                "symptoms": [],
                "error": str(e),
                "confidence_score": 0.0
            }
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess input text"""
        # Convert to lowercase
        text = text.lower()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Handle common contractions
        contractions = {
            "can't": "cannot",
            "won't": "will not",
            "don't": "do not",
            "i'm": "i am",
            "it's": "it is"
        }
        
        for contraction, expansion in contractions.items():
            text = text.replace(contraction, expansion)
        
        return text
    
    def _extract_symptoms_regex(self, text: str) -> List[Dict[str, Any]]:
        """Extract symptoms using regex patterns"""
        found_symptoms = []
        
        for symptom, patterns in self.symptom_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    found_symptoms.append({
                        "name": symptom,
                        "matched_text": match.group(),
                        "method": "regex",
                        "position": match.span(),
                        "base_confidence": 0.8
                    })
        
        return found_symptoms
    
    def _extract_symptoms_nlp(self, text: str) -> List[Dict[str, Any]]:
        """Extract symptoms using NLP (if spaCy is available)"""
        if not self.spacy_available:
            return []
        
        found_symptoms = []
        doc = self.nlp(text)
        
        # Look for medical entities and noun phrases
        for ent in doc.ents:
            if ent.label_ in ["DISEASE", "SYMPTOM"]:
                # Map to known symptoms
                mapped_symptom = self._map_to_known_symptom(ent.text)
                if mapped_symptom:
                    found_symptoms.append({
                        "name": mapped_symptom,
                        "matched_text": ent.text,
                        "method": "nlp_entity",
                        "base_confidence": 0.7
                    })
        
        # Look for noun phrases that might be symptoms
        for chunk in doc.noun_chunks:
            mapped_symptom = self._map_to_known_symptom(chunk.text)
            if mapped_symptom:
                found_symptoms.append({
                    "name": mapped_symptom,
                    "matched_text": chunk.text,
                    "method": "nlp_chunk",
                    "base_confidence": 0.6
                })
        
        return found_symptoms
    
    def _extract_symptoms_similarity(self, text: str) -> List[Dict[str, Any]]:
        """Extract symptoms using similarity matching"""
        found_symptoms = []
        
        try:
            # Vectorize input text
            text_vector = self.vectorizer.transform([text])
            
            # Compare with known symptom patterns
            symptom_vectors = []
            symptom_names = []
            
            for symptom, patterns in self.symptom_patterns.items():
                for pattern in patterns:
                    # Convert pattern to text
                    pattern_text = re.sub(r'\\b|\(|\)|\||\?|\*|\+|\[|\]', ' ', pattern)
                    pattern_text = re.sub(r'\s+', ' ', pattern_text).strip()
                    
                    try:
                        pattern_vector = self.vectorizer.transform([pattern_text])
                        symptom_vectors.append(pattern_vector)
                        symptom_names.append(symptom)
                    except:
                        continue
            
            if symptom_vectors:
                # Calculate similarities
                for i, symptom_vector in enumerate(symptom_vectors):
                    similarity = cosine_similarity(text_vector, symptom_vector)[0][0]
                    
                    if similarity > 0.3:  # Threshold for similarity
                        found_symptoms.append({
                            "name": symptom_names[i],
                            "matched_text": "similarity_match",
                            "method": "similarity",
                            "similarity_score": float(similarity),
                            "base_confidence": float(similarity * 0.8)
                        })
        
        except Exception as e:
            logger.error(f"Similarity extraction error: {str(e)}")
        
        return found_symptoms
    
    def _map_to_known_symptom(self, text: str) -> str:
        """Map text to known symptom"""
        text_lower = text.lower()
        
        # Direct mapping
        for symptom in self.symptom_patterns.keys():
            if symptom.replace("_", " ") in text_lower:
                return symptom
        
        # Fuzzy mapping
        symptom_keywords = {
            "headache": ["head", "migraine", "cranial"],
            "fever": ["temperature", "hot", "feverish"],
            "cough": ["coughing", "hacking"],
            "nausea": ["sick", "queasy"],
            "stomach_pain": ["belly", "tummy", "abdominal"],
            "back_pain": ["spine", "lumbar"],
            "fatigue": ["tired", "exhausted", "energy"]
        }
        
        for symptom, keywords in symptom_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                return symptom
        
        return None
    
    def _combine_symptom_results(self, *symptom_lists) -> List[Dict[str, Any]]:
        """Combine symptom results from different methods"""
        combined = {}
        
        for symptom_list in symptom_lists:
            for symptom in symptom_list:
                name = symptom["name"]
                if name in combined:
                    # Combine confidence scores
                    combined[name]["base_confidence"] = max(
                        combined[name]["base_confidence"],
                        symptom["base_confidence"]
                    )
                    combined[name]["methods"].append(symptom["method"])
                else:
                    combined[name] = symptom.copy()
                    combined[name]["methods"] = [symptom["method"]]
        
        return list(combined.values())
    
    def _extract_severity(self, text: str) -> str:
        """Extract severity indicators from text"""
        for severity, indicators in self.severity_indicators.items():
            if any(indicator in text for indicator in indicators):
                return severity
        return "unknown"
    
    def _extract_temporal_info(self, text: str) -> str:
        """Extract temporal information from text"""
        for temporal, indicators in self.temporal_indicators.items():
            if any(indicator in text for indicator in indicators):
                return temporal
        return "unknown"
    
    def _extract_body_parts(self, text: str) -> List[str]:
        """Extract mentioned body parts"""
        found_parts = []
        for part, synonyms in self.body_parts.items():
            if any(synonym in text for synonym in synonyms):
                found_parts.append(part)
        return found_parts
    
    def _check_emergency_symptoms(self, text: str) -> List[str]:
        """Check for emergency symptoms"""
        emergency_patterns = [
            "chest pain", "can't breathe", "difficulty breathing",
            "severe bleeding", "unconscious", "seizure", "stroke",
            "heart attack", "severe headache", "high fever"
        ]
        
        found_emergencies = []
        for pattern in emergency_patterns:
            if pattern in text:
                found_emergencies.append(pattern)
        
        return found_emergencies
    
    def _calculate_confidence(self, symptom: Dict[str, Any], text: str) -> float:
        """Calculate confidence score for a symptom"""
        base_confidence = symptom.get("base_confidence", 0.5)
        
        # Boost confidence based on multiple detection methods
        method_boost = len(symptom.get("methods", [])) * 0.1
        
        # Boost confidence if severity indicators are present
        severity_boost = 0.1 if self._extract_severity(text) != "unknown" else 0
        
        # Boost confidence if body parts are mentioned
        body_parts_boost = 0.1 if self._extract_body_parts(text) else 0
        
        final_confidence = min(
            base_confidence + method_boost + severity_boost + body_parts_boost,
            1.0
        )
        
        return final_confidence
    
    def _calculate_overall_confidence(self, symptoms: List[Dict[str, Any]]) -> float:
        """Calculate overall confidence in symptom recognition"""
        if not symptoms:
            return 0.0
        
        # Average of top 3 symptom confidences
        top_confidences = [s["confidence"] for s in symptoms[:3]]
        return np.mean(top_confidences) if top_confidences else 0.0

# Global instance
symptom_recognizer = AdvancedSymptomRecognizer()
