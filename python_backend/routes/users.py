from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from loguru import logger

from models import User

users_bp = Blueprint('users', __name__)

@users_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_user_profile():
    """Get current user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.objects(id=user_id).first()
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        return jsonify(user.to_dict()), 200
        
    except Exception as e:
        logger.error(f"Get user profile error: {e}")
        return jsonify({'message': 'Failed to get profile', 'error': str(e)}), 500

@users_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_user_profile():
    """Update current user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.objects(id=user_id).first()
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        data = request.get_json()
        
        # Update allowed fields
        allowed_fields = [
            'name', 'phone', 'date_of_birth', 'gender', 'blood_type',
            'height', 'weight', 'chronic_conditions', 'allergies',
            'current_medications', 'past_surgeries', 'family_history',
            'smoking_status', 'alcohol_consumption', 'exercise_frequency',
            'diet_type', 'sleep_hours', 'stress_level', 'emergency_contact_name',
            'emergency_contact_phone', 'emergency_contact_relation',
            'preferred_language', 'notification_preferences'
        ]
        
        for field in allowed_fields:
            if field in data:
                if field == 'date_of_birth' and data[field]:
                    try:
                        setattr(user, field, datetime.fromisoformat(data[field].replace('Z', '+00:00')))
                    except ValueError:
                        return jsonify({'message': f'Invalid date format for {field}'}), 400
                else:
                    setattr(user, field, data[field])
        
        user.updated_at = datetime.utcnow()
        user.save()
        
        logger.info(f"Profile updated for user: {user.username}")
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"Update user profile error: {e}")
        return jsonify({'message': 'Failed to update profile', 'error': str(e)}), 500

@users_bp.route('/health-summary', methods=['GET'])
@jwt_required()
def get_health_summary():
    """Get user health summary for AI chatbot"""
    try:
        user_id = get_jwt_identity()
        user = User.objects(id=user_id).first()
        
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        # Create health summary
        health_summary = {
            'basic_info': {
                'name': user.name,
                'age': calculate_age(user.date_of_birth) if user.date_of_birth else None,
                'gender': user.gender,
                'blood_type': user.blood_type
            },
            'physical_metrics': {
                'height': user.height,
                'weight': user.weight,
                'bmi': calculate_bmi(user.height, user.weight) if user.height and user.weight else None
            },
            'medical_history': {
                'chronic_conditions': user.chronic_conditions or [],
                'allergies': user.allergies or [],
                'current_medications': user.current_medications or [],
                'past_surgeries': user.past_surgeries or [],
                'family_history': user.family_history or []
            },
            'lifestyle': {
                'smoking_status': user.smoking_status,
                'alcohol_consumption': user.alcohol_consumption,
                'exercise_frequency': user.exercise_frequency,
                'diet_type': user.diet_type,
                'sleep_hours': user.sleep_hours,
                'stress_level': user.stress_level
            },
            'emergency_contact': {
                'name': user.emergency_contact_name,
                'phone': user.emergency_contact_phone,
                'relation': user.emergency_contact_relation
            }
        }
        
        return jsonify(health_summary), 200
        
    except Exception as e:
        logger.error(f"Get health summary error: {e}")
        return jsonify({'message': 'Failed to get health summary', 'error': str(e)}), 500

def calculate_age(birth_date):
    """Calculate age from birth date"""
    if not birth_date:
        return None
    
    today = datetime.utcnow().date()
    birth_date = birth_date.date() if hasattr(birth_date, 'date') else birth_date
    
    age = today.year - birth_date.year
    if today.month < birth_date.month or (today.month == birth_date.month and today.day < birth_date.day):
        age -= 1
    
    return age

def calculate_bmi(height_cm, weight_kg):
    """Calculate BMI from height and weight"""
    if not height_cm or not weight_kg or height_cm <= 0 or weight_kg <= 0:
        return None
    
    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2)
    return round(bmi, 1)
