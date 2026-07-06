from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from mongoengine import connect, disconnect
from datetime import datetime, timedelta
import os
import logging
from loguru import logger

# Import configuration and models
from config import config
from models import User, Medicine, Doctor

# Import route blueprints
from routes.auth import auth_bp
from routes.medicines import medicines_bp

from routes.doctors import doctors_bp
from routes.users import users_bp
from routes.recommendations import recommendations_bp

def create_app(config_name=None):
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load configuration
    config_name = config_name or os.getenv('FLASK_ENV', 'development')
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    CORS(app, origins=app.config['CORS_ORIGINS'])
    jwt = JWTManager(app)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, app.config['LOG_LEVEL']),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # MongoDB connection
    try:
        connect(
            db=app.config['MONGODB_DB'],
            host=app.config['MONGODB_URI'],
            connect=False  # Don't connect immediately
        )
        logger.info(f"Connected to MongoDB: {app.config['MONGODB_URI']}")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise
    
    # JWT error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'message': 'Token has expired'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({'message': 'Invalid token'}), 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({'message': 'Authorization token is required'}), 401
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(medicines_bp, url_prefix='/api/medicines')

    app.register_blueprint(doctors_bp, url_prefix='/api/doctors')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(recommendations_bp, url_prefix='/api/recommendations')
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        try:
            # Test database connection
            User.objects().limit(1).count()
            db_status = 'connected'
        except Exception as e:
            db_status = f'error: {str(e)}'
            logger.error(f"Database health check failed: {e}")
        
        return jsonify({
            'status': 'OK' if db_status == 'connected' else 'ERROR',
            'timestamp': datetime.utcnow().isoformat(),
            'environment': config_name,
            'database': db_status,
            'version': '2.0.0',
            'python_backend': True
        })
    
    # Root endpoint
    @app.route('/', methods=['GET'])
    def root():
        """Root endpoint"""
        return jsonify({
            'message': 'Healthcare Assistant Python Backend API',
            'version': '2.0.0',
            'status': 'running',
            'endpoints': {
                'health': '/api/health',
                'auth': '/api/auth',
                'medicines': '/api/medicines',

                'doctors': '/api/doctors',
                'users': '/api/users'
            }
        })
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'error': 'Route not found',
            'message': f'The requested URL {request.url} was not found on the server',
            'available_endpoints': [
                '/api/health',
                '/api/auth/login',
                '/api/auth/register',
                '/api/medicines',
                '/api/medicines/recommend',

                '/api/doctors',
                '/api/users/profile'
            ]
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            'error': 'Bad request',
            'message': 'The request could not be understood by the server'
        }), 400
    
    # Request logging middleware
    @app.before_request
    def log_request_info():
        logger.info(f"{request.method} {request.url} - {request.remote_addr}")
    
    @app.after_request
    def log_response_info(response):
        logger.info(f"Response: {response.status_code} for {request.method} {request.url}")
        return response
    
    return app

def initialize_database():
    """Initialize database with sample data"""
    try:
        logger.info("Initializing database with sample data...")
        
        # Check if medicines already exist
        if Medicine.objects().count() == 0:
            from data.sample_medicines import create_sample_medicines
            create_sample_medicines()
            logger.info("Sample medicines created")
        
        # Check if doctors already exist
        if Doctor.objects().count() == 0:
            from data.sample_doctors import create_sample_doctors
            create_sample_doctors()
            logger.info("Sample doctors created")
        
        logger.info("Database initialization completed")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")

if __name__ == '__main__':
    # Create Flask app
    app = create_app()
    
    # Initialize database
    initialize_database()
    
    # Run the application
    logger.info(f"Starting Healthcare Assistant Python Backend on {app.config['HOST']}:{app.config['PORT']}")
    app.run(
        host=app.config['HOST'],
        port=app.config['PORT'],
        debug=app.config['DEBUG']
    )
