from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from loguru import logger

from models import Doctor

doctors_bp = Blueprint('doctors', __name__)

@doctors_bp.route('/', methods=['GET'])
def get_doctors():
    """Get all doctors with optional filtering"""
    try:
        # Get query parameters
        specialization = request.args.get('specialization', '').strip()
        city = request.args.get('city', '').strip()
        search = request.args.get('search', '').strip()
        limit = int(request.args.get('limit', 20))
        page = int(request.args.get('page', 1))
        
        # Build query
        query = Doctor.objects(is_active=True)
        
        if specialization:
            query = query.filter(specialization__icontains=specialization)
        
        if city:
            query = query.filter(city__icontains=city)
        
        if search:
            query = query.filter(
                name__icontains=search
            ) | query.filter(
                specialization__icontains=search
            ) | query.filter(
                clinic_name__icontains=search
            )
        
        # Sort by rating (highest first)
        query = query.order_by('-rating', '-total_reviews')
        
        # Apply pagination
        offset = (page - 1) * limit
        doctors = query.skip(offset).limit(limit)
        
        # Convert to dict
        doctors_data = [doctor.to_dict() for doctor in doctors]
        
        return jsonify({
            'doctors': doctors_data,
            'total': query.count(),
            'page': page,
            'limit': limit,
            'has_more': query.count() > (page * limit)
        }), 200
        
    except Exception as e:
        logger.error(f"Get doctors error: {e}")
        return jsonify({'message': 'Failed to get doctors', 'error': str(e)}), 500

@doctors_bp.route('/<doctor_id>', methods=['GET'])
def get_doctor_details(doctor_id):
    """Get detailed information about a specific doctor"""
    try:
        doctor = Doctor.objects(id=doctor_id, is_active=True).first()
        
        if not doctor:
            return jsonify({'message': 'Doctor not found'}), 404
        
        return jsonify({
            'doctor': doctor.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"Get doctor details error: {e}")
        return jsonify({'message': 'Failed to get doctor details', 'error': str(e)}), 500

@doctors_bp.route('/specializations', methods=['GET'])
def get_specializations():
    """Get all available specializations"""
    try:
        # Get unique specializations
        specializations = Doctor.objects(is_active=True).distinct('specialization')
        
        return jsonify({
            'specializations': sorted(specializations),
            'count': len(specializations)
        }), 200
        
    except Exception as e:
        logger.error(f"Get specializations error: {e}")
        return jsonify({'message': 'Failed to get specializations', 'error': str(e)}), 500

@doctors_bp.route('/cities', methods=['GET'])
def get_cities():
    """Get all available cities"""
    try:
        # Get unique cities
        cities = Doctor.objects(is_active=True).distinct('city')
        
        return jsonify({
            'cities': sorted([city for city in cities if city]),
            'count': len(cities)
        }), 200
        
    except Exception as e:
        logger.error(f"Get cities error: {e}")
        return jsonify({'message': 'Failed to get cities', 'error': str(e)}), 500
