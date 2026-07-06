from datetime import datetime
from models import Medicine, WebInfo
from loguru import logger

def create_sample_medicines():
    """Create sample medicines in the database"""
    
    medicines_data = [
        {
            'name': 'Paracetamol',
            'generic_name': 'Acetaminophen',
            'brand_names': ['Tylenol', 'Panadol', 'Crocin'],
            'type': 'tablet',
            'category': 'Pain Relief',
            'description': 'Paracetamol is a pain reliever and fever reducer commonly used to treat headaches, muscle aches, and fever.',
            'dosage': '500mg',
            'usage': 'Take 1-2 tablets every 4-6 hours as needed',
            'frequency': '3-4 times daily',
            'duration': 'As needed, not more than 7 days',
            'symptoms': ['headache', 'fever', 'muscle pain', 'toothache', 'back pain'],
            'indications': ['Pain relief', 'Fever reduction', 'Post-operative pain'],
            'side_effects': 'Rare: nausea, rash, liver damage with overdose',
            'contraindications': 'Severe liver disease, alcohol dependence',
            'warnings': ['Do not exceed 4g per day', 'Avoid alcohol', 'Check other medications for paracetamol'],
            'active_ingredients': ['Paracetamol 500mg'],
            'inactive_ingredients': ['Microcrystalline cellulose', 'Starch', 'Magnesium stearate'],
            'strength': '500mg',
            'price': 25.0,
            'manufacturer': 'GSK',
            'prescription_required': False,
            'pack_size': '10 tablets',
            'expiry_months': 36,
            'storage_instructions': 'Store below 25°C in a dry place'
        },
        {
            'name': 'Ibuprofen',
            'generic_name': 'Ibuprofen',
            'brand_names': ['Advil', 'Brufen', 'Nurofen'],
            'type': 'tablet',
            'category': 'Anti-inflammatory',
            'description': 'Ibuprofen is a nonsteroidal anti-inflammatory drug (NSAID) used to reduce inflammation, pain, and fever.',
            'dosage': '400mg',
            'usage': 'Take 1 tablet every 6-8 hours with food',
            'frequency': '2-3 times daily',
            'duration': 'As needed, not more than 10 days',
            'symptoms': ['headache', 'fever', 'muscle pain', 'arthritis', 'menstrual pain'],
            'indications': ['Pain relief', 'Anti-inflammatory', 'Fever reduction'],
            'side_effects': 'Stomach upset, heartburn, dizziness, increased bleeding risk',
            'contraindications': 'Peptic ulcer, severe heart failure, kidney disease',
            'warnings': ['Take with food', 'Avoid in pregnancy', 'Monitor blood pressure'],
            'active_ingredients': ['Ibuprofen 400mg'],
            'inactive_ingredients': ['Lactose', 'Corn starch', 'Colloidal silicon dioxide'],
            'strength': '400mg',
            'price': 35.0,
            'manufacturer': 'Abbott',
            'prescription_required': False,
            'pack_size': '10 tablets',
            'expiry_months': 24,
            'storage_instructions': 'Store below 30°C, protect from moisture'
        },
        {
            'name': 'Amoxicillin',
            'generic_name': 'Amoxicillin',
            'brand_names': ['Amoxil', 'Augmentin', 'Moxikind'],
            'type': 'capsule',
            'category': 'Antibiotic',
            'description': 'Amoxicillin is a penicillin antibiotic used to treat bacterial infections.',
            'dosage': '500mg',
            'usage': 'Take 1 capsule every 8 hours',
            'frequency': '3 times daily',
            'duration': '5-10 days as prescribed',
            'symptoms': ['bacterial infection', 'respiratory infection', 'urinary tract infection', 'skin infection'],
            'indications': ['Bacterial infections', 'Respiratory tract infections', 'UTI'],
            'side_effects': 'Nausea, diarrhea, rash, allergic reactions',
            'contraindications': 'Penicillin allergy, severe kidney disease',
            'warnings': ['Complete full course', 'Take with food', 'Report allergic reactions'],
            'active_ingredients': ['Amoxicillin 500mg'],
            'inactive_ingredients': ['Gelatin capsule', 'Magnesium stearate', 'Talc'],
            'strength': '500mg',
            'price': 120.0,
            'manufacturer': 'Cipla',
            'prescription_required': True,
            'pack_size': '10 capsules',
            'expiry_months': 24,
            'storage_instructions': 'Store below 25°C in a dry place'
        },
        {
            'name': 'Cetirizine',
            'generic_name': 'Cetirizine Hydrochloride',
            'brand_names': ['Zyrtec', 'Alerid', 'Cetcip'],
            'type': 'tablet',
            'category': 'Antihistamine',
            'description': 'Cetirizine is an antihistamine used to treat allergies and hay fever.',
            'dosage': '10mg',
            'usage': 'Take 1 tablet once daily',
            'frequency': 'Once daily',
            'duration': 'As needed for allergy season',
            'symptoms': ['allergy', 'hay fever', 'runny nose', 'sneezing', 'itching'],
            'indications': ['Allergic rhinitis', 'Urticaria', 'Skin allergies'],
            'side_effects': 'Drowsiness, dry mouth, fatigue, headache',
            'contraindications': 'Severe kidney disease, pregnancy (consult doctor)',
            'warnings': ['May cause drowsiness', 'Avoid alcohol', 'Use caution when driving'],
            'active_ingredients': ['Cetirizine Hydrochloride 10mg'],
            'inactive_ingredients': ['Lactose', 'Microcrystalline cellulose', 'Hypromellose'],
            'strength': '10mg',
            'price': 45.0,
            'manufacturer': 'Dr. Reddy\'s',
            'prescription_required': False,
            'pack_size': '10 tablets',
            'expiry_months': 36,
            'storage_instructions': 'Store below 30°C, protect from light'
        },
        {
            'name': 'Omeprazole',
            'generic_name': 'Omeprazole',
            'brand_names': ['Prilosec', 'Omez', 'Losec'],
            'type': 'capsule',
            'category': 'Acid Reducer',
            'description': 'Omeprazole is a proton pump inhibitor used to treat acid reflux and stomach ulcers.',
            'dosage': '20mg',
            'usage': 'Take 1 capsule before breakfast',
            'frequency': 'Once daily',
            'duration': '2-8 weeks as prescribed',
            'symptoms': ['acid reflux', 'heartburn', 'stomach pain', 'ulcer', 'GERD'],
            'indications': ['GERD', 'Peptic ulcer', 'Zollinger-Ellison syndrome'],
            'side_effects': 'Headache, nausea, diarrhea, stomach pain',
            'contraindications': 'Hypersensitivity to omeprazole',
            'warnings': ['Take before meals', 'Long-term use may affect bone health', 'Monitor magnesium levels'],
            'active_ingredients': ['Omeprazole 20mg'],
            'inactive_ingredients': ['Enteric coating', 'Mannitol', 'Sodium lauryl sulfate'],
            'strength': '20mg',
            'price': 85.0,
            'manufacturer': 'AstraZeneca',
            'prescription_required': False,
            'pack_size': '14 capsules',
            'expiry_months': 24,
            'storage_instructions': 'Store below 25°C, protect from moisture'
        },
        {
            'name': 'Azithromycin',
            'generic_name': 'Azithromycin',
            'brand_names': ['Zithromax', 'Azee', 'Azithral'],
            'type': 'tablet',
            'category': 'Antibiotic',
            'description': 'Azithromycin is a macrolide antibiotic used to treat bacterial infections.',
            'dosage': '500mg',
            'usage': 'Take 1 tablet daily for 3 days',
            'frequency': 'Once daily',
            'duration': '3-5 days as prescribed',
            'symptoms': ['respiratory infection', 'throat infection', 'skin infection', 'pneumonia'],
            'indications': ['Respiratory tract infections', 'Skin infections', 'STDs'],
            'side_effects': 'Nausea, diarrhea, stomach pain, headache',
            'contraindications': 'Liver disease, heart rhythm disorders',
            'warnings': ['Complete full course', 'Monitor heart rhythm', 'Avoid antacids'],
            'active_ingredients': ['Azithromycin 500mg'],
            'inactive_ingredients': ['Lactose', 'Corn starch', 'Magnesium stearate'],
            'strength': '500mg',
            'price': 150.0,
            'manufacturer': 'Pfizer',
            'prescription_required': True,
            'pack_size': '3 tablets',
            'expiry_months': 24,
            'storage_instructions': 'Store below 30°C in original packaging'
        }
    ]
    
    try:
        for medicine_data in medicines_data:
            # Check if medicine already exists
            existing = Medicine.objects(name=medicine_data['name']).first()
            if existing:
                logger.info(f"Medicine {medicine_data['name']} already exists, skipping...")
                continue
            
            # Create web info
            web_info = WebInfo(
                search_query=f"{medicine_data['name']} medicine information",
                additional_uses=get_additional_uses(medicine_data['name']),
                interactions=get_drug_interactions(medicine_data['name']),
                alternatives=get_alternatives(medicine_data['name']),
                web_sources=[
                    f"https://www.drugs.com/search.php?searchterm={medicine_data['name'].replace(' ', '+')}",
                    f"https://www.webmd.com/search/search_results/default.aspx?query={medicine_data['name'].replace(' ', '+')}",
                    f"https://medlineplus.gov/druginfo/meds/search.html?query={medicine_data['name'].replace(' ', '+')}"
                ],
                scraped_at=datetime.utcnow()
            )
            
            # Create medicine
            medicine = Medicine(
                **medicine_data,
                web_info=web_info,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            medicine.save()
            logger.info(f"Created medicine: {medicine.name}")
        
        logger.info("Sample medicines created successfully")
        
    except Exception as e:
        logger.error(f"Error creating sample medicines: {e}")
        raise

def get_additional_uses(medicine_name):
    """Get additional uses for medicines"""
    uses_map = {
        'Paracetamol': ['Pain relief', 'Fever reduction', 'Headache', 'Muscle pain', 'Dental pain'],
        'Ibuprofen': ['Anti-inflammatory', 'Pain relief', 'Fever reduction', 'Arthritis', 'Menstrual pain'],
        'Amoxicillin': ['Bacterial infections', 'Respiratory infections', 'Urinary tract infections', 'Skin infections'],
        'Cetirizine': ['Allergies', 'Hay fever', 'Skin reactions', 'Itching', 'Hives'],
        'Omeprazole': ['Acid reflux', 'Heartburn', 'Stomach ulcers', 'GERD', 'Gastritis'],
        'Azithromycin': ['Respiratory infections', 'Skin infections', 'Throat infections', 'Pneumonia']
    }
    return uses_map.get(medicine_name, ['General therapeutic use'])

def get_drug_interactions(medicine_name):
    """Get drug interactions for medicines"""
    interactions_map = {
        'Paracetamol': ['Warfarin (blood thinner)', 'Alcohol (liver damage risk)', 'Phenytoin'],
        'Ibuprofen': ['Blood thinners', 'ACE inhibitors', 'Diuretics', 'Lithium'],
        'Amoxicillin': ['Oral contraceptives', 'Methotrexate', 'Allopurinol'],
        'Cetirizine': ['Alcohol', 'CNS depressants', 'Theophylline'],
        'Omeprazole': ['Clopidogrel', 'Digoxin', 'Iron supplements', 'Ketoconazole'],
        'Azithromycin': ['Warfarin', 'Digoxin', 'Ergot alkaloids', 'Antacids']
    }
    return interactions_map.get(medicine_name, ['Consult healthcare provider for interactions'])

def get_alternatives(medicine_name):
    """Get alternative medicines"""
    alternatives_map = {
        'Paracetamol': ['Ibuprofen', 'Aspirin', 'Naproxen'],
        'Ibuprofen': ['Paracetamol', 'Aspirin', 'Diclofenac', 'Naproxen'],
        'Amoxicillin': ['Azithromycin', 'Cephalexin', 'Doxycycline', 'Ciprofloxacin'],
        'Cetirizine': ['Loratadine', 'Fexofenadine', 'Diphenhydramine', 'Chlorpheniramine'],
        'Omeprazole': ['Lansoprazole', 'Esomeprazole', 'Pantoprazole', 'Ranitidine'],
        'Azithromycin': ['Amoxicillin', 'Cephalexin', 'Doxycycline', 'Clarithromycin']
    }
    return alternatives_map.get(medicine_name, ['Consult healthcare provider for alternatives'])
