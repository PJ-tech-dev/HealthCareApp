import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # MongoDB Configuration
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/healthcare_assistant_python')
    MONGODB_DB = os.getenv('MONGODB_DB', 'healthcare_assistant_python')
    
    # JWT Configuration
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-super-secret-jwt-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = 7 * 24 * 60 * 60  # 7 days in seconds
    
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-super-secret-flask-key')
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    # API Keys for external services
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    
    # External Medicine APIs
    DRUGS_COM_API_KEY = os.getenv('DRUGS_COM_API_KEY', '')
    MEDLINE_API_KEY = os.getenv('MEDLINE_API_KEY', '')
    
    # Web Scraping Configuration
    USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    REQUEST_TIMEOUT = 30
    
    # Medicine Data Sources
    MEDICINE_SOURCES = {
        'drugs_com': 'https://www.drugs.com',
        'webmd': 'https://www.webmd.com',
        'medlineplus': 'https://medlineplus.gov',
        'mayoclinic': 'https://www.mayoclinic.org',
        'healthline': 'https://www.healthline.com'
    }
    
    # Server Configuration
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    
    # CORS Configuration
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'healthcare_backend.log')

class DevelopmentConfig(Config):
    DEBUG = True
    MONGODB_URI = 'mongodb://localhost:27017/healthcare_assistant_dev'

class ProductionConfig(Config):
    DEBUG = False
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/healthcare_assistant_prod')

class TestingConfig(Config):
    TESTING = True
    MONGODB_URI = 'mongodb://localhost:27017/healthcare_assistant_test'

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
