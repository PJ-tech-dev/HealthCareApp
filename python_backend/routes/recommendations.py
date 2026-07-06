from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from loguru import logger
import asyncio
from collections import defaultdict

from models import (
    Medicine, User, RecommendationCard, UserInteraction,
    SmartSuggestion, WebInfo
)
from routes.medicines import MedicineWebScraper, calculate_relevance_score, generate_personalized_note, generate_safety_warning
from services.medicine_api_service import medicine_api_service

recommendations_bp = Blueprint('recommendations', __name__)

class IntelligentRecommendationEngine:
    """AI-powered recommendation engine with learning capabilities"""
    
    def __init__(self):
        self.scraper = MedicineWebScraper()
    
    async def create_enhanced_recommendation_card(self, user_id, symptoms, user_profile, context='routine'):
        """Create a comprehensive recommendation card with AI enhancements"""
        try:
            # Parse symptoms
            symptoms_list = [s.strip().lower() for s in symptoms.split(',')]
            
            # Get base medicine recommendations
            medicines = await self._get_base_recommendations(symptoms_list)
            
            # Enhance with AI and web data
            enhanced_medicines = []
            relevance_scores = {}
            personalization_notes = {}
            safety_warnings = {}
            web_enhancement_data = {}
            
            for medicine in medicines:
                # Calculate relevance score
                relevance_score = calculate_relevance_score(medicine, symptoms_list)
                relevance_scores[str(medicine.id)] = relevance_score
                
                # Generate personalized notes
                personal_note = generate_personalized_note(medicine, user_profile)
                if personal_note:
                    personalization_notes[str(medicine.id)] = personal_note
                
                # Generate safety warnings
                safety_warning = generate_safety_warning(medicine, user_profile)
                if safety_warning:
                    safety_warnings[str(medicine.id)] = safety_warning
                
                # Enhance with web data
                if not medicine.web_info:
                    web_info = await self.scraper.enhance_medicine_info(medicine)
                    if web_info:
                        medicine.web_info = web_info
                        medicine.save()
                
                # Store web enhancement data
                if medicine.web_info:
                    web_enhancement_data[str(medicine.id)] = {
                        'additional_uses': medicine.web_info.additional_uses,
                        'interactions': medicine.web_info.interactions,
                        'alternatives': medicine.web_info.alternatives,
                        'web_sources': medicine.web_info.web_sources
                    }
                
                # Add to enhanced medicines
                medicine_data = medicine.to_dict()
                medicine_data['relevance_score'] = relevance_score
                medicine_data['personalized_note'] = personal_note
                medicine_data['safety_warning'] = safety_warning
                enhanced_medicines.append(medicine_data)
            
            # Sort by relevance score
            enhanced_medicines.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            # Generate symptom analysis
            symptom_analysis = await self._generate_symptom_analysis(symptoms, symptoms_list)
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(enhanced_medicines, user_profile)
            
            # Create recommendation card
            recommendation_card = RecommendationCard(
                user_id=user_id,
                symptoms_input=symptoms,
                symptoms_parsed=symptoms_list,
                user_profile_snapshot=user_profile,
                recommended_medicines=enhanced_medicines,
                symptom_analysis=symptom_analysis,
                total_medicines_found=len(enhanced_medicines),
                relevance_scores=relevance_scores,
                personalization_notes=personalization_notes,
                safety_warnings=safety_warnings,
                web_enhancement_data=web_enhancement_data,
                search_context=context,
                confidence_score=confidence_score,
                created_at=datetime.utcnow()
            )
            
            recommendation_card.save()
            
            # Learn from this recommendation for future suggestions
            await self._update_learning_patterns(symptoms_list, enhanced_medicines, user_profile)
            
            return recommendation_card
            
        except Exception as e:
            logger.error(f"Error creating recommendation card: {e}")
            raise
    
    async def _get_base_recommendations(self, symptoms_list):
        """Get base medicine recommendations from database"""
        # Build query for symptom matching
        query = Medicine.objects(is_active=True)
        
        # Create symptom-based queries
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
        
        return list(medicines)
    
    async def _generate_symptom_analysis(self, original_symptoms, symptoms_list):
        """Generate comprehensive symptom analysis"""
        from routes.medicines import get_possible_causes, get_general_treatment
        
        return {
            'search_query': f"{original_symptoms} symptoms causes treatment",
            'possible_causes': get_possible_causes(original_symptoms),
            'general_treatment': get_general_treatment(original_symptoms),
            'when_to_see_doctor': [
                'Symptoms persist for more than 3 days',
                'Symptoms worsen despite treatment',
                'Severe or unusual symptoms develop',
                'You have underlying health conditions',
                'You experience allergic reactions'
            ],
            'web_sources': [
                f"https://www.mayoclinic.org/search/search-results?q={original_symptoms.replace(' ', '+')}",
                f"https://www.healthline.com/search?q1={original_symptoms.replace(' ', '+')}",
                f"https://www.webmd.com/search/search_results/default.aspx?query={original_symptoms.replace(' ', '+')}"
            ],
            'severity_indicators': self._get_severity_indicators(symptoms_list),
            'related_symptoms': self._get_related_symptoms(symptoms_list)
        }
    
    def _get_severity_indicators(self, symptoms_list):
        """Get severity indicators for symptoms"""
        high_severity = ['chest pain', 'difficulty breathing', 'severe headache', 'high fever', 'blood']
        medium_severity = ['persistent cough', 'severe pain', 'vomiting', 'dizziness']
        
        severity = 'low'
        for symptom in symptoms_list:
            if any(severe in symptom for severe in high_severity):
                severity = 'high'
                break
            elif any(medium in symptom for medium in medium_severity):
                severity = 'medium'
        
        return {
            'level': severity,
            'indicators': [s for s in symptoms_list if any(indicator in s for indicator in high_severity + medium_severity)]
        }
    
    def _get_related_symptoms(self, symptoms_list):
        """Get related symptoms that might develop"""
        related_map = {
            'headache': ['nausea', 'sensitivity to light', 'neck stiffness'],
            'fever': ['chills', 'sweating', 'fatigue', 'body aches'],
            'cough': ['sore throat', 'runny nose', 'chest congestion'],
            'stomach pain': ['nausea', 'vomiting', 'diarrhea', 'bloating']
        }
        
        related = []
        for symptom in symptoms_list:
            for key, values in related_map.items():
                if key in symptom:
                    related.extend(values)
        
        return list(set(related))
    
    def _calculate_confidence_score(self, medicines, user_profile):
        """Calculate confidence score for recommendations"""
        if not medicines:
            return 0.0
        
        # Base confidence on relevance scores
        avg_relevance = sum(m.get('relevance_score', 0) for m in medicines) / len(medicines)
        confidence = min(avg_relevance / 30.0, 1.0)  # Normalize to 0-1
        
        # Boost confidence if user profile is complete
        if user_profile:
            profile_completeness = sum([
                bool(user_profile.get('age')),
                bool(user_profile.get('chronic_conditions')),
                bool(user_profile.get('allergies')),
                bool(user_profile.get('current_medications'))
            ]) / 4.0
            confidence = min(confidence + (profile_completeness * 0.2), 1.0)
        
        return round(confidence, 2)
    
    async def _update_learning_patterns(self, symptoms_list, medicines, user_profile):
        """Update learning patterns for future recommendations"""
        try:
            # Create or update smart suggestion patterns
            pattern_key = sorted(symptoms_list)
            
            # Check if pattern exists
            existing_suggestion = SmartSuggestion.objects(symptom_pattern=pattern_key).first()
            
            if existing_suggestion:
                # Update existing pattern
                existing_suggestion.based_on_interactions += 1
                existing_suggestion.last_updated = datetime.utcnow()
                existing_suggestion.save()
            else:
                # Create new pattern
                user_demographics = {}
                if user_profile:
                    user_demographics = {
                        'age_range': self._get_age_range(user_profile.get('age')),
                        'gender': user_profile.get('gender'),
                        'has_conditions': bool(user_profile.get('chronic_conditions'))
                    }
                
                smart_suggestion = SmartSuggestion(
                    symptom_pattern=pattern_key,
                    user_demographics=user_demographics,
                    suggested_medicines=[{
                        'medicine_id': str(m['id']),
                        'name': m['name'],
                        'relevance_score': m['relevance_score']
                    } for m in medicines[:3]],  # Top 3 medicines
                    confidence_level=0.7,
                    success_rate=0.8,  # Initial success rate
                    based_on_interactions=1,
                    suggestion_type='pattern_based'
                )
                smart_suggestion.save()
                
        except Exception as e:
            logger.error(f"Error updating learning patterns: {e}")
    
    def _get_age_range(self, age):
        """Get age range category"""
        if not age:
            return 'unknown'
        
        age = int(age)
        if age < 18:
            return 'child'
        elif age < 30:
            return 'young_adult'
        elif age < 50:
            return 'adult'
        elif age < 65:
            return 'middle_aged'
        else:
            return 'senior'

# Initialize the recommendation engine
recommendation_engine = IntelligentRecommendationEngine()

@recommendations_bp.route('/create', methods=['POST'])
@jwt_required()
def create_recommendation_card():
    """Create a new recommendation card with AI enhancements"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data.get('symptoms'):
            return jsonify({'message': 'Symptoms are required'}), 400
        
        symptoms = data['symptoms'].strip()
        user_profile = data.get('userProfile', {})
        context = data.get('context', 'routine')
        
        logger.info(f"Creating recommendation card for user {user_id}: symptoms='{symptoms}'")
        
        # Create enhanced recommendation card with API integration

        # Parse symptoms
        symptoms_list = [s.strip().lower() for s in symptoms.split(',')]

        logger.info(f"Creating enhanced recommendation for symptoms: {symptoms_list}")

        # Get enhanced medicine suggestions from API service (synchronous version)
        try:
            api_suggestions = medicine_api_service.get_enhanced_medicine_suggestions_sync(symptoms_list, user_profile)
            logger.info(f"API suggestions received: {api_suggestions.get('total_suggestions', 0)} medicines")

        except Exception as e:
            logger.error(f"Error getting API suggestions: {e}")
            api_suggestions = {
                'suggested_medicines': [],
                'total_suggestions': 0,
                'api_enhanced_count': 0,
                'drug_interactions': {}
            }

        # Get medicines from database using Q objects for proper query combination
        from mongoengine import Q

        # Build query using Q objects
        query_conditions = []
        for symptom in symptoms_list:
            query_conditions.append(
                Q(symptoms__icontains=symptom) |
                Q(name__icontains=symptom) |
                Q(description__icontains=symptom)
            )

        if query_conditions:
            # Combine all conditions with OR
            combined_condition = query_conditions[0]
            for condition in query_conditions[1:]:
                combined_condition = combined_condition | condition

            db_medicines = Medicine.objects(Q(is_active=True) & combined_condition).limit(5)
        else:
            db_medicines = Medicine.objects(is_active=True).limit(5)

        logger.info(f"Found {len(db_medicines)} medicines in database")

        # Enhance database medicines
        enhanced_medicines = []
        relevance_scores = {}
        personalization_notes = {}
        safety_warnings = {}

        # Process database medicines
        for medicine in db_medicines:
            relevance_score = calculate_relevance_score(medicine, symptoms_list)
            relevance_scores[str(medicine.id)] = relevance_score

            personal_note = generate_personalized_note(medicine, user_profile)
            if personal_note:
                personalization_notes[str(medicine.id)] = personal_note

            safety_warning = generate_safety_warning(medicine, user_profile)
            if safety_warning:
                safety_warnings[str(medicine.id)] = safety_warning

            medicine_data = medicine.to_dict()
            medicine_data['relevance_score'] = relevance_score
            medicine_data['personalized_note'] = personal_note
            medicine_data['safety_warning'] = safety_warning
            medicine_data['source'] = 'database'
            enhanced_medicines.append(medicine_data)

        # Add API-suggested medicines
        api_medicines = api_suggestions.get('suggested_medicines', [])
        for api_medicine in api_medicines:
            # Check if this medicine is not already in our database results
            if not any(m['name'].lower() == api_medicine['name'].lower() for m in enhanced_medicines):
                # Create enhanced medicine data from API suggestion
                enhanced_api_medicine = {
                    'id': f"api_{api_medicine['name'].replace(' ', '_').lower()}",
                    'name': api_medicine['name'],
                    'genericName': api_medicine.get('generic_name', api_medicine['name']),
                    'description': f"Suggested for {api_medicine.get('indication', 'symptoms')}",
                    'category': 'API Suggested',
                    'relevance_score': api_medicine.get('relevance_score', 70),
                    'personalized_note': f"Recommended based on symptom analysis",
                    'safety_warning': 'Consult healthcare provider before use',
                    'source': api_medicine.get('source', 'API'),
                    'api_enhanced': True,
                    'indication': api_medicine.get('indication', ''),
                    'rxcui': api_medicine.get('rxcui', ''),
                    'manufacturer': api_medicine.get('manufacturer', ''),
                    'indications': api_medicine.get('indications', ''),
                    'prescriptionRequired': True  # Default to true for API suggestions
                }

                # Add to relevance scores and notes
                relevance_scores[enhanced_api_medicine['id']] = enhanced_api_medicine['relevance_score']
                personalization_notes[enhanced_api_medicine['id']] = enhanced_api_medicine['personalized_note']
                safety_warnings[enhanced_api_medicine['id']] = enhanced_api_medicine['safety_warning']

                enhanced_medicines.append(enhanced_api_medicine)

        # Sort by relevance score
        enhanced_medicines.sort(key=lambda x: x['relevance_score'], reverse=True)

        logger.info(f"Total enhanced medicines: {len(enhanced_medicines)} (DB: {len(db_medicines)}, API: {len(api_medicines)})")

        # Create enhanced symptom analysis
        symptom_analysis = {
            'symptoms_analyzed': symptoms_list,
            'total_api_suggestions': api_suggestions.get('total_suggestions', 0),
            'api_enhanced_count': api_suggestions.get('api_enhanced_count', 0),
            'drug_interactions': api_suggestions.get('drug_interactions', {}),
            'enhancement_timestamp': api_suggestions.get('enhancement_timestamp', datetime.now().isoformat()),
            'confidence_factors': [
                f"Analyzed {len(symptoms_list)} symptoms",
                f"Found {len(db_medicines)} database matches",
                f"Enhanced with {len(api_medicines)} API suggestions",
                f"Checked drug interactions for top medicines"
            ]
        }

        # Calculate enhanced confidence score
        confidence_score = 0.6  # Base confidence
        if len(enhanced_medicines) > 0:
            confidence_score += 0.2
        if api_suggestions.get('api_enhanced_count', 0) > 0:
            confidence_score += 0.1
        if user_profile:
            confidence_score += 0.1
        confidence_score = min(confidence_score, 1.0)

        # Create recommendation card with API enhancement data
        recommendation_card = RecommendationCard(
            user_id=user_id,
            symptoms_input=symptoms,
            symptoms_parsed=symptoms_list,
            user_profile_snapshot=user_profile,
            recommended_medicines=enhanced_medicines,
            symptom_analysis=symptom_analysis,
            total_medicines_found=len(enhanced_medicines),
            relevance_scores=relevance_scores,
            personalization_notes=personalization_notes,
            safety_warnings=safety_warnings,
            web_enhancement_data={
                'api_suggestions': api_suggestions,
                'drug_interactions': api_suggestions.get('drug_interactions', {}),
                'enhancement_sources': ['RxNav', 'OpenFDA', 'Internal Database']
            },
            search_context=context,
            confidence_score=confidence_score,
            created_at=datetime.utcnow()
        )

        recommendation_card.save()
        
        return jsonify({
            'message': 'Recommendation card created successfully',
            'recommendation_card': recommendation_card.to_dict()
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating recommendation card: {e}")
        return jsonify({'message': 'Failed to create recommendation card', 'error': str(e)}), 500

@recommendations_bp.route('/', methods=['GET'])
@jwt_required()
def get_recommendation_cards():
    """Get user's recommendation cards with filtering"""
    try:
        user_id = get_jwt_identity()

        # Get query parameters
        limit = int(request.args.get('limit', 20))
        page = int(request.args.get('page', 1))
        search = request.args.get('search', '').strip()
        context = request.args.get('context', '').strip()

        # Build query
        query = RecommendationCard.objects(user_id=user_id)

        if search:
            query = query.filter(symptoms_input__icontains=search)

        if context:
            query = query.filter(search_context=context)

        # Sort by creation date (newest first)
        query = query.order_by('-created_at')

        # Apply pagination
        offset = (page - 1) * limit
        cards = query.skip(offset).limit(limit)

        # Convert to dict and add summary info
        cards_data = []
        for card in cards:
            card_data = card.to_dict()
            card_data['summary'] = {
                'top_medicine': card.recommended_medicines[0]['name'] if card.recommended_medicines else None,
                'medicine_count': len(card.recommended_medicines),
                'confidence_level': 'High' if card.confidence_score > 0.8 else 'Medium' if card.confidence_score > 0.5 else 'Low'
            }
            cards_data.append(card_data)

        return jsonify({
            'recommendation_cards': cards_data,
            'total': query.count(),
            'page': page,
            'limit': limit,
            'has_more': query.count() > (page * limit)
        }), 200

    except Exception as e:
        logger.error(f"Error getting recommendation cards: {e}")
        return jsonify({'message': 'Failed to get recommendation cards', 'error': str(e)}), 500

@recommendations_bp.route('/<card_id>', methods=['GET'])
@jwt_required()
def get_recommendation_card(card_id):
    """Get a specific recommendation card with enhanced details"""
    try:
        user_id = get_jwt_identity()

        # Find the card
        card = RecommendationCard.objects(id=card_id, user_id=user_id).first()
        if not card:
            return jsonify({'message': 'Recommendation card not found'}), 404

        # Update access tracking
        card.accessed_at = datetime.utcnow()
        card.view_count += 1
        card.save()

        # Get related suggestions
        related_suggestions = SmartSuggestion.objects(
            symptom_pattern__in=[card.symptoms_parsed]
        ).limit(3)

        card_data = card.to_dict()
        card_data['related_suggestions'] = [s.to_dict() for s in related_suggestions]

        return jsonify({
            'recommendation_card': card_data
        }), 200

    except Exception as e:
        logger.error(f"Error getting recommendation card: {e}")
        return jsonify({'message': 'Failed to get recommendation card', 'error': str(e)}), 500

@recommendations_bp.route('/<card_id>/interact', methods=['POST'])
@jwt_required()
def record_interaction():
    """Record user interaction with recommendation card"""
    try:
        user_id = get_jwt_identity()
        card_id = request.view_args['card_id']
        data = request.get_json()

        # Validate required fields
        if not data.get('interaction_type'):
            return jsonify({'message': 'Interaction type is required'}), 400

        # Find the card
        card = RecommendationCard.objects(id=card_id, user_id=user_id).first()
        if not card:
            return jsonify({'message': 'Recommendation card not found'}), 404

        # Create interaction record
        interaction = UserInteraction(
            user_id=user_id,
            recommendation_card_id=card_id,
            medicine_id=data.get('medicine_id'),
            interaction_type=data['interaction_type'],
            interaction_data=data.get('interaction_data', {}),
            rating=data.get('rating'),
            feedback_text=data.get('feedback_text'),
            device_type=data.get('device_type', 'desktop'),
            location_context=data.get('location_context', 'home')
        )
        interaction.save()

        # Update card based on interaction
        if data['interaction_type'] == 'select' and data.get('medicine_id'):
            if data['medicine_id'] not in card.selected_medicines:
                card.selected_medicines.append(data['medicine_id'])
        elif data['interaction_type'] == 'dismiss' and data.get('medicine_id'):
            if data['medicine_id'] not in card.dismissed_medicines:
                card.dismissed_medicines.append(data['medicine_id'])
        elif data['interaction_type'] == 'rate':
            card.user_feedback = data.get('feedback_rating', 'helpful')

        card.updated_at = datetime.utcnow()
        card.save()

        logger.info(f"Recorded interaction: {data['interaction_type']} for card {card_id}")

        return jsonify({
            'message': 'Interaction recorded successfully',
            'interaction': interaction.to_dict()
        }), 201

    except Exception as e:
        logger.error(f"Error recording interaction: {e}")
        return jsonify({'message': 'Failed to record interaction', 'error': str(e)}), 500

@recommendations_bp.route('/suggestions', methods=['GET'])
@jwt_required()
def get_smart_suggestions():
    """Get AI-powered smart suggestions based on user patterns"""
    try:
        user_id = get_jwt_identity()

        # Get user's recent recommendation patterns
        recent_cards = RecommendationCard.objects(user_id=user_id).order_by('-created_at').limit(5)

        # Extract common symptom patterns
        symptom_patterns = []
        for card in recent_cards:
            symptom_patterns.extend(card.symptoms_parsed)

        # Get smart suggestions based on patterns
        suggestions = SmartSuggestion.objects(
            symptom_pattern__in=symptom_patterns,
            is_active=True
        ).order_by('-confidence_level', '-success_rate').limit(10)

        suggestions_data = []
        for suggestion in suggestions:
            suggestion_data = suggestion.to_dict()
            suggestion_data['relevance_reason'] = f"Based on {suggestion.based_on_interactions} similar cases"
            suggestions_data.append(suggestion_data)

        return jsonify({
            'smart_suggestions': suggestions_data,
            'total': len(suggestions_data),
            'based_on_patterns': len(set(symptom_patterns))
        }), 200

    except Exception as e:
        logger.error(f"Error getting smart suggestions: {e}")
        return jsonify({'message': 'Failed to get smart suggestions', 'error': str(e)}), 500

@recommendations_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_recommendation_analytics():
    """Get analytics for user's recommendation history"""
    try:
        user_id = get_jwt_identity()

        # Get user's recommendation cards
        cards = RecommendationCard.objects(user_id=user_id)

        # Calculate analytics
        total_cards = cards.count()
        if total_cards == 0:
            return jsonify({
                'analytics': {
                    'total_recommendations': 0,
                    'most_common_symptoms': [],
                    'success_rate': 0,
                    'average_confidence': 0
                }
            }), 200

        # Most common symptoms
        symptom_counts = defaultdict(int)
        confidence_scores = []
        feedback_counts = defaultdict(int)

        for card in cards:
            for symptom in card.symptoms_parsed:
                symptom_counts[symptom] += 1
            confidence_scores.append(card.confidence_score or 0)
            if card.user_feedback:
                feedback_counts[card.user_feedback] += 1

        # Sort symptoms by frequency
        most_common_symptoms = sorted(symptom_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        # Calculate success rate
        helpful_feedback = feedback_counts.get('helpful', 0) + feedback_counts.get('partially_helpful', 0)
        total_feedback = sum(feedback_counts.values())
        success_rate = (helpful_feedback / total_feedback * 100) if total_feedback > 0 else 0

        # Average confidence
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0

        analytics = {
            'total_recommendations': total_cards,
            'most_common_symptoms': [{'symptom': s, 'count': c} for s, c in most_common_symptoms],
            'success_rate': round(success_rate, 1),
            'average_confidence': round(avg_confidence, 2),
            'feedback_distribution': dict(feedback_counts),
            'recent_activity': cards.order_by('-created_at').limit(5).count()
        }

        return jsonify({'analytics': analytics}), 200

    except Exception as e:
        logger.error(f"Error getting recommendation analytics: {e}")
        return jsonify({'message': 'Failed to get analytics', 'error': str(e)}), 500
