#!/usr/bin/env node

const fs = require('fs');
const path = require('path');

console.log('🔍 Healthcare Management System - Startup Check\n');

// Check if .env file exists
const envPath = path.join(__dirname, '.env');
const envExamplePath = path.join(__dirname, '.env.example');

if (!fs.existsSync(envPath)) {
  console.log('❌ .env file not found');
  
  if (fs.existsSync(envExamplePath)) {
    console.log('📋 .env.example found');
    console.log('👉 Please copy .env.example to .env and fill in your values:');
    console.log('   cp .env.example .env  (on macOS/Linux)');
    console.log('   copy .env.example .env  (on Windows)');
  } else {
    console.log('⚠️  .env.example not found either');
    console.log('👉 Creating a basic .env file for you...');
    
    const basicEnv = `# Healthcare Management System Environment Variables
# Copy this file to .env and update the values

# Database Configuration
MONGODB_URI=mongodb://localhost:27017/healthcare

# JWT Configuration (IMPORTANT: Change this to a secure secret!)
JWT_SECRET=your_very_secure_jwt_secret_change_this_in_production

# Server Configuration
PORT=5000
NODE_ENV=development

# OpenAI Configuration (optional - for AI features)
OPENAI_API_KEY=your_openai_api_key_here

# Frontend URL (for CORS in production)
# FRONTEND_URL=https://your-frontend-domain.com
`;
    
    fs.writeFileSync(envPath, basicEnv);
    console.log('✅ Created .env file with basic configuration');
  }
  
  console.log('\n⚠️  Please update the values in .env before starting the server!\n');
  process.exit(1);
}

console.log('✅ .env file found');

// Load environment variables
require('dotenv').config();

// Check required environment variables
const required = ['JWT_SECRET', 'MONGODB_URI'];
const missing = required.filter(key => !process.env[key] || process.env[key].includes('your_'));

if (missing.length > 0) {
  console.log('❌ Missing or placeholder values for:');
  missing.forEach(key => {
    console.log(`   - ${key}: ${process.env[key] || '(not set)'}`);
  });
  console.log('\n👉 Please update these values in your .env file\n');
  process.exit(1);
}

console.log('✅ All required environment variables are set');

// Check MongoDB connection
const mongoose = require('mongoose');

console.log('🔌 Testing MongoDB connection...');

mongoose.connect(process.env.MONGODB_URI, {
  serverSelectionTimeoutMS: 5000,
})
.then(() => {
  console.log('✅ MongoDB connection successful');
  console.log('🚀 All checks passed! Server should start successfully.\n');
  console.log('Run: npm start');
  process.exit(0);
})
.catch((error) => {
  console.log('❌ MongoDB connection failed:', error.message);
  console.log('\n💡 Make sure MongoDB is running:');
  console.log('   - Install MongoDB: https://www.mongodb.com/try/download/community');
  console.log('   - Start MongoDB service');
  console.log('   - Or update MONGODB_URI in .env to point to your MongoDB instance\n');
  process.exit(1);
});