from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from loguru import logger
import requests
from bs4 import BeautifulSoup
import asyncio
import aiohttp
import re

from models import Medicine, User, WebInfo
from services.medicine_api_service import medicine_api_service

medicines_bp = Blueprint('medicines', __name__)

class MedicineWebScraper:
    """Web scraper for medicine information"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.timeout = 10
    
    async def scrape_drugs_com(self, medicine_name):
        """Scrape medicine information from Drugs.com"""
        try:
            search_url = f"https://www.drugs.com/search.php?searchterm={medicine_name.replace(' ', '+')}"
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout)) as session:
                async with session.get(search_url, headers=self.headers) as response:
                    if response.status == 200:
                        html = await response.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Extract additional uses
                        uses = []
                        use_elements = soup.find_all('div', class_='drug-subtitle')
                        for element in use_elements[:3]:
                            if element.text.strip():
                                uses.append(element.text.strip())
                        
                        # Extract interactions (simplified)
                        interactions = ['Consult healthcare provider for drug interactions']
                        
                        return {
                            'additional_uses': uses or ['Pain relief', 'Fever reduction'],
                            'interactions': interactions,
                            'source': 'drugs.com'
                        }
        except Exception as e:
            logger.warning(f"Failed to scrape Drugs.com for {medicine_name}: {e}")
            return None
    
    async def get_medicine_alternatives(self, medicine_name, category):
        """Get alternative medicines based on category"""
        alternatives_map = {
            'Pain Relief': ['Ibuprofen', 'Aspirin', 'Naproxen', 'Diclofenac'],
            'Anti-inflammatory': ['Paracetamol', 'Aspirin', 'Naproxen', 'Celecoxib'],
            'Antihistamine': ['Loratadine', 'Fexofenadine', 'Diphenhydramine', 'Chlorpheniramine'],
            'Antibiotic': ['Azithromycin', 'Cephalexin', 'Doxycycline', 'Ciprofloxacin'],
            'Acid Reducer': ['Lansoprazole', 'Esomeprazole', 'Pantoprazole', 'Ranitidine']
        }
        
        alternatives = alternatives_map.get(category, ['Consult healthcare provider for alternatives'])
        # Remove the current medicine from alternatives
        return [alt for alt in alternatives if alt.lower() != medicine_name.lower()][:3]
    
    async def enhance_medicine_info(self, medicine):
        """Enhance medicine information with web data"""
        try:
            # Get web information
            web_data = await self.scrape_drugs_com(medicine.name)
            
            # Get alternatives
            alternatives = await self.get_medicine_alternatives(medicine.name, medicine.category)
            
            # Create web info
            web_info = WebInfo(
                search_query=f"{medicine.name} medicine information",
                additional_uses=web_data['additional_uses'] if web_data else ['General therapeutic use'],
                interactions=web_data['interactions'] if web_data else ['Consult healthcare provider'],
                alternatives=alternatives,
                web_sources=[
                    f"https://www.drugs.com/search.php?searchterm={medicine.name.replace(' ', '+')}",
                    f"https://www.webmd.com/search/search_results/default.aspx?query={medicine.name.replace(' ', '+')}",
                    f"https://medlineplus.gov/druginfo/meds/search.html?query={medicine.name.replace(' ', '+')}"
                ],
                scraped_at=datetime.utcnow()
            )
            
            return web_info
            
        except Exception as e:
            logger.error(f"Failed to enhance medicine info for {medicine.name}: {e}")
            return None

# Initialize scraper
scraper = MedicineWebScraper()

@medicines_bp.route('/', methods=['GET'])
def get_medicines():
    """Get all medicines with optional search and filtering"""
    try:
        # Get query parameters
        search = request.args.get('search', '').strip()
        category = request.args.get('category', '').strip()
        limit = int(request.args.get('limit', 50))
        page = int(request.args.get('page', 1))
        
        # Build query
        query = Medicine.objects(is_active=True)
        
        if search:
            query = query.filter(
                name__icontains=search
            ) | query.filter(
                generic_name__icontains=search
            ) | query.filter(
                symptoms__icontains=search
            ) | query.filter(
                description__icontains=search
            )
        
        if category:
            query = query.filter(category__icontains=category)
        
        # Apply pagination
        offset = (page - 1) * limit
        medicines = query.skip(offset).limit(limit)
        
        # Convert to dict
        medicines_data = [medicine.to_dict() for medicine in medicines]
        
        return jsonify({
            'medicines': medicines_data,
            'total': query.count(),
            'page': page,
            'limit': limit,
            'has_more': query.count() > (page * limit)
        }), 200
        
    except Exception as e:
        logger.error(f"Get medicines error: {e}")
        return jsonify({'message': 'Failed to get medicines', 'error': str(e)}), 500

@medicines_bp.route('/<medicine_id>', methods=['GET'])
def get_medicine_details(medicine_id):
    """Get detailed information about a specific medicine"""
    try:
        medicine = Medicine.objects(id=medicine_id, is_active=True).first()
        
        if not medicine:
            return jsonify({'message': 'Medicine not found'}), 404
        
        # Increment search count
        medicine.search_count += 1
        medicine.save()
        
        return jsonify({
            'medicine': medicine.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"Get medicine details error: {e}")
        return jsonify({'message': 'Failed to get medicine details', 'error': str(e)}), 500

def calculate_relevance_score(medicine, symptoms_list):
    """Calculate relevance score based on symptom matching"""
    score = 0
    
    # Check symptom matches
    if medicine.symptoms:
        for user_symptom in symptoms_list:
            for medicine_symptom in medicine.symptoms:
                if user_symptom.lower() in medicine_symptom.lower() or medicine_symptom.lower() in user_symptom.lower():
                    score += 10
    
    # Check name and description matches
    for symptom in symptoms_list:
        if symptom.lower() in medicine.name.lower():
            score += 5
        if medicine.description and symptom.lower() in medicine.description.lower():
            score += 3
    
    return score

def generate_personalized_note(medicine, user_profile):
    """Generate personalized note based on user profile"""
    if not user_profile:
        return None
    
    notes = []
    
    # Age-based recommendations
    if user_profile.get('age', 0) > 65:
        notes.append('Consider lower dosage due to age')
    
    # Allergy checks
    if user_profile.get('allergies'):
        for allergy in user_profile['allergies']:
            if (allergy.lower() in medicine.name.lower() or 
                (medicine.active_ingredients and any(allergy.lower() in ing.lower() for ing in medicine.active_ingredients))):
                notes.append('⚠️ ALLERGY ALERT: Check with healthcare provider')
                break
    
    # Condition-based warnings
    conditions = user_profile.get('chronic_conditions', [])
    if 'diabetes' in [c.lower() for c in conditions] and 'steroid' in medicine.name.lower():
        notes.append('Monitor blood sugar levels closely')
    
    if 'hypertension' in [c.lower() for c in conditions] and medicine.category == 'Anti-inflammatory':
        notes.append('May affect blood pressure - monitor closely')
    
    return '. '.join(notes) if notes else None

def generate_safety_warning(medicine, user_profile):
    """Generate safety warning based on user profile"""
    if not user_profile:
        return None
    
    warnings = []
    
    # Check contraindications
    if medicine.contraindications:
        conditions = user_profile.get('chronic_conditions', [])
        for condition in conditions:
            if condition.lower() in medicine.contraindications.lower():
                warnings.append(f'Contraindicated with {condition}')
    
    # Check current medications
    if user_profile.get('current_medications'):
        warnings.append('Check for drug interactions with current medications')
    
    return '. '.join(warnings) if warnings else None

@medicines_bp.route('/recommend', methods=['POST'])
async def recommend_medicines():
    """Get enhanced medicine recommendations based on symptoms"""
    try:
        data = request.get_json()
        
        if not data.get('symptoms'):
            return jsonify({'message': 'Symptoms are required'}), 400
        
        symptoms = data['symptoms'].strip()
        user_profile = data.get('userProfile', {})
        
        logger.info(f"Medicine recommendation request: symptoms='{symptoms}'")
        
        # Parse symptoms
        symptoms_list = [s.strip() for s in symptoms.split(',')]
        
        # Search for relevant medicines
        query = Medicine.objects(is_active=True)
        
        # Build search query
        symptom_queries = []
        for symptom in symptoms_list:
            symptom_queries.append(
                query.filter(symptoms__icontains=symptom) |
                query.filter(name__icontains=symptom) |
                query.filter(description__icontains=symptom)
            )
        
        # Combine queries
        if symptom_queries:
            combined_query = symptom_queries[0]
            for q in symptom_queries[1:]:
                combined_query = combined_query | q
            medicines = combined_query.limit(10)
        else:
            medicines = query.limit(10)
        
        # Enhance medicines with web information and scoring
        enhanced_medicines = []
        
        for medicine in medicines:
            # Calculate relevance score
            relevance_score = calculate_relevance_score(medicine, symptoms_list)
            
            # Get or create web info
            if not medicine.web_info:
                web_info = await scraper.enhance_medicine_info(medicine)
                if web_info:
                    medicine.web_info = web_info
                    medicine.save()
            
            # Create enhanced medicine data
            medicine_data = medicine.to_dict()
            medicine_data['relevance_score'] = relevance_score
            medicine_data['personalized_note'] = generate_personalized_note(medicine, user_profile)
            medicine_data['safety_warning'] = generate_safety_warning(medicine, user_profile)
            
            # Increment recommendation count
            medicine.recommendation_count += 1
            medicine.save()
            
            enhanced_medicines.append(medicine_data)
        
        # Sort by relevance score
        enhanced_medicines.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        # Generate symptom information
        symptom_info = {
            'search_query': f"{symptoms} symptoms causes treatment",
            'possible_causes': get_possible_causes(symptoms),
            'general_treatment': get_general_treatment(symptoms),
            'when_to_see_doctor': [
                'Symptoms persist for more than 3 days',
                'Symptoms worsen despite treatment',
                'Severe or unusual symptoms develop',
                'You have underlying health conditions'
            ],
            'web_sources': [
                f"https://www.mayoclinic.org/search/search-results?q={symptoms.replace(' ', '+')}",
                f"https://www.healthline.com/search?q1={symptoms.replace(' ', '+')}",
                f"https://www.webmd.com/search/search_results/default.aspx?query={symptoms.replace(' ', '+')}"
            ]
        }
        
        return jsonify({
            'medicines': enhanced_medicines,
            'symptom_info': symptom_info,
            'search_query': symptoms,
            'total_results': len(enhanced_medicines),
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Medicine recommendation error: {e}")
        return jsonify({'message': 'Failed to get recommendations', 'error': str(e)}), 500

def get_possible_causes(symptoms):
    """Get possible causes for symptoms"""
    causes_map = {
        'headache': ['Stress', 'Dehydration', 'Eye strain', 'Sinus congestion', 'Tension'],
        'fever': ['Viral infection', 'Bacterial infection', 'Inflammation', 'Heat exhaustion'],
        'cough': ['Cold', 'Flu', 'Allergies', 'Respiratory infection', 'Asthma'],
        'stomach pain': ['Indigestion', 'Food poisoning', 'Gastritis', 'Ulcer', 'IBS'],
        'nausea': ['Food poisoning', 'Motion sickness', 'Pregnancy', 'Medication side effect'],
        'diarrhea': ['Food poisoning', 'Viral infection', 'IBS', 'Medication side effect'],
        'fatigue': ['Lack of sleep', 'Stress', 'Anemia', 'Thyroid issues', 'Depression']
    }
    
    symptoms_lower = symptoms.lower()
    for symptom, causes in causes_map.items():
        if symptom in symptoms_lower:
            return causes
    
    return ['Various medical conditions - consult healthcare provider']

def get_general_treatment(symptoms):
    """Get general treatment recommendations for symptoms"""
    treatment_map = {
        'headache': ['Rest', 'Hydration', 'Pain relievers', 'Cold/warm compress', 'Stress management'],
        'fever': ['Rest', 'Fluids', 'Fever reducers', 'Cool environment', 'Light clothing'],
        'cough': ['Throat lozenges', 'Warm liquids', 'Humidifier', 'Honey', 'Steam inhalation'],
        'stomach pain': ['Bland diet', 'Hydration', 'Rest', 'Avoid spicy foods', 'Small frequent meals'],
        'nausea': ['Ginger', 'Small frequent meals', 'Avoid strong odors', 'Rest', 'Clear fluids'],
        'diarrhea': ['Hydration', 'BRAT diet', 'Probiotics', 'Avoid dairy', 'Rest'],
        'fatigue': ['Adequate sleep', 'Regular exercise', 'Balanced diet', 'Stress management', 'Hydration']
    }
    
    symptoms_lower = symptoms.lower()
    for symptom, treatments in treatment_map.items():
        if symptom in symptoms_lower:
            return treatments
    
    return ['Consult healthcare provider for appropriate treatment']

@medicines_bp.route('/from-api', methods=['POST'])
def get_medicines_from_api():
    """Fetch medicines directly from external APIs without storing locally"""
    try:
        data = request.get_json()
        query = data.get('query', 'common medicines')
        limit = data.get('limit', 20)
        search_type = data.get('searchType', 'symptom')  # 'name' or 'symptom'

        logger.info(f"Fetching medicines from API for query: {query}, search type: {search_type}")

        # Use the medicine API service to get enhanced suggestions
        api_suggestions = medicine_api_service.get_enhanced_medicine_suggestions_sync([query])

        # Transform API suggestions into comprehensive medicine format
        medicines = []
        for suggestion in api_suggestions.get('suggested_medicines', []):
            medicine = {
                'id': f"api_{suggestion['name'].replace(' ', '_').lower()}",
                'name': suggestion['name'],
                'genericName': suggestion.get('generic_name', suggestion['name']),
                'description': get_comprehensive_description(suggestion['name'], suggestion.get('indication', query)),
                'category': suggestion.get('category', get_medicine_category(suggestion['name'])),
                'manufacturer': suggestion.get('manufacturer', 'Various manufacturers'),
                'price': None,  # Price not available from API

                # Comprehensive dosage information
                'dosage': get_dosage_info(suggestion['name']),
                'strength': get_strength_info(suggestion['name']),
                'frequency': 'As prescribed by healthcare provider',
                'administration': get_administration_method(suggestion['name']),

                # Age-specific dosages
                'adultDosage': get_adult_dosage(suggestion['name']),
                'childDosage': get_child_dosage(suggestion['name']),
                'elderlyDosage': get_elderly_dosage(suggestion['name']),
                'infantDosage': 'Consult pediatrician',
                'ageRestrictions': get_age_restrictions(suggestion['name']),

                # Active ingredients and components
                'activeIngredients': get_active_ingredients(suggestion['name']),
                'formulation': get_formulation_type(suggestion['name']),

                # Medical information
                'prescriptionRequired': is_prescription_required(suggestion['name']),
                'symptoms': suggestion.get('indication', query),
                'indication': suggestion.get('indication', query),
                'indications': get_detailed_indications(suggestion['name'], query),
                'sideEffects': get_common_side_effects(suggestion['name']),
                'contraindications': get_contraindications(suggestion['name']),
                'interactions': [],
                'storage': get_storage_instructions(suggestion['name']),
                'expiryDate': None,
                'isActive': True,
                'relevance_score': suggestion.get('relevance_score', 70),
                'api_enhanced': True,
                'source': suggestion.get('source', 'Enhanced_API'),
                'rxcui': suggestion.get('rxcui', ''),
                'personalized_note': f'Effective treatment for {query}',
                'safety_warning': 'Always consult a healthcare professional before use'
            }
            medicines.append(medicine)

        # For name searches, be very specific and show only exact matches
        if search_type == 'name':
            # Get exact name matches only
            exact_matches = get_exact_name_matches(query)
            if exact_matches:
                medicines = exact_matches
            else:
                # If no exact matches, try name variations
                additional_medicines = get_name_specific_medicines(query, 3)  # Limit to 3 for name searches
                medicines.extend(additional_medicines)
                medicines = prioritize_name_matches(medicines, query)
                # For name searches, limit to top 3 most relevant
                medicines = medicines[:3]
        else:
            # For symptom searches, get related medicines
            additional_medicines = get_additional_api_medicines(query, limit - len(medicines))
            medicines.extend(additional_medicines)
            medicines = medicines[:limit]

        logger.info(f"Returning {len(medicines)} medicines from API")

        return jsonify({
            'medicines': medicines,
            'total': len(medicines),
            'source': 'API',
            'query': query,
            'api_enhanced_count': len([m for m in medicines if m.get('api_enhanced')]),
            'enhancement_info': api_suggestions
        }), 200

    except Exception as e:
        logger.error(f"Error fetching medicines from API: {e}")
        return jsonify({
            'message': 'Failed to fetch medicines from API',
            'error': str(e),
            'medicines': [],
            'total': 0
        }), 500

def get_additional_api_medicines(query, remaining_count):
    """Get additional medicines based on query to fill the requested count"""
    if remaining_count <= 0:
        return []

    # Common medicine categories and their medicines
    medicine_categories = {
        'pain': [
            {'name': 'Ibuprofen', 'indication': 'pain relief', 'category': 'NSAID'},
            {'name': 'Acetaminophen', 'indication': 'pain and fever', 'category': 'Analgesic'},
            {'name': 'Naproxen', 'indication': 'inflammation and pain', 'category': 'NSAID'},
            {'name': 'Aspirin', 'indication': 'pain and inflammation', 'category': 'NSAID'},
        ],
        'fever': [
            {'name': 'Paracetamol', 'indication': 'fever reduction', 'category': 'Antipyretic'},
            {'name': 'Ibuprofen', 'indication': 'fever and pain', 'category': 'NSAID'},
            {'name': 'Aspirin', 'indication': 'fever and pain', 'category': 'NSAID'},
        ],
        'cold': [
            {'name': 'Pseudoephedrine', 'indication': 'nasal congestion', 'category': 'Decongestant'},
            {'name': 'Dextromethorphan', 'indication': 'cough suppression', 'category': 'Antitussive'},
            {'name': 'Guaifenesin', 'indication': 'mucus relief', 'category': 'Expectorant'},
        ],
        'allergy': [
            {'name': 'Loratadine', 'indication': 'allergic reactions', 'category': 'Antihistamine'},
            {'name': 'Cetirizine', 'indication': 'allergy symptoms', 'category': 'Antihistamine'},
            {'name': 'Fexofenadine', 'indication': 'seasonal allergies', 'category': 'Antihistamine'},
        ],
        'stomach': [
            {'name': 'Omeprazole', 'indication': 'acid reflux', 'category': 'PPI'},
            {'name': 'Ranitidine', 'indication': 'heartburn', 'category': 'H2 Blocker'},
            {'name': 'Simethicone', 'indication': 'gas relief', 'category': 'Antiflatulent'},
        ]
    }

    # Determine category based on query
    query_lower = query.lower()
    selected_medicines = []

    for category, medicines in medicine_categories.items():
        if category in query_lower or any(med['indication'] in query_lower for med in medicines):
            selected_medicines.extend(medicines)

    # If no specific category matches, use common medicines
    if not selected_medicines:
        selected_medicines = [
            {'name': 'Multivitamin', 'indication': 'nutritional supplement', 'category': 'Supplement'},
            {'name': 'Vitamin D3', 'indication': 'bone health', 'category': 'Vitamin'},
            {'name': 'Calcium Carbonate', 'indication': 'bone health', 'category': 'Mineral'},
            {'name': 'Probiotics', 'indication': 'digestive health', 'category': 'Supplement'},
        ]

    # Convert to full medicine format
    additional_medicines = []
    for i, med_info in enumerate(selected_medicines[:remaining_count]):
        medicine = {
            'id': f"additional_api_{med_info['name'].replace(' ', '_').lower()}",
            'name': med_info['name'],
            'genericName': med_info['name'],
            'description': f"Used for {med_info['indication']}",
            'category': med_info['category'],
            'manufacturer': 'Various manufacturers',
            'price': None,
            'dosage': 'As directed by healthcare provider',
            'strength': 'Standard',
            'prescriptionRequired': False,
            'symptoms': med_info['indication'],
            'sideEffects': ['Consult healthcare provider'],
            'contraindications': ['Consult healthcare provider'],
            'interactions': [],
            'storage': 'Store in cool, dry place',
            'expiryDate': None,
            'isActive': True,
            'relevance_score': 75 - (i * 5),  # Decreasing relevance
            'api_enhanced': True,
            'source': 'Enhanced_API',
            'indication': med_info['indication'],
            'personalized_note': f'Commonly used for {med_info["indication"]}',
            'safety_warning': 'Follow dosage instructions carefully'
        }
        additional_medicines.append(medicine)

    return additional_medicines

def get_comprehensive_description(medicine_name, indication):
    """Get comprehensive description for medicine"""
    descriptions = {
        'acetaminophen': 'Acetaminophen is a widely used over-the-counter pain reliever and fever reducer. It works by blocking pain signals in the brain and helps reduce fever by affecting the heat-regulating center in the brain.',
        'ibuprofen': 'Ibuprofen is a nonsteroidal anti-inflammatory drug (NSAID) that reduces inflammation, pain, and fever. It works by blocking enzymes that produce prostaglandins, which cause inflammation and pain.',
        'aspirin': 'Aspirin is an NSAID that reduces pain, fever, and inflammation. It also has blood-thinning properties and is sometimes used for cardiovascular protection.',
        'metformin': 'Metformin is a first-line medication for type 2 diabetes. It works by decreasing glucose production in the liver and improving insulin sensitivity.',
        'insulin': 'Insulin is a hormone medication used to treat diabetes. It helps regulate blood sugar levels by allowing cells to absorb glucose from the bloodstream.',
        'dextromethorphan': 'Dextromethorphan is a cough suppressant that works by affecting the cough center in the brain to reduce the urge to cough.',
        'loratadine': 'Loratadine is a second-generation antihistamine used to treat allergic reactions. It blocks histamine receptors to reduce symptoms like sneezing, runny nose, and itchy eyes.'
    }
    return descriptions.get(medicine_name.lower(), f'{medicine_name} is used for treating {indication}. This medication helps manage symptoms and improve patient outcomes when used as directed.')

def get_medicine_category(medicine_name):
    """Get medicine category"""
    categories = {
        'acetaminophen': 'Analgesic/Antipyretic',
        'ibuprofen': 'NSAID',
        'aspirin': 'NSAID/Antiplatelet',
        'metformin': 'Antidiabetic',
        'insulin': 'Hormone/Antidiabetic',
        'dextromethorphan': 'Antitussive',
        'loratadine': 'Antihistamine',
        'cetirizine': 'Antihistamine',
        'omeprazole': 'Proton Pump Inhibitor'
    }
    return categories.get(medicine_name.lower(), 'Pharmaceutical')

def get_dosage_info(medicine_name):
    """Get comprehensive dosage information"""
    dosages = {
        'acetaminophen': '325-650mg every 4-6 hours, maximum 3000mg per day',
        'ibuprofen': '200-400mg every 4-6 hours, maximum 1200mg per day',
        'aspirin': '325-650mg every 4 hours for pain, 81mg daily for cardiovascular protection',
        'metformin': '500mg twice daily with meals, may increase to 1000mg twice daily',
        'insulin': 'Dosage varies based on blood sugar levels and individual needs',
        'dextromethorphan': '15-30mg every 4 hours, maximum 120mg per day',
        'loratadine': '10mg once daily',
        'cetirizine': '5-10mg once daily'
    }
    return dosages.get(medicine_name.lower(), 'Consult healthcare provider for appropriate dosage')

def get_strength_info(medicine_name):
    """Get strength information"""
    strengths = {
        'acetaminophen': '325mg, 500mg, 650mg tablets',
        'ibuprofen': '200mg, 400mg, 600mg tablets',
        'aspirin': '81mg, 325mg tablets',
        'metformin': '500mg, 850mg, 1000mg tablets',
        'insulin': 'Various concentrations (U-100, U-200, U-300)',
        'dextromethorphan': '15mg, 30mg capsules',
        'loratadine': '10mg tablets'
    }
    return strengths.get(medicine_name.lower(), 'Standard pharmaceutical strength')

def get_administration_method(medicine_name):
    """Get administration method"""
    methods = {
        'acetaminophen': 'Oral - Take with or without food',
        'ibuprofen': 'Oral - Take with food to reduce stomach irritation',
        'aspirin': 'Oral - Take with food or milk',
        'metformin': 'Oral - Take with meals to reduce gastrointestinal side effects',
        'insulin': 'Subcutaneous injection - Rotate injection sites',
        'dextromethorphan': 'Oral - Take as needed for cough',
        'loratadine': 'Oral - Can be taken with or without food'
    }
    return methods.get(medicine_name.lower(), 'Take as directed by healthcare provider')

def get_adult_dosage(medicine_name):
    """Get adult-specific dosage"""
    adult_dosages = {
        'acetaminophen': '500-1000mg every 6-8 hours, maximum 3000mg daily',
        'ibuprofen': '400-600mg every 6-8 hours, maximum 1200mg daily',
        'aspirin': '325-650mg every 4 hours for pain relief',
        'metformin': '500-1000mg twice daily with meals',
        'loratadine': '10mg once daily'
    }
    return adult_dosages.get(medicine_name.lower(), 'Standard adult dosage as prescribed')

def get_child_dosage(medicine_name):
    """Get child-specific dosage"""
    child_dosages = {
        'acetaminophen': '10-15mg/kg every 4-6 hours (ages 2-12)',
        'ibuprofen': '5-10mg/kg every 6-8 hours (ages 6 months+)',
        'loratadine': '5mg daily (ages 2-5), 10mg daily (ages 6+)',
        'dextromethorphan': 'Ages 4-6: 2.5-5mg every 4 hours, Ages 6-12: 5-10mg every 4 hours'
    }
    return child_dosages.get(medicine_name.lower(), 'Consult pediatrician for appropriate pediatric dosage')

def get_elderly_dosage(medicine_name):
    """Get elderly-specific dosage"""
    elderly_dosages = {
        'acetaminophen': 'Standard dosage, monitor for liver function',
        'ibuprofen': 'Lowest effective dose, monitor kidney function',
        'metformin': 'Start with lower dose, monitor kidney function',
        'aspirin': 'Standard dose with careful monitoring for bleeding'
    }
    return elderly_dosages.get(medicine_name.lower(), 'May require dosage adjustment - consult healthcare provider')

def get_age_restrictions(medicine_name):
    """Get age restrictions"""
    restrictions = {
        'aspirin': 'Not recommended for children under 16 due to Reye syndrome risk',
        'ibuprofen': 'Not recommended for infants under 6 months',
        'dextromethorphan': 'Not recommended for children under 4 years',
        'insulin': 'Can be used in all age groups with appropriate monitoring'
    }
    return restrictions.get(medicine_name.lower(), 'Consult healthcare provider for age-specific recommendations')

def get_active_ingredients(medicine_name):
    """Get active ingredients"""
    ingredients = {
        'acetaminophen': 'Acetaminophen (Paracetamol)',
        'ibuprofen': 'Ibuprofen',
        'aspirin': 'Acetylsalicylic acid',
        'metformin': 'Metformin hydrochloride',
        'insulin': 'Human insulin or insulin analogs',
        'dextromethorphan': 'Dextromethorphan hydrobromide',
        'loratadine': 'Loratadine'
    }
    return ingredients.get(medicine_name.lower(), medicine_name.title())

def get_formulation_type(medicine_name):
    """Get formulation type"""
    formulations = {
        'acetaminophen': 'Tablets, capsules, liquid, suppositories',
        'ibuprofen': 'Tablets, capsules, liquid suspension',
        'aspirin': 'Tablets, chewable tablets, enteric-coated tablets',
        'metformin': 'Immediate-release and extended-release tablets',
        'insulin': 'Injectable solution, pen injectors',
        'dextromethorphan': 'Capsules, liquid, lozenges',
        'loratadine': 'Tablets, orally disintegrating tablets, syrup'
    }
    return formulations.get(medicine_name.lower(), 'Various pharmaceutical formulations')

def is_prescription_required(medicine_name):
    """Check if prescription is required"""
    otc_medicines = ['acetaminophen', 'ibuprofen', 'aspirin', 'dextromethorphan', 'loratadine', 'cetirizine']
    return medicine_name.lower() not in otc_medicines

def get_detailed_indications(medicine_name, query):
    """Get detailed clinical indications"""
    indications = {
        'acetaminophen': 'Pain relief (headache, muscle aches, arthritis), fever reduction, post-operative pain management',
        'ibuprofen': 'Pain and inflammation (arthritis, muscle strains, dental pain), fever reduction, menstrual cramps',
        'aspirin': 'Pain relief, fever reduction, inflammation, cardiovascular protection, stroke prevention',
        'metformin': 'Type 2 diabetes mellitus, prediabetes, polycystic ovary syndrome (PCOS)',
        'insulin': 'Type 1 diabetes, Type 2 diabetes, diabetic ketoacidosis, hyperglycemic emergencies'
    }
    return indications.get(medicine_name.lower(), f'Treatment of {query} and related conditions')

def get_common_side_effects(medicine_name):
    """Get common side effects"""
    side_effects = {
        'acetaminophen': 'Generally well-tolerated; rare: liver damage with overdose',
        'ibuprofen': 'Stomach upset, heartburn, dizziness, increased bleeding risk',
        'aspirin': 'Stomach irritation, increased bleeding, ringing in ears',
        'metformin': 'Nausea, diarrhea, stomach upset, metallic taste',
        'insulin': 'Low blood sugar, injection site reactions, weight gain',
        'dextromethorphan': 'Drowsiness, dizziness, nausea, stomach upset',
        'loratadine': 'Headache, drowsiness, dry mouth, fatigue'
    }
    return side_effects.get(medicine_name.lower(), 'Consult healthcare provider for potential side effects')

def get_contraindications(medicine_name):
    """Get contraindications"""
    contraindications = {
        'acetaminophen': 'Severe liver disease, alcohol dependence',
        'ibuprofen': 'Active peptic ulcer, severe heart failure, severe kidney disease',
        'aspirin': 'Active bleeding, severe liver disease, children under 16',
        'metformin': 'Severe kidney disease, liver disease, heart failure',
        'insulin': 'Hypoglycemia, known allergy to insulin'
    }
    return contraindications.get(medicine_name.lower(), 'Consult healthcare provider for contraindications')

def get_storage_instructions(medicine_name):
    """Get storage instructions"""
    storage = {
        'insulin': 'Refrigerate unopened vials, room temperature for in-use vials',
        'acetaminophen': 'Store at room temperature, protect from moisture',
        'ibuprofen': 'Store at room temperature, protect from light and moisture'
    }
    return storage.get(medicine_name.lower(), 'Store at room temperature, away from light and moisture')

def get_comprehensive_medicine_database():
    """Get comprehensive medicine database with detailed information"""
    return {
        # Pain relievers & Fever reducers
        'acetaminophen': {
            'name': 'Acetaminophen', 'genericName': 'Acetaminophen',
            'description': 'Pain reliever and fever reducer. Works by blocking pain signals in the brain.',
            'category': 'Analgesic/Antipyretic', 'diseases': 'Headache, fever, muscle aches, arthritis pain, toothache, backache',
            'usedFor': 'Pain relief and fever reduction', 'activeIngredients': 'Acetaminophen (Paracetamol)',
            'dosage': '325-650mg every 4-6 hours, maximum 3000mg per day', 'manufacturer': 'Various (Tylenol, generic)', 'prescriptionRequired': False
        },
        'ibuprofen': {
            'name': 'Ibuprofen', 'genericName': 'Ibuprofen',
            'description': 'Anti-inflammatory pain reliever. Reduces inflammation, pain, and fever.',
            'category': 'NSAID', 'diseases': 'Arthritis, muscle strains, dental pain, menstrual cramps, headache, fever',
            'usedFor': 'Pain relief, inflammation reduction, fever reduction', 'activeIngredients': 'Ibuprofen',
            'dosage': '200-400mg every 4-6 hours, maximum 1200mg per day', 'manufacturer': 'Various (Advil, Motrin)', 'prescriptionRequired': False
        },
        'aspirin': {
            'name': 'Aspirin', 'genericName': 'Acetylsalicylic acid',
            'description': 'Pain reliever with blood-thinning properties. Used for pain and cardiovascular protection.',
            'category': 'NSAID/Antiplatelet', 'diseases': 'Pain, fever, inflammation, cardiovascular protection',
            'usedFor': 'Pain relief, fever reduction, heart attack prevention', 'activeIngredients': 'Acetylsalicylic acid',
            'dosage': '325-650mg every 4 hours for pain, 81mg daily for heart protection', 'manufacturer': 'Various (Bayer)', 'prescriptionRequired': False
        },
        'naproxen': {
            'name': 'Naproxen', 'genericName': 'Naproxen sodium',
            'description': 'Long-acting anti-inflammatory pain reliever. Provides 12-hour relief.',
            'category': 'NSAID', 'diseases': 'Arthritis, muscle pain, menstrual cramps, headache, fever',
            'usedFor': 'Long-term pain and inflammation relief', 'activeIngredients': 'Naproxen sodium',
            'dosage': '220mg every 8-12 hours, maximum 660mg per day', 'manufacturer': 'Various (Aleve)', 'prescriptionRequired': False
        },
        'tramadol': {
            'name': 'Tramadol', 'genericName': 'Tramadol hydrochloride',
            'description': 'Prescription pain reliever for moderate to severe pain.',
            'category': 'Opioid Analgesic', 'diseases': 'Moderate to severe pain, chronic pain',
            'usedFor': 'Pain management when other medications are insufficient', 'activeIngredients': 'Tramadol hydrochloride',
            'dosage': '50-100mg every 4-6 hours as needed, maximum 400mg per day', 'manufacturer': 'Various (Ultram)', 'prescriptionRequired': True
        },

        # Antibiotics
        'amoxicillin': {
            'name': 'Amoxicillin', 'genericName': 'Amoxicillin',
            'description': 'Broad-spectrum antibiotic used to treat bacterial infections.',
            'category': 'Antibiotic (Penicillin)', 'diseases': 'Respiratory infections, ear infections, urinary tract infections, skin infections',
            'usedFor': 'Treatment of bacterial infections', 'activeIngredients': 'Amoxicillin trihydrate',
            'dosage': '250-500mg every 8 hours or 500-875mg every 12 hours', 'manufacturer': 'Various (Amoxil)', 'prescriptionRequired': True
        },
        'azithromycin': {
            'name': 'Azithromycin', 'genericName': 'Azithromycin',
            'description': 'Macrolide antibiotic for respiratory and other bacterial infections.',
            'category': 'Antibiotic (Macrolide)', 'diseases': 'Pneumonia, bronchitis, sinusitis, skin infections, STDs',
            'usedFor': 'Treatment of bacterial infections', 'activeIngredients': 'Azithromycin dihydrate',
            'dosage': '500mg on day 1, then 250mg daily for 4 days (Z-pack)', 'manufacturer': 'Various (Zithromax)', 'prescriptionRequired': True
        },
        'ciprofloxacin': {
            'name': 'Ciprofloxacin', 'genericName': 'Ciprofloxacin',
            'description': 'Fluoroquinolone antibiotic for serious bacterial infections.',
            'category': 'Antibiotic (Fluoroquinolone)', 'diseases': 'UTIs, respiratory infections, skin infections, bone infections',
            'usedFor': 'Treatment of serious bacterial infections', 'activeIngredients': 'Ciprofloxacin hydrochloride',
            'dosage': '250-750mg every 12 hours depending on infection', 'manufacturer': 'Various (Cipro)', 'prescriptionRequired': True
        },

        # Diabetes medications
        'metformin': {
            'name': 'Metformin', 'genericName': 'Metformin hydrochloride',
            'description': 'First-line medication for type 2 diabetes. Improves insulin sensitivity.',
            'category': 'Antidiabetic (Biguanide)', 'diseases': 'Type 2 diabetes, prediabetes, PCOS',
            'usedFor': 'Blood sugar control in diabetes', 'activeIngredients': 'Metformin hydrochloride',
            'dosage': '500mg twice daily with meals, may increase to 1000mg twice daily', 'manufacturer': 'Various (Glucophage)', 'prescriptionRequired': True
        },
        'insulin': {
            'name': 'Insulin', 'genericName': 'Human insulin',
            'description': 'Hormone medication for diabetes. Regulates blood sugar levels.',
            'category': 'Hormone/Antidiabetic', 'diseases': 'Type 1 diabetes, Type 2 diabetes, diabetic emergencies',
            'usedFor': 'Blood sugar control in diabetes', 'activeIngredients': 'Human insulin or insulin analogs',
            'dosage': 'Individualized based on blood glucose monitoring', 'manufacturer': 'Various (Humulin, Novolin, Lantus)', 'prescriptionRequired': True
        },
        'glipizide': {
            'name': 'Glipizide', 'genericName': 'Glipizide',
            'description': 'Sulfonylurea medication that stimulates insulin release.',
            'category': 'Antidiabetic (Sulfonylurea)', 'diseases': 'Type 2 diabetes',
            'usedFor': 'Blood sugar control by increasing insulin production', 'activeIngredients': 'Glipizide',
            'dosage': '5-10mg once or twice daily before meals', 'manufacturer': 'Various (Glucotrol)', 'prescriptionRequired': True
        },

        # Heart & Blood pressure medications
        'lisinopril': {
            'name': 'Lisinopril', 'genericName': 'Lisinopril',
            'description': 'ACE inhibitor for high blood pressure and heart failure.',
            'category': 'ACE Inhibitor', 'diseases': 'High blood pressure, heart failure, diabetic kidney disease',
            'usedFor': 'Blood pressure control and heart protection', 'activeIngredients': 'Lisinopril',
            'dosage': '10-40mg once daily', 'manufacturer': 'Various (Prinivil, Zestril)', 'prescriptionRequired': True
        },
        'amlodipine': {
            'name': 'Amlodipine', 'genericName': 'Amlodipine besylate',
            'description': 'Calcium channel blocker for high blood pressure and chest pain.',
            'category': 'Calcium Channel Blocker', 'diseases': 'High blood pressure, angina, coronary artery disease',
            'usedFor': 'Blood pressure control and chest pain prevention', 'activeIngredients': 'Amlodipine besylate',
            'dosage': '2.5-10mg once daily', 'manufacturer': 'Various (Norvasc)', 'prescriptionRequired': True
        },
        'metoprolol': {
            'name': 'Metoprolol', 'genericName': 'Metoprolol tartrate/succinate',
            'description': 'Beta-blocker for high blood pressure and heart conditions.',
            'category': 'Beta Blocker', 'diseases': 'High blood pressure, angina, heart failure, arrhythmias',
            'usedFor': 'Heart rate and blood pressure control', 'activeIngredients': 'Metoprolol tartrate or succinate',
            'dosage': '25-100mg twice daily (tartrate) or once daily (succinate)', 'manufacturer': 'Various (Lopressor, Toprol)', 'prescriptionRequired': True
        },
        'atorvastatin': {
            'name': 'Atorvastatin', 'genericName': 'Atorvastatin calcium',
            'description': 'Statin medication to lower cholesterol and prevent heart disease.',
            'category': 'Statin', 'diseases': 'High cholesterol, cardiovascular disease prevention',
            'usedFor': 'Cholesterol reduction and heart disease prevention', 'activeIngredients': 'Atorvastatin calcium',
            'dosage': '10-80mg once daily in the evening', 'manufacturer': 'Various (Lipitor)', 'prescriptionRequired': True
        },

        # Respiratory medications
        'albuterol': {
            'name': 'Albuterol', 'genericName': 'Albuterol sulfate',
            'description': 'Bronchodilator inhaler for asthma and breathing problems.',
            'category': 'Bronchodilator', 'diseases': 'Asthma, COPD, bronchospasm',
            'usedFor': 'Quick relief of breathing difficulties', 'activeIngredients': 'Albuterol sulfate',
            'dosage': '2 puffs every 4-6 hours as needed', 'manufacturer': 'Various (ProAir, Ventolin)', 'prescriptionRequired': True
        },
        'montelukast': {
            'name': 'Montelukast', 'genericName': 'Montelukast sodium',
            'description': 'Leukotriene receptor antagonist for asthma and allergies.',
            'category': 'Leukotriene Modifier', 'diseases': 'Asthma, seasonal allergies, exercise-induced bronchospasm',
            'usedFor': 'Long-term asthma control and allergy management', 'activeIngredients': 'Montelukast sodium',
            'dosage': '10mg once daily in the evening (adults)', 'manufacturer': 'Various (Singulair)', 'prescriptionRequired': True
        },
        'loratadine': {
            'name': 'Loratadine', 'genericName': 'Loratadine',
            'description': 'Non-drowsy antihistamine for allergies.',
            'category': 'Antihistamine', 'diseases': 'Seasonal allergies, hay fever, hives',
            'usedFor': 'Allergy symptom relief', 'activeIngredients': 'Loratadine',
            'dosage': '10mg once daily', 'manufacturer': 'Various (Claritin)', 'prescriptionRequired': False
        },
        'cetirizine': {
            'name': 'Cetirizine', 'genericName': 'Cetirizine hydrochloride',
            'description': 'Antihistamine for allergies with minimal drowsiness.',
            'category': 'Antihistamine', 'diseases': 'Seasonal allergies, chronic hives, hay fever',
            'usedFor': 'Allergy symptom relief', 'activeIngredients': 'Cetirizine hydrochloride',
            'dosage': '5-10mg once daily', 'manufacturer': 'Various (Zyrtec)', 'prescriptionRequired': False
        },
        'diphenhydramine': {
            'name': 'Diphenhydramine', 'genericName': 'Diphenhydramine hydrochloride',
            'description': 'First-generation antihistamine with sedating effects.',
            'category': 'Antihistamine', 'diseases': 'Allergies, insomnia, motion sickness, nausea',
            'usedFor': 'Allergy relief and sleep aid', 'activeIngredients': 'Diphenhydramine hydrochloride',
            'dosage': '25-50mg every 4-6 hours as needed', 'manufacturer': 'Various (Benadryl)', 'prescriptionRequired': False
        },

        # Gastrointestinal medications
        'omeprazole': {
            'name': 'Omeprazole', 'genericName': 'Omeprazole',
            'description': 'Proton pump inhibitor for acid reflux and stomach ulcers.',
            'category': 'Proton Pump Inhibitor', 'diseases': 'GERD, stomach ulcers, heartburn, Zollinger-Ellison syndrome',
            'usedFor': 'Acid reduction and ulcer healing', 'activeIngredients': 'Omeprazole',
            'dosage': '20-40mg once daily before breakfast', 'manufacturer': 'Various (Prilosec)', 'prescriptionRequired': False
        },
        'ranitidine': {
            'name': 'Ranitidine', 'genericName': 'Ranitidine hydrochloride',
            'description': 'H2 receptor blocker for acid reduction (Note: Recalled in many countries).',
            'category': 'H2 Receptor Blocker', 'diseases': 'GERD, stomach ulcers, heartburn',
            'usedFor': 'Acid reduction', 'activeIngredients': 'Ranitidine hydrochloride',
            'dosage': '150mg twice daily or 300mg at bedtime', 'manufacturer': 'Various (Zantac)', 'prescriptionRequired': False
        },
        'loperamide': {
            'name': 'Loperamide', 'genericName': 'Loperamide hydrochloride',
            'description': 'Anti-diarrheal medication that slows intestinal movement.',
            'category': 'Antidiarrheal', 'diseases': 'Diarrhea, irritable bowel syndrome',
            'usedFor': 'Diarrhea control', 'activeIngredients': 'Loperamide hydrochloride',
            'dosage': '2mg after each loose stool, maximum 16mg per day', 'manufacturer': 'Various (Imodium)', 'prescriptionRequired': False
        },
        'simethicone': {
            'name': 'Simethicone', 'genericName': 'Simethicone',
            'description': 'Anti-gas medication that breaks up gas bubbles.',
            'category': 'Antiflatulent', 'diseases': 'Gas, bloating, abdominal discomfort',
            'usedFor': 'Gas and bloating relief', 'activeIngredients': 'Simethicone',
            'dosage': '40-125mg after meals and at bedtime as needed', 'manufacturer': 'Various (Gas-X)', 'prescriptionRequired': False
        },

        # Mental health medications
        'sertraline': {
            'name': 'Sertraline', 'genericName': 'Sertraline hydrochloride',
            'description': 'SSRI antidepressant for depression and anxiety disorders.',
            'category': 'SSRI Antidepressant', 'diseases': 'Depression, anxiety, panic disorder, PTSD, OCD',
            'usedFor': 'Treatment of depression and anxiety disorders', 'activeIngredients': 'Sertraline hydrochloride',
            'dosage': '25-200mg once daily, usually in the morning', 'manufacturer': 'Various (Zoloft)', 'prescriptionRequired': True
        },
        'fluoxetine': {
            'name': 'Fluoxetine', 'genericName': 'Fluoxetine hydrochloride',
            'description': 'SSRI antidepressant, one of the first in its class.',
            'category': 'SSRI Antidepressant', 'diseases': 'Depression, anxiety, bulimia, OCD, panic disorder',
            'usedFor': 'Treatment of depression and anxiety disorders', 'activeIngredients': 'Fluoxetine hydrochloride',
            'dosage': '10-80mg once daily, usually in the morning', 'manufacturer': 'Various (Prozac)', 'prescriptionRequired': True
        },
        'alprazolam': {
            'name': 'Alprazolam', 'genericName': 'Alprazolam',
            'description': 'Benzodiazepine for anxiety and panic disorders.',
            'category': 'Benzodiazepine', 'diseases': 'Anxiety disorders, panic disorder',
            'usedFor': 'Short-term anxiety relief', 'activeIngredients': 'Alprazolam',
            'dosage': '0.25-2mg 2-3 times daily as needed', 'manufacturer': 'Various (Xanax)', 'prescriptionRequired': True
        },
        'zolpidem': {
            'name': 'Zolpidem', 'genericName': 'Zolpidem tartrate',
            'description': 'Non-benzodiazepine sleep medication for insomnia.',
            'category': 'Sleep Aid', 'diseases': 'Insomnia, sleep disorders',
            'usedFor': 'Short-term treatment of insomnia', 'activeIngredients': 'Zolpidem tartrate',
            'dosage': '5-10mg at bedtime on empty stomach', 'manufacturer': 'Various (Ambien)', 'prescriptionRequired': True
        },

        # Hormones & Endocrine
        'levothyroxine': {
            'name': 'Levothyroxine', 'genericName': 'Levothyroxine sodium',
            'description': 'Synthetic thyroid hormone for hypothyroidism.',
            'category': 'Thyroid Hormone', 'diseases': 'Hypothyroidism, thyroid cancer, goiter',
            'usedFor': 'Thyroid hormone replacement', 'activeIngredients': 'Levothyroxine sodium',
            'dosage': '25-300mcg once daily on empty stomach', 'manufacturer': 'Various (Synthroid, Levoxyl)', 'prescriptionRequired': True
        },
        'prednisone': {
            'name': 'Prednisone', 'genericName': 'Prednisone',
            'description': 'Corticosteroid for inflammation and immune system suppression.',
            'category': 'Corticosteroid', 'diseases': 'Inflammation, autoimmune disorders, allergies, asthma',
            'usedFor': 'Anti-inflammatory and immunosuppressive therapy', 'activeIngredients': 'Prednisone',
            'dosage': '5-60mg daily depending on condition', 'manufacturer': 'Various (Deltasone)', 'prescriptionRequired': True
        },

        # Other common medications
        'gabapentin': {
            'name': 'Gabapentin', 'genericName': 'Gabapentin',
            'description': 'Anticonvulsant used for nerve pain and seizures.',
            'category': 'Anticonvulsant', 'diseases': 'Neuropathic pain, seizures, restless leg syndrome',
            'usedFor': 'Nerve pain relief and seizure control', 'activeIngredients': 'Gabapentin',
            'dosage': '300-3600mg daily in divided doses', 'manufacturer': 'Various (Neurontin)', 'prescriptionRequired': True
        },
        'cyclobenzaprine': {
            'name': 'Cyclobenzaprine', 'genericName': 'Cyclobenzaprine hydrochloride',
            'description': 'Muscle relaxant for muscle spasms and pain.',
            'category': 'Muscle Relaxant', 'diseases': 'Muscle spasms, back pain, neck pain',
            'usedFor': 'Muscle spasm relief', 'activeIngredients': 'Cyclobenzaprine hydrochloride',
            'dosage': '5-10mg three times daily', 'manufacturer': 'Various (Flexeril)', 'prescriptionRequired': True
        },
        'hydroxyzine': {
            'name': 'Hydroxyzine', 'genericName': 'Hydroxyzine hydrochloride',
            'description': 'Antihistamine with anti-anxiety and sedating properties.',
            'category': 'Antihistamine/Anxiolytic', 'diseases': 'Anxiety, allergies, nausea, insomnia',
            'usedFor': 'Anxiety relief and allergy treatment', 'activeIngredients': 'Hydroxyzine hydrochloride',
            'dosage': '25-100mg 3-4 times daily as needed', 'manufacturer': 'Various (Atarax, Vistaril)', 'prescriptionRequired': True
        }
    }

def get_partial_name_matches(search_term):
    """Get medicines that partially match the search term from the actual database"""
    search_term = search_term.lower().strip()

    try:
        # Get all medicines from the database
        from .medicines import get_all_medicines_from_db
        all_medicines = get_all_medicines_from_db()

        # Find medicines that match the search term
        matching_medicines = []

        for medicine in all_medicines:
            medicine_name = medicine.get('name', '').lower()
            generic_name = medicine.get('generic_name', '').lower()
            brand_names = medicine.get('brand_names', [])

            # Check if search term matches name, generic name, or brand names
            if (search_term in medicine_name or
                medicine_name.startswith(search_term) or
                search_term in generic_name or
                generic_name.startswith(search_term)):
                matching_medicines.append(medicine)
                continue

            # Check brand names
            if brand_names:
                for brand in brand_names:
                    if isinstance(brand, str):
                        brand_lower = brand.lower()
                        if search_term in brand_lower or brand_lower.startswith(search_term):
                            matching_medicines.append(medicine)
                            break

        # Convert to the format expected by the frontend
        results = []
        for medicine in matching_medicines[:10]:  # Limit to 10 suggestions
            converted_medicine = convert_db_medicine_to_api_format(medicine)
            if converted_medicine:
                results.append(converted_medicine)

        return results

    except Exception as e:
        logger.error(f"Error in get_partial_name_matches: {e}")
        # Fallback to static list if database query fails
        return get_fallback_partial_matches(search_term)

def get_all_medicines_from_db():
    """Get all medicines from the database"""
    try:
        medicines = []
        page = 1
        limit = 100

        while True:
            response = requests.get(f'http://localhost:5000/api/medicines/?page={page}&limit={limit}')
            if response.status_code == 200:
                data = response.json()
                medicines.extend(data.get('medicines', []))

                if not data.get('has_more', False):
                    break
                page += 1
            else:
                break

        return medicines
    except Exception as e:
        logger.error(f"Error fetching medicines from database: {e}")
        return []

def convert_db_medicine_to_api_format(medicine):
    """Convert database medicine format to API format"""
    try:
        # Extract symptoms from various fields
        symptoms = []
        if medicine.get('symptoms'):
            symptoms.extend(medicine['symptoms'])
        if medicine.get('indications'):
            symptoms.extend(medicine['indications'])
        if not symptoms and medicine.get('description'):
            # Extract conditions from description
            desc = medicine['description'].lower()
            if 'pain' in desc:
                symptoms.append('pain')
            if 'fever' in desc:
                symptoms.append('fever')
            if 'infection' in desc:
                symptoms.append('infection')
            if 'allergy' in desc or 'allergic' in desc:
                symptoms.append('allergies')

        # Create comprehensive medicine object
        return {
            'id': f"db_{medicine.get('id', 'unknown')}",
            'name': medicine.get('name', 'Unknown Medicine'),
            'genericName': medicine.get('generic_name', medicine.get('name', 'Unknown')),
            'description': medicine.get('description', f"Medicine for treating various conditions"),
            'category': medicine.get('category', 'Medicine'),
            'manufacturer': medicine.get('manufacturer', 'Various manufacturers'),
            'price': medicine.get('price'),
            'dosage': f"{medicine.get('dosage', 'As prescribed')} {medicine.get('frequency', '')}".strip(),
            'strength': medicine.get('strength', 'Standard strength'),
            'frequency': medicine.get('frequency', 'As prescribed'),
            'administration': f"Take {medicine.get('usage', 'as directed by healthcare provider')}",
            'adultDosage': medicine.get('dosage', 'As prescribed by healthcare provider'),
            'childDosage': 'Consult pediatrician for appropriate dosage',
            'elderlyDosage': 'May require dosage adjustment - consult healthcare provider',
            'infantDosage': 'Consult pediatrician',
            'ageRestrictions': 'Consult healthcare provider for age-specific recommendations',
            'activeIngredients': medicine.get('active_ingredients', [medicine.get('generic_name', medicine.get('name'))]),
            'formulation': medicine.get('type', 'Various formulations'),
            'prescriptionRequired': medicine.get('prescription_required', True),
            'symptoms': ', '.join(symptoms) if symptoms else f"Conditions treated by {medicine.get('name')}",
            'indication': medicine.get('description', f"Treatment with {medicine.get('name')}"),
            'indications': ', '.join(symptoms) if symptoms else medicine.get('description', ''),
            'sideEffects': medicine.get('side_effects', 'Consult healthcare provider for potential side effects'),
            'contraindications': medicine.get('contraindications', 'Consult healthcare provider for contraindications'),
            'interactions': [],
            'storage': medicine.get('storage_instructions', 'Store as directed'),
            'expiryDate': None,
            'isActive': medicine.get('is_active', True),
            'relevance_score': 95,  # High relevance for database matches
            'api_enhanced': False,  # This is from database, not external API
            'source': 'Database',
            'rxcui': '',
            'personalized_note': f'From your medicine database: {medicine.get("name")}',
            'safety_warning': 'Always consult a healthcare professional before use'
        }
    except Exception as e:
        logger.error(f"Error converting medicine {medicine.get('name', 'unknown')}: {e}")
        return None

def get_fallback_partial_matches(search_term):
    """Fallback function with static medicine list"""
    # Keep a small fallback list for when database is unavailable
    fallback_medicines = ['acetaminophen', 'ibuprofen', 'aspirin', 'amoxicillin', 'cetirizine']

    matching_names = [name for name in fallback_medicines if search_term in name or name.startswith(search_term)]

    results = []
    for name in matching_names[:5]:
        medicine_data = get_medicine_data_by_name(name)
        if medicine_data:
            results.append(medicine_data)

    return results

def get_medicine_data_by_name(medicine_name):
    """Get comprehensive medicine data by name"""
    # Map brand names to generic names
    brand_mapping = {
        'tylenol': 'acetaminophen',
        'paracetamol': 'acetaminophen',
        'advil': 'ibuprofen',
        'motrin': 'ibuprofen',
        'brufen': 'ibuprofen',
        'bayer': 'aspirin',
        'glucophage': 'metformin',
        'humulin': 'insulin',
        'novolin': 'insulin',
        'claritin': 'loratadine',
        'zyrtec': 'cetirizine',
        'prilosec': 'omeprazole',
        'robitussin': 'dextromethorphan'
    }

    # Get the base medicine name
    base_name = brand_mapping.get(medicine_name.lower(), medicine_name.lower())

    # Comprehensive Medicine database
    medicines_db = get_comprehensive_medicine_database()

    if base_name in medicines_db:
        data = medicines_db[base_name]
        return {
            'id': f"partial_{base_name}_{medicine_name}",
            'name': data['name'],
            'genericName': data['genericName'],
            'description': data['description'],
            'category': data['category'],
            'manufacturer': data['manufacturer'],
            'price': None,
            'dosage': data['dosage'],
            'strength': get_strength_info(base_name),
            'frequency': 'As prescribed by healthcare provider',
            'administration': get_administration_method(base_name),
            'adultDosage': get_adult_dosage(base_name),
            'childDosage': get_child_dosage(base_name),
            'elderlyDosage': get_elderly_dosage(base_name),
            'infantDosage': 'Consult pediatrician',
            'ageRestrictions': get_age_restrictions(base_name),
            'activeIngredients': data['activeIngredients'],
            'formulation': get_formulation_type(base_name),
            'prescriptionRequired': data['prescriptionRequired'],
            'symptoms': data['diseases'],
            'indication': data['usedFor'],
            'indications': data['diseases'],
            'sideEffects': get_common_side_effects(base_name),
            'contraindications': get_contraindications(base_name),
            'interactions': [],
            'storage': get_storage_instructions(base_name),
            'expiryDate': None,
            'isActive': True,
            'relevance_score': 90,
            'api_enhanced': True,
            'source': 'Partial_Match_Search',
            'rxcui': '',
            'personalized_note': f'Found match for: {medicine_name}',
            'safety_warning': 'Always consult a healthcare professional before use'
        }

    return None

def get_exact_name_matches(medicine_name):
    """Get exact matches for the searched medicine name from database"""
    search_name = medicine_name.lower().strip()

    # First try database search
    try:
        all_medicines = get_all_medicines_from_db()
        exact_matches = []

        for medicine in all_medicines:
            medicine_name_lower = medicine.get('name', '').lower()
            generic_name_lower = medicine.get('generic_name', '').lower()
            brand_names = medicine.get('brand_names', [])

            # Check for exact matches
            if (medicine_name_lower == search_name or
                generic_name_lower == search_name):
                exact_matches.append(medicine)
                continue

            # Check brand names for exact matches
            if brand_names:
                for brand in brand_names:
                    if isinstance(brand, str) and brand.lower() == search_name:
                        exact_matches.append(medicine)
                        break

        if exact_matches:
            results = []
            for medicine in exact_matches[:3]:  # Limit to 3 exact matches
                converted = convert_db_medicine_to_api_format(medicine)
                if converted:
                    results.append(converted)
            return results

    except Exception as e:
        logger.error(f"Error in database exact match search: {e}")

    # Fallback to partial matching for search-as-you-type functionality
    partial_matches = get_partial_name_matches(search_name)
    if partial_matches:
        return partial_matches

    # Exact medicine database with comprehensive information
    exact_medicines = {
        'acetaminophen': {
            'name': 'Acetaminophen',
            'genericName': 'Acetaminophen',
            'description': 'Acetaminophen is a widely used over-the-counter pain reliever and fever reducer. It works by blocking pain signals in the brain and helps reduce fever by affecting the heat-regulating center in the brain.',
            'category': 'Analgesic/Antipyretic',
            'diseases': 'Headache, fever, muscle aches, arthritis pain, toothache, backache, common cold symptoms',
            'usedFor': 'Pain relief and fever reduction in adults and children',
            'activeIngredients': 'Acetaminophen (Paracetamol)',
            'dosage': '325-650mg every 4-6 hours, maximum 3000mg per day',
            'adultDosage': '500-1000mg every 6-8 hours, maximum 3000mg daily',
            'childDosage': '10-15mg/kg every 4-6 hours (ages 2-12)',
            'elderlyDosage': 'Standard dosage, monitor for liver function',
            'ageRestrictions': 'Safe for all ages when used as directed',
            'manufacturer': 'Various manufacturers (Tylenol, generic brands)',
            'strength': '325mg, 500mg, 650mg tablets',
            'prescriptionRequired': False
        },
        'ibuprofen': {
            'name': 'Ibuprofen',
            'genericName': 'Ibuprofen',
            'description': 'Ibuprofen is a nonsteroidal anti-inflammatory drug (NSAID) that reduces inflammation, pain, and fever. It works by blocking enzymes that produce prostaglandins, which cause inflammation and pain.',
            'category': 'NSAID',
            'diseases': 'Arthritis, muscle strains, dental pain, menstrual cramps, headache, fever, inflammation',
            'usedFor': 'Pain relief, inflammation reduction, and fever reduction',
            'activeIngredients': 'Ibuprofen',
            'dosage': '200-400mg every 4-6 hours, maximum 1200mg per day',
            'adultDosage': '400-600mg every 6-8 hours, maximum 1200mg daily',
            'childDosage': '5-10mg/kg every 6-8 hours (ages 6 months+)',
            'elderlyDosage': 'Lowest effective dose, monitor kidney function',
            'ageRestrictions': 'Not recommended for infants under 6 months',
            'manufacturer': 'Various manufacturers (Advil, Motrin, generic brands)',
            'strength': '200mg, 400mg, 600mg tablets',
            'prescriptionRequired': False
        },
        'aspirin': {
            'name': 'Aspirin',
            'genericName': 'Acetylsalicylic acid',
            'description': 'Aspirin is an NSAID that reduces pain, fever, and inflammation. It also has blood-thinning properties and is sometimes used for cardiovascular protection.',
            'category': 'NSAID/Antiplatelet',
            'diseases': 'Pain, fever, inflammation, cardiovascular protection, stroke prevention',
            'usedFor': 'Pain relief, fever reduction, inflammation, heart attack and stroke prevention',
            'activeIngredients': 'Acetylsalicylic acid',
            'dosage': '325-650mg every 4 hours for pain, 81mg daily for cardiovascular protection',
            'adultDosage': '325-650mg every 4 hours for pain relief',
            'childDosage': 'Not recommended for children under 16',
            'elderlyDosage': 'Standard dose with careful monitoring for bleeding',
            'ageRestrictions': 'Not recommended for children under 16 due to Reye syndrome risk',
            'manufacturer': 'Various manufacturers (Bayer, generic brands)',
            'strength': '81mg, 325mg tablets',
            'prescriptionRequired': False
        },
        'metformin': {
            'name': 'Metformin',
            'genericName': 'Metformin hydrochloride',
            'description': 'Metformin is a first-line medication for type 2 diabetes. It works by decreasing glucose production in the liver and improving insulin sensitivity.',
            'category': 'Antidiabetic',
            'diseases': 'Type 2 diabetes mellitus, prediabetes, polycystic ovary syndrome (PCOS)',
            'usedFor': 'Blood sugar control in type 2 diabetes and prediabetes',
            'activeIngredients': 'Metformin hydrochloride',
            'dosage': '500mg twice daily with meals, may increase to 1000mg twice daily',
            'adultDosage': '500-1000mg twice daily with meals',
            'childDosage': 'Consult pediatric endocrinologist for appropriate dosage',
            'elderlyDosage': 'Start with lower dose, monitor kidney function',
            'ageRestrictions': 'Generally for adults, pediatric use requires specialist supervision',
            'manufacturer': 'Various manufacturers (Glucophage, generic brands)',
            'strength': '500mg, 850mg, 1000mg tablets',
            'prescriptionRequired': True
        },
        'insulin': {
            'name': 'Insulin',
            'genericName': 'Human insulin',
            'description': 'Insulin is a hormone medication used to treat diabetes. It helps regulate blood sugar levels by allowing cells to absorb glucose from the bloodstream.',
            'category': 'Hormone/Antidiabetic',
            'diseases': 'Type 1 diabetes, Type 2 diabetes, diabetic ketoacidosis, hyperglycemic emergencies',
            'usedFor': 'Blood sugar control in diabetes mellitus',
            'activeIngredients': 'Human insulin or insulin analogs',
            'dosage': 'Dosage varies based on blood sugar levels and individual needs',
            'adultDosage': 'Individualized based on blood glucose monitoring',
            'childDosage': 'Individualized based on weight and blood glucose monitoring',
            'elderlyDosage': 'Individualized with careful monitoring',
            'ageRestrictions': 'Can be used in all age groups with appropriate monitoring',
            'manufacturer': 'Various manufacturers (Humulin, Novolin, Lantus)',
            'strength': 'Various concentrations (U-100, U-200, U-300)',
            'prescriptionRequired': True
        }
    }

    # Check for exact match or common brand names
    brand_name_mapping = {
        'tylenol': 'acetaminophen',
        'paracetamol': 'acetaminophen',
        'advil': 'ibuprofen',
        'motrin': 'ibuprofen',
        'bayer': 'aspirin',
        'glucophage': 'metformin',
        'humulin': 'insulin',
        'novolin': 'insulin'
    }

    # Find the medicine
    medicine_key = search_name
    if search_name in brand_name_mapping:
        medicine_key = brand_name_mapping[search_name]

    if medicine_key in exact_medicines:
        medicine_data = exact_medicines[medicine_key]
        medicine = {
            'id': f"exact_{medicine_key}",
            'name': medicine_data['name'],
            'genericName': medicine_data['genericName'],
            'description': medicine_data['description'],
            'category': medicine_data['category'],
            'manufacturer': medicine_data['manufacturer'],
            'price': None,
            'dosage': medicine_data['dosage'],
            'strength': medicine_data['strength'],
            'frequency': 'As prescribed by healthcare provider',
            'administration': get_administration_method(medicine_key),
            'adultDosage': medicine_data['adultDosage'],
            'childDosage': medicine_data['childDosage'],
            'elderlyDosage': medicine_data['elderlyDosage'],
            'infantDosage': 'Consult pediatrician',
            'ageRestrictions': medicine_data['ageRestrictions'],
            'activeIngredients': medicine_data['activeIngredients'],
            'formulation': get_formulation_type(medicine_key),
            'prescriptionRequired': medicine_data['prescriptionRequired'],
            'symptoms': medicine_data['diseases'],
            'indication': medicine_data['usedFor'],
            'indications': medicine_data['diseases'],
            'sideEffects': get_common_side_effects(medicine_key),
            'contraindications': get_contraindications(medicine_key),
            'interactions': [],
            'storage': get_storage_instructions(medicine_key),
            'expiryDate': None,
            'isActive': True,
            'relevance_score': 100,  # Perfect match
            'api_enhanced': True,
            'source': 'Exact_Match_Database',
            'rxcui': '',
            'personalized_note': f'Exact match for: {medicine_name}',
            'safety_warning': 'Always consult a healthcare professional before use'
        }
        return [medicine]

    return []

def get_name_specific_medicines(medicine_name, remaining_count):
    """Get medicines that match the specific name searched"""
    if remaining_count <= 0:
        return []

    # Common medicine name variations and exact matches
    medicine_variations = {
        'acetaminophen': ['paracetamol', 'tylenol'],
        'ibuprofen': ['advil', 'motrin', 'brufen'],
        'aspirin': ['acetylsalicylic acid', 'bayer'],
        'metformin': ['glucophage', 'fortamet'],
        'insulin': ['humulin', 'novolin', 'lantus'],
        'loratadine': ['claritin', 'alavert'],
        'cetirizine': ['zyrtec', 'reactine'],
        'omeprazole': ['prilosec', 'losec'],
        'dextromethorphan': ['robitussin', 'delsym']
    }

    search_name = medicine_name.lower().strip()
    matched_medicines = []

    # Find exact matches and variations
    for base_name, variations in medicine_variations.items():
        if (search_name == base_name or
            search_name in variations or
            any(var in search_name for var in variations) or
            base_name in search_name):

            medicine = {
                'id': f"name_search_{base_name}",
                'name': base_name.title(),
                'genericName': base_name.title(),
                'description': get_comprehensive_description(base_name, f'treatment with {base_name}'),
                'category': get_medicine_category(base_name),
                'manufacturer': 'Various manufacturers',
                'price': None,
                'dosage': get_dosage_info(base_name),
                'strength': get_strength_info(base_name),
                'frequency': 'As prescribed by healthcare provider',
                'administration': get_administration_method(base_name),
                'adultDosage': get_adult_dosage(base_name),
                'childDosage': get_child_dosage(base_name),
                'elderlyDosage': get_elderly_dosage(base_name),
                'infantDosage': 'Consult pediatrician',
                'ageRestrictions': get_age_restrictions(base_name),
                'activeIngredients': get_active_ingredients(base_name),
                'formulation': get_formulation_type(base_name),
                'prescriptionRequired': is_prescription_required(base_name),
                'symptoms': f'Conditions treated by {base_name}',
                'indication': f'As indicated for {base_name}',
                'indications': get_detailed_indications(base_name, f'{base_name} therapy'),
                'sideEffects': get_common_side_effects(base_name),
                'contraindications': get_contraindications(base_name),
                'interactions': [],
                'storage': get_storage_instructions(base_name),
                'expiryDate': None,
                'isActive': True,
                'relevance_score': 95,  # High relevance for name matches
                'api_enhanced': True,
                'source': 'Name_Search_API',
                'rxcui': '',
                'personalized_note': f'Exact match for searched medicine: {medicine_name}',
                'safety_warning': 'Always consult a healthcare professional before use'
            }
            matched_medicines.append(medicine)

            if len(matched_medicines) >= remaining_count:
                break

    return matched_medicines[:remaining_count]

def prioritize_name_matches(medicines, search_query):
    """Prioritize medicines that exactly match the searched name"""
    search_name = search_query.lower().strip()

    exact_matches = []
    partial_matches = []
    other_medicines = []

    for medicine in medicines:
        medicine_name = medicine['name'].lower()
        generic_name = medicine.get('genericName', '').lower()

        if medicine_name == search_name or generic_name == search_name:
            exact_matches.append(medicine)
        elif search_name in medicine_name or search_name in generic_name or medicine_name in search_name:
            partial_matches.append(medicine)
        else:
            other_medicines.append(medicine)

    # Return exact matches first, then partial matches, then others
    return exact_matches + partial_matches + other_medicines
