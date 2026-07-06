#!/usr/bin/env python3
"""
Advanced Medical Web Scraper
Real-time medical information gathering from multiple sources
"""

import asyncio
import aiohttp
import requests
from bs4 import BeautifulSoup
import json
import re
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import time
from urllib.parse import quote_plus, urljoin
import random
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

class MedicalWebScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Medical information sources with specific endpoints
        self.medical_apis = {
            'drugs_com_api': {
                'base_url': 'https://www.drugs.com/search.php',
                'params': {'searchterm': ''},
                'parser': self._parse_drugs_com
            },
            'webmd_api': {
                'base_url': 'https://www.webmd.com/search/search_results/default.aspx',
                'params': {'query': ''},
                'parser': self._parse_webmd
            },
            'healthline_api': {
                'base_url': 'https://www.healthline.com/search',
                'params': {'q1': ''},
                'parser': self._parse_healthline
            }
        }
        
        # Alternative medicine sources
        self.alternative_sources = {
            'naturalnews': {
                'base_url': 'https://www.naturalnews.com/search.html',
                'params': {'q': ''},
                'parser': self._parse_natural_news
            },
            'draxe': {
                'base_url': 'https://draxe.com/',
                'params': {'s': ''},
                'parser': self._parse_draxe
            }
        }
        
        # Medical chatbot APIs (simulated)
        self.chatbot_apis = {
            'symptom_checker': self._simulate_symptom_checker,
            'drug_interaction': self._simulate_drug_interaction_checker,
            'dosage_calculator': self._simulate_dosage_calculator
        }

    def _parse_drugs_com(self, html_content: str) -> Dict[str, Any]:
        """Parse Drugs.com search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extract drug information
            drug_info = {
                'source': 'Drugs.com',
                'medications': [],
                'interactions': [],
                'side_effects': []
            }
            
            # Look for drug entries
            drug_entries = soup.find_all('div', class_=['drug-item', 'search-result'])
            for entry in drug_entries[:5]:  # Limit to 5 results
                drug_name = entry.find(['h3', 'h4', 'a'])
                if drug_name:
                    drug_info['medications'].append({
                        'name': drug_name.get_text().strip(),
                        'description': entry.get_text()[:200]
                    })
            
            # Extract side effects if mentioned
            side_effect_text = soup.get_text().lower()
            if 'side effects' in side_effect_text:
                side_effects_match = re.search(r'side effects?[:\s]+(.*?)(?:\.|common|rare)', side_effect_text)
                if side_effects_match:
                    drug_info['side_effects'] = [side_effects_match.group(1)[:300]]
            
            return drug_info
            
        except Exception as e:
            logger.error(f"Error parsing Drugs.com: {e}")
            return {'source': 'Drugs.com', 'error': str(e)}

    def _parse_webmd(self, html_content: str) -> Dict[str, Any]:
        """Parse WebMD search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            webmd_info = {
                'source': 'WebMD',
                'conditions': [],
                'symptoms': [],
                'treatments': []
            }
            
            # Extract condition information
            condition_entries = soup.find_all(['div', 'article'], class_=['search-result', 'condition'])
            for entry in condition_entries[:3]:
                title = entry.find(['h2', 'h3', 'a'])
                if title:
                    webmd_info['conditions'].append({
                        'title': title.get_text().strip(),
                        'description': entry.get_text()[:300]
                    })
            
            # Extract symptoms and treatments from text
            full_text = soup.get_text().lower()
            
            # Look for symptoms
            symptoms_match = re.search(r'symptoms?[:\s]+(.*?)(?:\.|treatment|causes)', full_text)
            if symptoms_match:
                webmd_info['symptoms'] = [symptoms_match.group(1)[:200]]
            
            # Look for treatments
            treatment_match = re.search(r'treatment[:\s]+(.*?)(?:\.|prevention|symptoms)', full_text)
            if treatment_match:
                webmd_info['treatments'] = [treatment_match.group(1)[:200]]
            
            return webmd_info
            
        except Exception as e:
            logger.error(f"Error parsing WebMD: {e}")
            return {'source': 'WebMD', 'error': str(e)}

    def _parse_healthline(self, html_content: str) -> Dict[str, Any]:
        """Parse Healthline search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            healthline_info = {
                'source': 'Healthline',
                'articles': [],
                'health_tips': [],
                'medical_advice': []
            }
            
            # Extract article information
            articles = soup.find_all(['article', 'div'], class_=['search-result', 'article'])
            for article in articles[:3]:
                title = article.find(['h2', 'h3', 'a'])
                if title:
                    healthline_info['articles'].append({
                        'title': title.get_text().strip(),
                        'content': article.get_text()[:250]
                    })
            
            # Extract health tips
            full_text = soup.get_text()
            if 'tip' in full_text.lower() or 'advice' in full_text.lower():
                tips_match = re.search(r'(?:tip|advice)[:\s]+(.*?)(?:\.|however|but)', full_text.lower())
                if tips_match:
                    healthline_info['health_tips'] = [tips_match.group(1)[:200]]
            
            return healthline_info
            
        except Exception as e:
            logger.error(f"Error parsing Healthline: {e}")
            return {'source': 'Healthline', 'error': str(e)}

    def _parse_natural_news(self, html_content: str) -> Dict[str, Any]:
        """Parse Natural News search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            natural_info = {
                'source': 'Natural News',
                'natural_remedies': [],
                'alternative_treatments': [],
                'herbal_solutions': []
            }
            
            # Extract natural remedy information
            articles = soup.find_all(['div', 'article'], class_=['article', 'search-result'])
            for article in articles[:3]:
                title = article.find(['h2', 'h3', 'a'])
                if title and any(word in title.get_text().lower() for word in ['natural', 'herbal', 'remedy', 'alternative']):
                    natural_info['natural_remedies'].append({
                        'title': title.get_text().strip(),
                        'description': article.get_text()[:200]
                    })
            
            return natural_info
            
        except Exception as e:
            logger.error(f"Error parsing Natural News: {e}")
            return {'source': 'Natural News', 'error': str(e)}

    def _parse_draxe(self, html_content: str) -> Dict[str, Any]:
        """Parse Dr. Axe search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            draxe_info = {
                'source': 'Dr. Axe',
                'natural_treatments': [],
                'nutritional_advice': [],
                'lifestyle_tips': []
            }
            
            # Extract natural treatment information
            articles = soup.find_all(['article', 'div'], class_=['post', 'article'])
            for article in articles[:3]:
                title = article.find(['h1', 'h2', 'h3'])
                if title:
                    draxe_info['natural_treatments'].append({
                        'title': title.get_text().strip(),
                        'content': article.get_text()[:250]
                    })
            
            return draxe_info
            
        except Exception as e:
            logger.error(f"Error parsing Dr. Axe: {e}")
            return {'source': 'Dr. Axe', 'error': str(e)}

    def _simulate_symptom_checker(self, query: str) -> Dict[str, Any]:
        """Simulate a symptom checker chatbot response"""
        symptoms = ['fever', 'headache', 'nausea', 'fatigue', 'cough', 'pain']
        detected_symptoms = [s for s in symptoms if s in query.lower()]
        
        return {
            'chatbot': 'Symptom Checker AI',
            'detected_symptoms': detected_symptoms,
            'possible_conditions': [
                'Common cold', 'Flu', 'Viral infection', 'Stress-related symptoms'
            ][:len(detected_symptoms) + 1],
            'urgency_level': 'Low' if len(detected_symptoms) <= 2 else 'Medium',
            'recommendation': 'Monitor symptoms and consult healthcare provider if they persist or worsen.'
        }

    def _simulate_drug_interaction_checker(self, query: str) -> Dict[str, Any]:
        """Simulate a drug interaction checker"""
        common_drugs = ['aspirin', 'ibuprofen', 'acetaminophen', 'warfarin', 'metformin']
        mentioned_drugs = [drug for drug in common_drugs if drug in query.lower()]
        
        return {
            'chatbot': 'Drug Interaction Checker',
            'mentioned_medications': mentioned_drugs,
            'interactions_found': len(mentioned_drugs) > 1,
            'interaction_level': 'Moderate' if len(mentioned_drugs) > 1 else 'None detected',
            'advice': 'Always consult your pharmacist or doctor before combining medications.'
        }

    def _simulate_dosage_calculator(self, query: str) -> Dict[str, Any]:
        """Simulate a dosage calculator"""
        return {
            'chatbot': 'Dosage Calculator',
            'medication': 'Generic medication',
            'recommended_dosage': 'Follow package instructions or doctor\'s prescription',
            'frequency': 'As directed by healthcare provider',
            'warning': 'Never exceed recommended dosage. Consult healthcare provider for personalized dosing.'
        }

    def scrape_medical_source(self, source_name: str, query: str) -> Dict[str, Any]:
        """Scrape a single medical source"""
        try:
            if source_name in self.medical_apis:
                source_config = self.medical_apis[source_name]
            elif source_name in self.alternative_sources:
                source_config = self.alternative_sources[source_name]
            else:
                return {'error': f'Unknown source: {source_name}'}
            
            # Prepare request
            params = source_config['params'].copy()
            param_key = list(params.keys())[0]
            params[param_key] = query
            
            # Make request
            response = self.session.get(
                source_config['base_url'],
                params=params,
                timeout=10
            )
            
            if response.status_code == 200:
                # Parse response
                parsed_data = source_config['parser'](response.text)
                parsed_data['timestamp'] = datetime.now().isoformat()
                parsed_data['query'] = query
                return parsed_data
            else:
                return {
                    'source': source_name,
                    'error': f'HTTP {response.status_code}',
                    'timestamp': datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error scraping {source_name}: {e}")
            return {
                'source': source_name,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def query_chatbots(self, query: str) -> List[Dict[str, Any]]:
        """Query simulated medical chatbots"""
        chatbot_responses = []
        
        for chatbot_name, chatbot_func in self.chatbot_apis.items():
            try:
                response = chatbot_func(query)
                response['timestamp'] = datetime.now().isoformat()
                response['query'] = query
                chatbot_responses.append(response)
            except Exception as e:
                logger.error(f"Error querying {chatbot_name}: {e}")
                chatbot_responses.append({
                    'chatbot': chatbot_name,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
        
        return chatbot_responses

    def comprehensive_medical_search(self, query: str, max_sources: int = 5) -> Dict[str, Any]:
        """Perform comprehensive medical information search"""
        results = {
            'query': query,
            'timestamp': datetime.now().isoformat(),
            'allopathic_sources': [],
            'naturopathic_sources': [],
            'chatbot_responses': [],
            'summary': {}
        }
        
        # Prepare sources to scrape
        allopathic_sources = list(self.medical_apis.keys())[:max_sources//2]
        naturopathic_sources = list(self.alternative_sources.keys())[:max_sources//2]
        
        # Scrape allopathic sources
        with ThreadPoolExecutor(max_workers=3) as executor:
            allopathic_futures = {
                executor.submit(self.scrape_medical_source, source, query): source
                for source in allopathic_sources
            }
            
            for future in as_completed(allopathic_futures, timeout=30):
                try:
                    result = future.result()
                    results['allopathic_sources'].append(result)
                except Exception as e:
                    logger.error(f"Error in allopathic source scraping: {e}")
        
        # Scrape naturopathic sources
        with ThreadPoolExecutor(max_workers=2) as executor:
            naturopathic_futures = {
                executor.submit(self.scrape_medical_source, source, query): source
                for source in naturopathic_sources
            }
            
            for future in as_completed(naturopathic_futures, timeout=30):
                try:
                    result = future.result()
                    results['naturopathic_sources'].append(result)
                except Exception as e:
                    logger.error(f"Error in naturopathic source scraping: {e}")
        
        # Query chatbots
        results['chatbot_responses'] = self.query_chatbots(query)
        
        # Generate summary
        results['summary'] = self._generate_search_summary(results)
        
        return results

    def _generate_search_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a summary of search results"""
        summary = {
            'total_sources': len(results['allopathic_sources']) + len(results['naturopathic_sources']),
            'chatbots_queried': len(results['chatbot_responses']),
            'allopathic_treatments_found': 0,
            'naturopathic_treatments_found': 0,
            'key_findings': []
        }
        
        # Count treatments found
        for source in results['allopathic_sources']:
            if 'medications' in source:
                summary['allopathic_treatments_found'] += len(source['medications'])
            if 'treatments' in source:
                summary['allopathic_treatments_found'] += len(source['treatments'])
        
        for source in results['naturopathic_sources']:
            if 'natural_remedies' in source:
                summary['naturopathic_treatments_found'] += len(source['natural_remedies'])
            if 'natural_treatments' in source:
                summary['naturopathic_treatments_found'] += len(source['natural_treatments'])
        
        # Extract key findings
        all_sources = results['allopathic_sources'] + results['naturopathic_sources']
        for source in all_sources:
            if 'error' not in source:
                summary['key_findings'].append(f"Found information from {source.get('source', 'Unknown')}")
        
        return summary

# Global instance
medical_web_scraper = MedicalWebScraper()
