#!/usr/bin/env python3
"""
Enhanced Medical AI System
Provides comprehensive medical responses using web sources and suggests both allopathic and naturopathic treatments
"""

import asyncio
import aiohttp
import requests
from bs4 import BeautifulSoup
import json
import re
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import time
import hashlib
from urllib.parse import quote_plus, urljoin
import random

logger = logging.getLogger(__name__)

class EnhancedMedicalAI:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Cache for web responses (1 hour TTL)
        self.cache = {}
        self.cache_ttl = 3600  # 1 hour
        
        # Medical information sources
        self.medical_sources = {
            'webmd': 'https://www.webmd.com/search/search_results/default.aspx?query=',
            'mayoclinic': 'https://www.mayoclinic.org/search/search-results?q=',
            'medlineplus': 'https://medlineplus.gov/search/?query=',
            'healthline': 'https://www.healthline.com/search?q1=',
            'drugs_com': 'https://www.drugs.com/search.php?searchterm=',
            'rxlist': 'https://www.rxlist.com/script/main/srchcont_rxlist.asp?src='
        }
        
        # Naturopathic and alternative medicine sources
        self.naturopathic_sources = {
            'naturalnews': 'https://www.naturalnews.com/search.html?q=',
            'mercola': 'https://search.mercola.com/results.aspx?q=',
            'draxe': 'https://draxe.com/?s=',
            'healthyholistic': 'https://www.healthyholisticliving.com/?s=',
            'herbwisdom': 'https://www.herbwisdom.com/search.html?q='
        }
        
        # Common allopathic treatments database
        self.allopathic_treatments = {
            'pain': ['Ibuprofen', 'Acetaminophen', 'Aspirin', 'Naproxen', 'Diclofenac'],
            'fever': ['Acetaminophen', 'Ibuprofen', 'Aspirin'],
            'headache': ['Acetaminophen', 'Ibuprofen', 'Sumatriptan', 'Aspirin'],
            'cold': ['Decongestants', 'Antihistamines', 'Cough suppressants', 'Expectorants'],
            'flu': ['Oseltamivir (Tamiflu)', 'Zanamivir (Relenza)', 'Acetaminophen', 'Ibuprofen'],
            'allergy': ['Antihistamines', 'Corticosteroids', 'Decongestants', 'Epinephrine'],
            'infection': ['Antibiotics', 'Antifungals', 'Antivirals'],
            'inflammation': ['NSAIDs', 'Corticosteroids', 'DMARDs'],
            'anxiety': ['Benzodiazepines', 'SSRIs', 'SNRIs', 'Beta-blockers'],
            'depression': ['SSRIs', 'SNRIs', 'Tricyclic antidepressants', 'MAOIs'],
            'hypertension': ['ACE inhibitors', 'ARBs', 'Diuretics', 'Beta-blockers', 'Calcium channel blockers'],
            'diabetes': ['Metformin', 'Insulin', 'Sulfonylureas', 'DPP-4 inhibitors'],
            'asthma': ['Bronchodilators', 'Corticosteroids', 'Leukotriene modifiers'],
            'arthritis': ['NSAIDs', 'DMARDs', 'Biologics', 'Corticosteroids']
        }
        
        # Common naturopathic treatments database
        self.naturopathic_treatments = {
            'pain': ['Turmeric', 'Ginger', 'Willow bark', 'Capsaicin', 'Arnica', 'Boswellia'],
            'fever': ['Elderberry', 'Echinacea', 'Willow bark', 'Ginger tea', 'Cold compress'],
            'headache': ['Peppermint oil', 'Lavender oil', 'Feverfew', 'Butterbur', 'Magnesium'],
            'cold': ['Echinacea', 'Elderberry', 'Zinc', 'Vitamin C', 'Garlic', 'Honey'],
            'flu': ['Elderberry', 'Echinacea', 'Oscillococcinum', 'Vitamin D', 'Zinc'],
            'allergy': ['Quercetin', 'Butterbur', 'Stinging nettle', 'Local honey', 'Vitamin C'],
            'infection': ['Garlic', 'Oregano oil', 'Tea tree oil', 'Echinacea', 'Goldenseal'],
            'inflammation': ['Turmeric', 'Ginger', 'Boswellia', 'Omega-3 fatty acids', 'Green tea'],
            'anxiety': ['Valerian root', 'Passionflower', 'Chamomile', 'Lavender', 'Ashwagandha'],
            'depression': ['St. John\'s wort', 'SAM-e', 'Omega-3 fatty acids', 'Rhodiola', 'Saffron'],
            'hypertension': ['Hawthorn', 'Garlic', 'Hibiscus tea', 'Coenzyme Q10', 'Magnesium'],
            'diabetes': ['Cinnamon', 'Chromium', 'Alpha-lipoic acid', 'Bitter melon', 'Gymnema'],
            'asthma': ['Butterbur', 'Quercetin', 'Magnesium', 'Vitamin D', 'Boswellia'],
            'arthritis': ['Turmeric', 'Ginger', 'Boswellia', 'Glucosamine', 'Chondroitin', 'MSM']
        }
        
        # Lifestyle recommendations
        self.lifestyle_recommendations = {
            'general': [
                'Maintain a balanced diet rich in fruits and vegetables',
                'Exercise regularly (at least 30 minutes daily)',
                'Get adequate sleep (7-9 hours per night)',
                'Stay hydrated (8-10 glasses of water daily)',
                'Manage stress through meditation or relaxation techniques',
                'Avoid smoking and limit alcohol consumption'
            ],
            'pain': [
                'Apply heat or cold therapy as appropriate',
                'Practice gentle stretching and yoga',
                'Maintain good posture',
                'Use ergonomic furniture and tools'
            ],
            'mental_health': [
                'Practice mindfulness and meditation',
                'Maintain social connections',
                'Engage in regular physical activity',
                'Establish a consistent sleep schedule',
                'Limit caffeine and alcohol intake'
            ]
        }

    def _get_cache_key(self, query: str, source: str) -> str:
        """Generate cache key for query and source"""
        return hashlib.md5(f"{query}_{source}".encode()).hexdigest()

    def _is_cache_valid(self, timestamp: float) -> bool:
        """Check if cache entry is still valid"""
        return time.time() - timestamp < self.cache_ttl

    def _extract_medical_info(self, html_content: str, source: str) -> Dict[str, Any]:
        """Extract medical information from HTML content"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract text content
            text = soup.get_text()
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            # Extract relevant medical information
            info = {
                'source': source,
                'content': text[:2000],  # Limit content length
                'timestamp': time.time()
            }
            
            # Try to extract specific medical information
            if 'symptoms' in text.lower():
                symptoms_match = re.search(r'symptoms?[:\s]+(.*?)(?:\.|treatment|causes)', text.lower())
                if symptoms_match:
                    info['symptoms'] = symptoms_match.group(1)[:500]
            
            if 'treatment' in text.lower():
                treatment_match = re.search(r'treatment[:\s]+(.*?)(?:\.|prevention|symptoms)', text.lower())
                if treatment_match:
                    info['treatment'] = treatment_match.group(1)[:500]
            
            if 'causes' in text.lower():
                causes_match = re.search(r'causes?[:\s]+(.*?)(?:\.|symptoms|treatment)', text.lower())
                if causes_match:
                    info['causes'] = causes_match.group(1)[:500]
            
            return info
            
        except Exception as e:
            logger.error(f"Error extracting medical info from {source}: {e}")
            return {'source': source, 'error': str(e), 'timestamp': time.time()}

    def search_medical_sources(self, query: str, max_sources: int = 3) -> List[Dict[str, Any]]:
        """Search medical sources for information"""
        results = []
        sources_used = 0
        
        # Combine allopathic and naturopathic sources
        all_sources = {**self.medical_sources, **self.naturopathic_sources}
        
        for source_name, base_url in all_sources.items():
            if sources_used >= max_sources:
                break
                
            try:
                cache_key = self._get_cache_key(query, source_name)
                
                # Check cache first
                if cache_key in self.cache:
                    cached_data = self.cache[cache_key]
                    if self._is_cache_valid(cached_data['timestamp']):
                        results.append(cached_data)
                        sources_used += 1
                        continue
                
                # Search the source
                search_url = base_url + quote_plus(query)
                
                response = self.session.get(search_url, timeout=10)
                if response.status_code == 200:
                    info = self._extract_medical_info(response.text, source_name)
                    
                    # Cache the result
                    self.cache[cache_key] = info
                    results.append(info)
                    sources_used += 1
                
                # Add delay to be respectful to servers
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error searching {source_name}: {e}")
                continue
        
        return results

    def get_treatment_recommendations(self, condition: str, symptoms: List[str]) -> Dict[str, Any]:
        """Get both allopathic and naturopathic treatment recommendations"""
        condition_lower = condition.lower()
        
        # Find matching treatments
        allopathic_matches = []
        naturopathic_matches = []
        
        # Check for direct condition matches
        for key, treatments in self.allopathic_treatments.items():
            if key in condition_lower or any(symptom.lower() in key for symptom in symptoms):
                allopathic_matches.extend(treatments)
        
        for key, treatments in self.naturopathic_treatments.items():
            if key in condition_lower or any(symptom.lower() in key for symptom in symptoms):
                naturopathic_matches.extend(treatments)
        
        # Remove duplicates while preserving order
        allopathic_matches = list(dict.fromkeys(allopathic_matches))
        naturopathic_matches = list(dict.fromkeys(naturopathic_matches))
        
        # Get lifestyle recommendations
        lifestyle = self.lifestyle_recommendations.get('general', [])
        if 'pain' in condition_lower:
            lifestyle.extend(self.lifestyle_recommendations.get('pain', []))
        if any(term in condition_lower for term in ['anxiety', 'depression', 'stress']):
            lifestyle.extend(self.lifestyle_recommendations.get('mental_health', []))
        
        return {
            'allopathic_treatments': allopathic_matches[:10],  # Limit to top 10
            'naturopathic_treatments': naturopathic_matches[:10],
            'lifestyle_recommendations': lifestyle[:8],
            'disclaimer': 'This information is for educational purposes only. Always consult with a healthcare professional before starting any treatment.'
        }

    def analyze_medical_query(self, query: str, include_web_search: bool = True) -> Dict[str, Any]:
        """Comprehensive medical query analysis"""
        try:
            # Extract key medical terms
            medical_keywords = self._extract_medical_keywords(query)
            
            # Get treatment recommendations
            treatments = self.get_treatment_recommendations(query, medical_keywords)
            
            # Search web sources if requested
            web_results = []
            if include_web_search:
                web_results = self.search_medical_sources(query, max_sources=3)
            
            # Generate comprehensive response
            response = {
                'query': query,
                'medical_keywords': medical_keywords,
                'allopathic_treatments': treatments['allopathic_treatments'],
                'naturopathic_treatments': treatments['naturopathic_treatments'],
                'lifestyle_recommendations': treatments['lifestyle_recommendations'],
                'web_sources': web_results,
                'emergency_warning': self._check_emergency_symptoms(query),
                'disclaimer': treatments['disclaimer'],
                'timestamp': datetime.now().isoformat(),
                'confidence_score': self._calculate_confidence(medical_keywords, treatments)
            }
            
            return response
            
        except Exception as e:
            logger.error(f"Error analyzing medical query: {e}")
            return {
                'error': 'Failed to analyze medical query',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _extract_medical_keywords(self, text: str) -> List[str]:
        """Extract medical keywords from text"""
        medical_terms = [
            'pain', 'fever', 'headache', 'nausea', 'vomiting', 'diarrhea', 'constipation',
            'cough', 'cold', 'flu', 'infection', 'inflammation', 'allergy', 'asthma',
            'diabetes', 'hypertension', 'arthritis', 'anxiety', 'depression', 'stress',
            'fatigue', 'dizziness', 'shortness of breath', 'chest pain', 'abdominal pain',
            'back pain', 'joint pain', 'muscle pain', 'rash', 'swelling', 'bleeding'
        ]
        
        text_lower = text.lower()
        found_terms = [term for term in medical_terms if term in text_lower]
        
        return found_terms

    def _check_emergency_symptoms(self, query: str) -> Optional[str]:
        """Check for emergency symptoms that require immediate medical attention"""
        emergency_keywords = [
            'chest pain', 'heart attack', 'stroke', 'difficulty breathing',
            'severe bleeding', 'unconscious', 'seizure', 'severe allergic reaction',
            'poisoning', 'overdose', 'severe burns', 'broken bone'
        ]
        
        query_lower = query.lower()
        for keyword in emergency_keywords:
            if keyword in query_lower:
                return f"⚠️ EMERGENCY: {keyword.title()} detected. Seek immediate medical attention or call emergency services!"
        
        return None

    def _calculate_confidence(self, keywords: List[str], treatments: Dict[str, Any]) -> float:
        """Calculate confidence score for the medical analysis"""
        base_score = 0.5
        
        # Increase confidence based on number of matched keywords
        keyword_score = min(len(keywords) * 0.1, 0.3)
        
        # Increase confidence based on available treatments
        treatment_score = 0
        if treatments['allopathic_treatments']:
            treatment_score += 0.1
        if treatments['naturopathic_treatments']:
            treatment_score += 0.1
        
        total_score = base_score + keyword_score + treatment_score
        return min(total_score, 1.0)

# Global instance
enhanced_medical_ai = EnhancedMedicalAI()
