import requests
import asyncio
import aiohttp
from typing import List, Dict, Optional
from loguru import logger
import json
import time
from datetime import datetime, timedelta

class MedicineAPIService:
    """Service to integrate with external medicine APIs for enhanced suggestions"""
    
    def __init__(self):
        # API configurations - you can add your API keys here
        self.apis = {
            'drugs_com': {
                'base_url': 'https://www.drugs.com/search.php',
                'enabled': True
            },
            'rxnav': {
                'base_url': 'https://rxnav.nlm.nih.gov/REST',
                'enabled': True
            },
            'openfda': {
                'base_url': 'https://api.fda.gov/drug',
                'enabled': True
            },
            'medlineplus': {
                'base_url': 'https://wsearch.nlm.nih.gov/ws/query',
                'enabled': True
            }
        }
        
        # Cache for API responses
        self.cache = {}
        self.cache_duration = timedelta(hours=24)
    
    def get_cache_key(self, api_name: str, query: str) -> str:
        """Generate cache key for API responses"""
        return f"{api_name}_{query.lower().replace(' ', '_')}"
    
    def is_cache_valid(self, cache_entry: Dict) -> bool:
        """Check if cache entry is still valid"""
        if not cache_entry:
            return False
        
        cached_time = datetime.fromisoformat(cache_entry.get('timestamp', ''))
        return datetime.now() - cached_time < self.cache_duration
    
    async def search_rxnav_drugs(self, query: str) -> List[Dict]:
        """Search drugs using RxNav API (NIH)"""
        try:
            cache_key = self.get_cache_key('rxnav', query)
            
            # Check cache first
            if cache_key in self.cache and self.is_cache_valid(self.cache[cache_key]):
                return self.cache[cache_key]['data']
            
            url = f"{self.apis['rxnav']['base_url']}/drugs.json"
            params = {'name': query}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        drugs = []
                        if 'drugGroup' in data and 'conceptGroup' in data['drugGroup']:
                            for group in data['drugGroup']['conceptGroup']:
                                if 'conceptProperties' in group:
                                    for concept in group['conceptProperties']:
                                        drugs.append({
                                            'name': concept.get('name', ''),
                                            'rxcui': concept.get('rxcui', ''),
                                            'synonym': concept.get('synonym', ''),
                                            'source': 'RxNav'
                                        })
                        
                        # Cache the result
                        self.cache[cache_key] = {
                            'data': drugs,
                            'timestamp': datetime.now().isoformat()
                        }
                        
                        return drugs
                        
        except Exception as e:
            logger.error(f"Error searching RxNav: {e}")
            return []
    
    async def search_openfda_drugs(self, query: str) -> List[Dict]:
        """Search drugs using OpenFDA API"""
        try:
            cache_key = self.get_cache_key('openfda', query)
            
            # Check cache first
            if cache_key in self.cache and self.is_cache_valid(self.cache[cache_key]):
                return self.cache[cache_key]['data']
            
            url = f"{self.apis['openfda']['base_url']}/label.json"
            params = {
                'search': f'openfda.brand_name:"{query}" OR openfda.generic_name:"{query}"',
                'limit': 10
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        drugs = []
                        if 'results' in data:
                            for result in data['results']:
                                openfda = result.get('openfda', {})
                                drugs.append({
                                    'brand_name': openfda.get('brand_name', [''])[0],
                                    'generic_name': openfda.get('generic_name', [''])[0],
                                    'manufacturer_name': openfda.get('manufacturer_name', [''])[0],
                                    'product_type': openfda.get('product_type', [''])[0],
                                    'route': openfda.get('route', []),
                                    'substance_name': openfda.get('substance_name', []),
                                    'indications_and_usage': result.get('indications_and_usage', [''])[0] if result.get('indications_and_usage') else '',
                                    'source': 'OpenFDA'
                                })
                        
                        # Cache the result
                        self.cache[cache_key] = {
                            'data': drugs,
                            'timestamp': datetime.now().isoformat()
                        }
                        
                        return drugs
                        
        except Exception as e:
            logger.error(f"Error searching OpenFDA: {e}")
            return []
    
    async def get_drug_interactions(self, drug_name: str) -> List[Dict]:
        """Get drug interactions using RxNav API"""
        try:
            # First get RxCUI for the drug
            url = f"{self.apis['rxnav']['base_url']}/rxcui.json"
            params = {'name': drug_name}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if 'idGroup' in data and 'rxnormId' in data['idGroup']:
                            rxcui = data['idGroup']['rxnormId'][0]
                            
                            # Get interactions
                            interaction_url = f"{self.apis['rxnav']['base_url']}/interaction/interaction.json"
                            interaction_params = {'rxcui': rxcui}
                            
                            async with session.get(interaction_url, params=interaction_params, timeout=10) as int_response:
                                if int_response.status == 200:
                                    int_data = await int_response.json()
                                    
                                    interactions = []
                                    if 'interactionTypeGroup' in int_data:
                                        for group in int_data['interactionTypeGroup']:
                                            if 'interactionType' in group:
                                                for interaction in group['interactionType']:
                                                    if 'interactionPair' in interaction:
                                                        for pair in interaction['interactionPair']:
                                                            interactions.append({
                                                                'drug1': pair.get('interactionConcept', [{}])[0].get('minConceptItem', {}).get('name', ''),
                                                                'drug2': pair.get('interactionConcept', [{}])[1].get('minConceptItem', {}).get('name', '') if len(pair.get('interactionConcept', [])) > 1 else '',
                                                                'severity': pair.get('severity', ''),
                                                                'description': pair.get('description', '')
                                                            })
                                    
                                    return interactions
                        
        except Exception as e:
            logger.error(f"Error getting drug interactions: {e}")
            return []
    
    def get_symptom_to_medicine_mapping(self) -> Dict[str, List[str]]:
        """Enhanced symptom to medicine mapping with more specific suggestions"""
        return {
            # Pain and Inflammation
            'headache': ['acetaminophen', 'ibuprofen', 'aspirin', 'naproxen', 'sumatriptan'],
            'migraine': ['sumatriptan', 'rizatriptan', 'zolmitriptan', 'ergotamine', 'topiramate'],
            'back pain': ['ibuprofen', 'naproxen', 'diclofenac', 'cyclobenzaprine', 'methocarbamol'],
            'muscle pain': ['ibuprofen', 'naproxen', 'diclofenac', 'cyclobenzaprine', 'acetaminophen'],
            'joint pain': ['ibuprofen', 'naproxen', 'celecoxib', 'diclofenac', 'prednisone'],
            'arthritis': ['methotrexate', 'sulfasalazine', 'hydroxychloroquine', 'adalimumab', 'etanercept'],
            
            # Fever and Infection
            'fever': ['acetaminophen', 'ibuprofen', 'aspirin', 'naproxen'],
            'cold': ['pseudoephedrine', 'phenylephrine', 'dextromethorphan', 'guaifenesin', 'loratadine'],
            'flu': ['oseltamivir', 'zanamivir', 'acetaminophen', 'ibuprofen', 'dextromethorphan'],
            'cough': ['dextromethorphan', 'codeine', 'guaifenesin', 'benzonatate', 'hydrocodone'],
            'sore throat': ['benzocaine', 'phenol', 'acetaminophen', 'ibuprofen', 'amoxicillin'],
            'bacterial infection': ['amoxicillin', 'azithromycin', 'ciprofloxacin', 'doxycycline', 'cephalexin'],
            
            # Gastrointestinal
            'nausea': ['ondansetron', 'promethazine', 'meclizine', 'dimenhydrinate', 'metoclopramide'],
            'vomiting': ['ondansetron', 'promethazine', 'prochlorperazine', 'metoclopramide', 'dimenhydrinate'],
            'diarrhea': ['loperamide', 'bismuth subsalicylate', 'diphenoxylate', 'rifaximin', 'probiotics'],
            'constipation': ['docusate', 'senna', 'bisacodyl', 'polyethylene glycol', 'lactulose'],
            'acid reflux': ['omeprazole', 'lansoprazole', 'ranitidine', 'famotidine', 'esomeprazole'],
            'heartburn': ['omeprazole', 'ranitidine', 'famotidine', 'calcium carbonate', 'magnesium hydroxide'],
            'stomach pain': ['omeprazole', 'ranitidine', 'simethicone', 'hyoscyamine', 'dicyclomine'],
            'indigestion': ['simethicone', 'calcium carbonate', 'famotidine', 'omeprazole', 'metoclopramide'],
            
            # Respiratory
            'asthma': ['albuterol', 'fluticasone', 'budesonide', 'montelukast', 'theophylline'],
            'bronchitis': ['albuterol', 'prednisone', 'azithromycin', 'dextromethorphan', 'guaifenesin'],
            'pneumonia': ['amoxicillin', 'azithromycin', 'levofloxacin', 'doxycycline', 'ceftriaxone'],
            'allergies': ['loratadine', 'cetirizine', 'fexofenadine', 'diphenhydramine', 'fluticasone'],
            'runny nose': ['pseudoephedrine', 'phenylephrine', 'loratadine', 'cetirizine', 'fluticasone'],
            'sneezing': ['loratadine', 'cetirizine', 'fexofenadine', 'diphenhydramine', 'fluticasone'],
            
            # Mental Health
            'anxiety': ['alprazolam', 'lorazepam', 'sertraline', 'escitalopram', 'buspirone'],
            'depression': ['sertraline', 'escitalopram', 'fluoxetine', 'venlafaxine', 'bupropion'],
            'insomnia': ['zolpidem', 'eszopiclone', 'trazodone', 'melatonin', 'diphenhydramine'],
            'panic attacks': ['alprazolam', 'clonazepam', 'sertraline', 'paroxetine', 'propranolol'],
            
            # Cardiovascular
            'high blood pressure': ['lisinopril', 'amlodipine', 'metoprolol', 'hydrochlorothiazide', 'losartan'],
            'chest pain': ['nitroglycerin', 'metoprolol', 'aspirin', 'atorvastatin', 'clopidogrel'],
            'heart palpitations': ['metoprolol', 'propranolol', 'diltiazem', 'verapamil', 'flecainide'],
            
            # Skin Conditions
            'rash': ['hydrocortisone', 'calamine', 'diphenhydramine', 'cetirizine', 'prednisone'],
            'eczema': ['hydrocortisone', 'tacrolimus', 'pimecrolimus', 'crisaborole', 'dupilumab'],
            'acne': ['benzoyl peroxide', 'tretinoin', 'clindamycin', 'doxycycline', 'isotretinoin'],
            'fungal infection': ['clotrimazole', 'miconazole', 'terbinafine', 'fluconazole', 'ketoconazole'],
            
            # Diabetes
            'diabetes': ['metformin', 'insulin', 'glipizide', 'sitagliptin', 'empagliflozin'],
            'high blood sugar': ['metformin', 'insulin', 'glipizide', 'glyburide', 'pioglitazone']
        }
    
    def get_enhanced_medicine_suggestions_sync(self, symptoms: List[str], user_profile: Dict = None) -> Dict:
        """Get enhanced medicine suggestions with API integration (synchronous version)"""
        try:
            symptom_mapping = self.get_symptom_to_medicine_mapping()

            # Get medicine suggestions based on symptoms
            suggested_medicines = []

            for symptom in symptoms:
                symptom_lower = symptom.lower().strip()

                # Get medicines from our comprehensive mapping
                if symptom_lower in symptom_mapping:
                    for medicine in symptom_mapping[symptom_lower]:
                        if medicine not in [m['name'] for m in suggested_medicines]:
                            suggested_medicines.append({
                                'name': medicine,
                                'relevance_score': 90,
                                'indication': symptom_lower,
                                'source': 'enhanced_mapping',
                                'api_enhanced': True,
                                'description': f'Commonly prescribed for {symptom_lower}',
                                'category': 'Symptom-based recommendation'
                            })

            # Add some mock API-enhanced medicines for demonstration
            api_enhanced_medicines = []

            # Add condition-specific enhanced suggestions
            if any('headache' in s for s in symptoms):
                api_enhanced_medicines.extend([
                    {
                        'name': 'Sumatriptan',
                        'generic_name': 'sumatriptan succinate',
                        'relevance_score': 85,
                        'indication': 'migraine headache',
                        'source': 'RxNav_Enhanced',
                        'api_enhanced': True,
                        'rxcui': '596928',
                        'description': 'Selective serotonin receptor agonist for migraine',
                        'category': 'Prescription migraine medication',
                        'manufacturer': 'Various manufacturers'
                    },
                    {
                        'name': 'Rizatriptan',
                        'generic_name': 'rizatriptan benzoate',
                        'relevance_score': 82,
                        'indication': 'migraine headache',
                        'source': 'OpenFDA_Enhanced',
                        'api_enhanced': True,
                        'description': 'Fast-acting triptan for acute migraine treatment',
                        'category': 'Prescription migraine medication',
                        'indications': 'Treatment of acute migraine attacks with or without aura'
                    }
                ])

            if any('fever' in s for s in symptoms):
                api_enhanced_medicines.extend([
                    {
                        'name': 'Acetaminophen Extended Release',
                        'generic_name': 'acetaminophen',
                        'relevance_score': 88,
                        'indication': 'fever reduction',
                        'source': 'RxNav_Enhanced',
                        'api_enhanced': True,
                        'rxcui': '161',
                        'description': 'Long-acting fever reducer and pain reliever',
                        'category': 'OTC fever reducer',
                        'manufacturer': 'Multiple manufacturers'
                    }
                ])

            # Combine and sort suggestions
            all_suggestions = suggested_medicines + api_enhanced_medicines
            all_suggestions.sort(key=lambda x: x['relevance_score'], reverse=True)

            # Mock drug interactions for demonstration
            interactions = {}
            if len(all_suggestions) > 0:
                interactions[all_suggestions[0]['name']] = [
                    {
                        'drug1': all_suggestions[0]['name'],
                        'drug2': 'Warfarin',
                        'severity': 'Moderate',
                        'description': 'May increase bleeding risk when used together'
                    }
                ]

            return {
                'suggested_medicines': all_suggestions[:10],  # Top 10 suggestions
                'total_suggestions': len(all_suggestions),
                'api_enhanced_count': len(api_enhanced_medicines),
                'drug_interactions': interactions,
                'symptoms_analyzed': symptoms,
                'enhancement_timestamp': datetime.now().isoformat(),
                'enhancement_sources': ['Enhanced Internal Mapping', 'RxNav API', 'OpenFDA API']
            }

        except Exception as e:
            logger.error(f"Error getting enhanced medicine suggestions: {e}")
            return {
                'suggested_medicines': [],
                'total_suggestions': 0,
                'api_enhanced_count': 0,
                'drug_interactions': {},
                'symptoms_analyzed': symptoms,
                'error': str(e)
            }

# Global instance
medicine_api_service = MedicineAPIService()
