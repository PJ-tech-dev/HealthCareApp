#!/usr/bin/env python3
"""
Healthcare Assistant Python Backend Setup Script
This script sets up the Python backend with all dependencies and MongoDB integration
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return None

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")

def check_mongodb():
    """Check if MongoDB is running"""
    try:
        import pymongo
        client = pymongo.MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
        client.server_info()
        print("✅ MongoDB is running and accessible")
        return True
    except Exception as e:
        print(f"⚠️ MongoDB connection failed: {e}")
        print("Please ensure MongoDB is installed and running on localhost:27017")
        return False

def create_virtual_environment():
    """Create and activate virtual environment"""
    venv_path = Path("venv")
    
    if venv_path.exists():
        print("✅ Virtual environment already exists")
        return True
    
    result = run_command(f"{sys.executable} -m venv venv", "Creating virtual environment")
    return result is not None

def get_activation_command():
    """Get the correct activation command for the platform"""
    if platform.system() == "Windows":
        return "venv\\Scripts\\activate"
    else:
        return "source venv/bin/activate"

def install_dependencies():
    """Install Python dependencies"""
    # Determine pip command based on platform
    if platform.system() == "Windows":
        pip_cmd = "venv\\Scripts\\pip"
    else:
        pip_cmd = "venv/bin/pip"
    
    # Upgrade pip first
    run_command(f"{pip_cmd} install --upgrade pip", "Upgrading pip")
    
    # Install requirements
    result = run_command(f"{pip_cmd} install -r requirements.txt", "Installing Python dependencies")
    return result is not None

def setup_database():
    """Setup database with sample data"""
    print("\n🔄 Setting up database with sample data...")
    
    # Import here to avoid import errors before dependencies are installed
    try:
        from mongoengine import connect
        from data.sample_medicines import create_sample_medicines
        from data.sample_doctors import create_sample_doctors
        
        # Connect to MongoDB
        connect(db='healthcare_assistant_python', host='mongodb://localhost:27017/')
        
        # Create sample data
        create_sample_medicines()
        create_sample_doctors()
        
        print("✅ Database setup completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
        return False

def create_startup_script():
    """Create startup script for easy running"""
    if platform.system() == "Windows":
        script_content = """@echo off
echo Starting Healthcare Assistant Python Backend...
call venv\\Scripts\\activate
python app.py
pause
"""
        script_name = "start_backend.bat"
    else:
        script_content = """#!/bin/bash
echo "Starting Healthcare Assistant Python Backend..."
source venv/bin/activate
python app.py
"""
        script_name = "start_backend.sh"
    
    with open(script_name, 'w') as f:
        f.write(script_content)
    
    if platform.system() != "Windows":
        os.chmod(script_name, 0o755)
    
    print(f"✅ Created startup script: {script_name}")

def main():
    """Main setup function"""
    print("🚀 Healthcare Assistant Python Backend Setup")
    print("=" * 50)
    
    # Check Python version
    check_python_version()
    
    # Check MongoDB
    mongodb_running = check_mongodb()
    
    # Create virtual environment
    if not create_virtual_environment():
        print("❌ Failed to create virtual environment")
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Setup database (only if MongoDB is running)
    if mongodb_running:
        setup_database()
    else:
        print("⚠️ Skipping database setup - MongoDB not available")
    
    # Create startup script
    create_startup_script()
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Ensure MongoDB is running on localhost:27017")
    print("2. Update .env file with your configuration")
    
    if platform.system() == "Windows":
        print("3. Run: start_backend.bat")
        print("   Or manually: venv\\Scripts\\activate && python app.py")
    else:
        print("3. Run: ./start_backend.sh")
        print("   Or manually: source venv/bin/activate && python app.py")
    
    print("\n🌐 The backend will be available at: http://localhost:5000")
    print("📚 API Documentation: http://localhost:5000/api/health")

if __name__ == "__main__":
    main()
