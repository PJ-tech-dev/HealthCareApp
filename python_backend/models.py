from mongoengine import Document, EmbeddedDocument, fields
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import uuid

class User(Document):
    """User model for authentication and profile management"""
    id = fields.StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    username = fields.StringField(required=True, unique=True, max_length=50)
    email = fields.EmailField(required=True, unique=True)
    password_hash = fields.StringField(required=True)
    
    # Profile Information
    name = fields.StringField(max_length=100)
    phone = fields.StringField(max_length=20)
    date_of_birth = fields.DateTimeField()
    gender = fields.StringField(choices=['male', 'female', 'other', 'prefer-not-to-say'])
    
    # Medical Information
    blood_type = fields.StringField(choices=['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-', 'unknown'])
    height = fields.FloatField()  # in cm
    weight = fields.FloatField()  # in kg
    
    # Health Data
    chronic_conditions = fields.ListField(fields.StringField())
    allergies = fields.ListField(fields.StringField())
    current_medications = fields.ListField(fields.StringField())
    past_surgeries = fields.ListField(fields.StringField())
    family_history = fields.ListField(fields.StringField())
    
    # Lifestyle Information
    smoking_status = fields.StringField(choices=['never', 'former', 'current'])
    alcohol_consumption = fields.StringField(choices=['never', 'rarely', 'occasionally', 'regularly'])
    exercise_frequency = fields.StringField(choices=['never', 'rarely', 'sometimes', 'regularly', 'daily'])
    diet_type = fields.StringField(choices=['omnivore', 'vegetarian', 'vegan', 'other'])
    sleep_hours = fields.IntField(min_value=0, max_value=24)
    stress_level = fields.StringField(choices=['low', 'moderate', 'high'])
    
    # Emergency Contact
    emergency_contact_name = fields.StringField(max_length=100)
    emergency_contact_phone = fields.StringField(max_length=20)
    emergency_contact_relation = fields.StringField(max_length=50)
    
    # Preferences
    preferred_language = fields.StringField(default='en')
    notification_preferences = fields.DictField()
    
    # Timestamps
    created_at = fields.DateTimeField(default=datetime.utcnow)
    updated_at = fields.DateTimeField(default=datetime.utcnow)
    last_login = fields.DateTimeField()
    
    # Account Status
    is_active = fields.BooleanField(default=True)
    is_verified = fields.BooleanField(default=False)
    role = fields.StringField(choices=['user', 'admin', 'doctor'], default='user')
    
    meta = {
        'collection': 'users',
        'indexes': ['username', 'email', 'created_at']
    }
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert user to dictionary (excluding sensitive data)"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'name': self.name,
            'phone': self.phone,
            'date_of_birth': self.date_of_birth.isoformat() if self.date_of_birth else None,
            'gender': self.gender,
            'blood_type': self.blood_type,
            'height': self.height,
            'weight': self.weight,
            'chronic_conditions': self.chronic_conditions,
            'allergies': self.allergies,
            'current_medications': self.current_medications,
            'past_surgeries': self.past_surgeries,
            'family_history': self.family_history,
            'smoking_status': self.smoking_status,
            'alcohol_consumption': self.alcohol_consumption,
            'exercise_frequency': self.exercise_frequency,
            'diet_type': self.diet_type,
            'sleep_hours': self.sleep_hours,
            'stress_level': self.stress_level,
            'emergency_contact_name': self.emergency_contact_name,
            'emergency_contact_phone': self.emergency_contact_phone,
            'emergency_contact_relation': self.emergency_contact_relation,
            'preferred_language': self.preferred_language,
            'notification_preferences': self.notification_preferences,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'role': self.role
        }

class WebInfo(EmbeddedDocument):
    """Embedded document for web-scraped medicine information"""
    search_query = fields.StringField()
    additional_uses = fields.ListField(fields.StringField())
    interactions = fields.ListField(fields.StringField())
    alternatives = fields.ListField(fields.StringField())
    web_sources = fields.ListField(fields.StringField())
    scraped_at = fields.DateTimeField(default=datetime.utcnow)

class Medicine(Document):
    """Medicine model with comprehensive information"""
    id = fields.StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    name = fields.StringField(required=True, max_length=200)
    generic_name = fields.StringField(max_length=200)
    brand_names = fields.ListField(fields.StringField())
    
    # Basic Information
    type = fields.StringField(choices=['tablet', 'capsule', 'syrup', 'injection', 'cream', 'drops', 'inhaler'])
    category = fields.StringField(max_length=100)
    description = fields.StringField()
    
    # Dosage and Usage
    dosage = fields.StringField()
    usage = fields.StringField()
    frequency = fields.StringField()
    duration = fields.StringField()
    
    # Medical Information
    symptoms = fields.ListField(fields.StringField())
    indications = fields.ListField(fields.StringField())
    side_effects = fields.StringField()
    contraindications = fields.StringField()
    warnings = fields.ListField(fields.StringField())
    
    # Composition
    active_ingredients = fields.ListField(fields.StringField())
    inactive_ingredients = fields.ListField(fields.StringField())
    strength = fields.StringField()
    
    # Commercial Information
    price = fields.FloatField()
    manufacturer = fields.StringField()
    prescription_required = fields.BooleanField(default=False)
    pack_size = fields.StringField()
    expiry_months = fields.IntField()
    storage_instructions = fields.StringField()
    
    # Web-scraped Information
    web_info = fields.EmbeddedDocumentField(WebInfo)
    
    # Metadata
    created_at = fields.DateTimeField(default=datetime.utcnow)
    updated_at = fields.DateTimeField(default=datetime.utcnow)
    is_active = fields.BooleanField(default=True)
    
    # Search and Analytics
    search_count = fields.IntField(default=0)
    recommendation_count = fields.IntField(default=0)
    
    meta = {
        'collection': 'medicines',
        'indexes': ['name', 'generic_name', 'category', 'symptoms', 'created_at']
    }
    
    def to_dict(self):
        """Convert medicine to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'generic_name': self.generic_name,
            'brand_names': self.brand_names,
            'type': self.type,
            'category': self.category,
            'description': self.description,
            'dosage': self.dosage,
            'usage': self.usage,
            'frequency': self.frequency,
            'duration': self.duration,
            'symptoms': self.symptoms,
            'indications': self.indications,
            'side_effects': self.side_effects,
            'contraindications': self.contraindications,
            'warnings': self.warnings,
            'active_ingredients': self.active_ingredients,
            'inactive_ingredients': self.inactive_ingredients,
            'strength': self.strength,
            'price': self.price,
            'manufacturer': self.manufacturer,
            'prescription_required': self.prescription_required,
            'pack_size': self.pack_size,
            'expiry_months': self.expiry_months,
            'storage_instructions': self.storage_instructions,
            'web_info': self.web_info.to_mongo() if self.web_info else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'is_active': self.is_active,
            'search_count': self.search_count,
            'recommendation_count': self.recommendation_count
        }

class MedicineInfo(EmbeddedDocument):
    """Embedded document for medicine information in alerts"""
    medicine_id = fields.StringField()
    name = fields.StringField()
    dosage = fields.StringField()
    frequency = fields.StringField()
    symptoms = fields.StringField()
    side_effects = fields.StringField()
    contraindications = fields.StringField()
    relevance_score = fields.IntField()
    web_info = fields.DictField()


class Doctor(Document):
    """Doctor model for recommendations"""
    id = fields.StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    name = fields.StringField(required=True, max_length=100)
    specialization = fields.StringField(required=True)
    qualifications = fields.ListField(fields.StringField())

    # Contact Information
    phone = fields.StringField()
    email = fields.EmailField()
    clinic_name = fields.StringField()
    address = fields.StringField()
    city = fields.StringField()
    state = fields.StringField()
    pincode = fields.StringField()

    # Professional Information
    experience_years = fields.IntField()
    consultation_fee = fields.FloatField()
    languages = fields.ListField(fields.StringField())

    # Availability
    available_days = fields.ListField(fields.StringField())
    consultation_hours = fields.StringField()

    # Ratings and Reviews
    rating = fields.FloatField(min_value=0, max_value=5)
    total_reviews = fields.IntField(default=0)

    # Metadata
    created_at = fields.DateTimeField(default=datetime.utcnow)
    updated_at = fields.DateTimeField(default=datetime.utcnow)
    is_active = fields.BooleanField(default=True)
    is_verified = fields.BooleanField(default=False)

    meta = {
        'collection': 'doctors',
        'indexes': ['specialization', 'city', 'rating', 'created_at']
    }

    def to_dict(self):
        """Convert doctor to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'specialization': self.specialization,
            'qualifications': self.qualifications,
            'phone': self.phone,
            'email': self.email,
            'clinic_name': self.clinic_name,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'pincode': self.pincode,
            'experience_years': self.experience_years,
            'consultation_fee': self.consultation_fee,
            'languages': self.languages,
            'available_days': self.available_days,
            'consultation_hours': self.consultation_hours,
            'rating': self.rating,
            'total_reviews': self.total_reviews,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'is_active': self.is_active,
            'is_verified': self.is_verified
        }

class RecommendationCard(Document):
    """Model for storing medicine recommendation cards"""
    id = fields.StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = fields.StringField(required=True)

    # Input Information
    symptoms_input = fields.StringField(required=True)
    symptoms_parsed = fields.ListField(fields.StringField())
    user_profile_snapshot = fields.DictField()

    # Recommendation Results
    recommended_medicines = fields.ListField(fields.DictField())
    symptom_analysis = fields.DictField()
    total_medicines_found = fields.IntField(default=0)

    # Enhancement Data
    relevance_scores = fields.DictField()  # medicine_id -> score
    personalization_notes = fields.DictField()  # medicine_id -> note
    safety_warnings = fields.DictField()  # medicine_id -> warning
    web_enhancement_data = fields.DictField()

    # User Interaction
    user_feedback = fields.StringField(choices=['helpful', 'not_helpful', 'partially_helpful'])
    selected_medicines = fields.ListField(fields.StringField())  # medicine IDs user selected
    dismissed_medicines = fields.ListField(fields.StringField())  # medicine IDs user dismissed

    # Metadata
    search_context = fields.StringField()  # 'emergency', 'routine', 'follow_up'
    recommendation_type = fields.StringField(choices=['symptom_based', 'condition_based', 'preventive'], default='symptom_based')
    confidence_score = fields.FloatField(min_value=0, max_value=1)

    # Timestamps
    created_at = fields.DateTimeField(default=datetime.utcnow)
    updated_at = fields.DateTimeField(default=datetime.utcnow)
    accessed_at = fields.DateTimeField(default=datetime.utcnow)

    # Analytics
    view_count = fields.IntField(default=1)
    share_count = fields.IntField(default=0)

    meta = {
        'collection': 'recommendation_cards',
        'indexes': ['user_id', 'symptoms_input', 'created_at', 'confidence_score']
    }

    def to_dict(self):
        """Convert recommendation card to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'symptoms_input': self.symptoms_input,
            'symptoms_parsed': self.symptoms_parsed,
            'user_profile_snapshot': self.user_profile_snapshot,
            'recommended_medicines': self.recommended_medicines,
            'symptom_analysis': self.symptom_analysis,
            'total_medicines_found': self.total_medicines_found,
            'relevance_scores': self.relevance_scores,
            'personalization_notes': self.personalization_notes,
            'safety_warnings': self.safety_warnings,
            'web_enhancement_data': self.web_enhancement_data,
            'user_feedback': self.user_feedback,
            'selected_medicines': self.selected_medicines,
            'dismissed_medicines': self.dismissed_medicines,
            'search_context': self.search_context,
            'recommendation_type': self.recommendation_type,
            'confidence_score': self.confidence_score,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'accessed_at': self.accessed_at.isoformat() if self.accessed_at else None,
            'view_count': self.view_count,
            'share_count': self.share_count
        }

class UserInteraction(Document):
    """Model for tracking user interactions with recommendations"""
    id = fields.StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = fields.StringField(required=True)
    recommendation_card_id = fields.StringField(required=True)
    medicine_id = fields.StringField()

    # Interaction Details
    interaction_type = fields.StringField(choices=[
        'view', 'select', 'dismiss', 'add_to_alerts', 'share',
        'rate', 'report_side_effect', 'mark_taken', 'request_alternative'
    ], required=True)

    interaction_data = fields.DictField()  # Additional data based on interaction type
    rating = fields.IntField(min_value=1, max_value=5)
    feedback_text = fields.StringField()

    # Context
    device_type = fields.StringField(choices=['mobile', 'desktop', 'tablet'])
    location_context = fields.StringField()  # 'home', 'pharmacy', 'doctor_office'

    # Timestamps
    created_at = fields.DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'user_interactions',
        'indexes': ['user_id', 'recommendation_card_id', 'medicine_id', 'interaction_type', 'created_at']
    }

    def to_dict(self):
        """Convert user interaction to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'recommendation_card_id': self.recommendation_card_id,
            'medicine_id': self.medicine_id,
            'interaction_type': self.interaction_type,
            'interaction_data': self.interaction_data,
            'rating': self.rating,
            'feedback_text': self.feedback_text,
            'device_type': self.device_type,
            'location_context': self.location_context,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class SmartSuggestion(Document):
    """Model for AI-powered medicine suggestions based on patterns"""
    id = fields.StringField(primary_key=True, default=lambda: str(uuid.uuid4()))

    # Pattern Information
    symptom_pattern = fields.ListField(fields.StringField())
    user_demographics = fields.DictField()  # age_range, gender, conditions
    seasonal_context = fields.StringField()  # 'winter', 'summer', 'monsoon', 'all'

    # Suggestion Data
    suggested_medicines = fields.ListField(fields.DictField())
    confidence_level = fields.FloatField(min_value=0, max_value=1)
    success_rate = fields.FloatField(min_value=0, max_value=1)  # Based on user feedback

    # Learning Data
    based_on_interactions = fields.IntField(default=0)  # Number of interactions this is based on
    last_updated = fields.DateTimeField(default=datetime.utcnow)

    # Metadata
    suggestion_type = fields.StringField(choices=['pattern_based', 'collaborative', 'content_based'], default='pattern_based')
    is_active = fields.BooleanField(default=True)

    meta = {
        'collection': 'smart_suggestions',
        'indexes': ['symptom_pattern', 'confidence_level', 'success_rate', 'is_active']
    }

    def to_dict(self):
        """Convert smart suggestion to dictionary"""
        return {
            'id': self.id,
            'symptom_pattern': self.symptom_pattern,
            'user_demographics': self.user_demographics,
            'seasonal_context': self.seasonal_context,
            'suggested_medicines': self.suggested_medicines,
            'confidence_level': self.confidence_level,
            'success_rate': self.success_rate,
            'based_on_interactions': self.based_on_interactions,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None,
            'suggestion_type': self.suggestion_type,
            'is_active': self.is_active
        }
