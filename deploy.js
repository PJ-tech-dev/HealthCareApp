#!/usr/bin/env node

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

console.log('🚀 Starting Healthcare Assistant Deployment...\n');

// Step 1: Build the React frontend
console.log('📦 Building React frontend...');
try {
  execSync('npm run build', { 
    cwd: path.join(__dirname, 'client'), 
    stdio: 'inherit' 
  });
  console.log('✅ Frontend build completed\n');
} catch (error) {
  console.error('❌ Frontend build failed:', error.message);
  process.exit(1);
}

// Step 2: Install server dependencies
console.log('📦 Installing server dependencies...');
try {
  execSync('npm install', { 
    cwd: path.join(__dirname, 'server'), 
    stdio: 'inherit' 
  });
  console.log('✅ Server dependencies installed\n');
} catch (error) {
  console.error('❌ Server dependency installation failed:', error.message);
  process.exit(1);
}

// Step 3: Check Firebase project configuration
console.log('🔧 Checking Firebase configuration...');
try {
  const firebaseRc = path.join(__dirname, '.firebaserc');
  if (!fs.existsSync(firebaseRc)) {
    console.log('⚠️  No .firebaserc file found. You need to set up a Firebase project.');
    console.log('   Run: firebase use --add');
    console.log('   Or create a new project: firebase projects:create your-project-id');
    process.exit(1);
  }
  console.log('✅ Firebase configuration found\n');
} catch (error) {
  console.error('❌ Firebase configuration check failed:', error.message);
  process.exit(1);
}

// Step 4: Deploy to Firebase
console.log('🚀 Deploying to Firebase...');
try {
  execSync('firebase deploy', { 
    cwd: __dirname, 
    stdio: 'inherit' 
  });
  console.log('✅ Deployment completed successfully!\n');
} catch (error) {
  console.error('❌ Deployment failed:', error.message);
  process.exit(1);
}

console.log('🎉 Healthcare Assistant deployed successfully!');
console.log('📱 Your app is now live on Firebase Hosting');
console.log('🔗 Check your Firebase console for the live URL');
