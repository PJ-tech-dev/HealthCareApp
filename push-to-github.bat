@echo off
echo 🚀 Healthcare Assistant - GitHub Push Script
echo ============================================
echo.

REM Check if Git is installed
git --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Git is not installed or not in PATH
    echo Please install Git from: https://git-scm.com/download/win
    echo Then restart this script
    pause
    exit /b 1
)

echo ✅ Git is installed
echo.

REM Check if this is already a Git repository
if exist .git (
    echo ✅ Git repository already initialized
) else (
    echo 📦 Initializing Git repository...
    git init
    if %errorlevel% neq 0 (
        echo ❌ Failed to initialize Git repository
        pause
        exit /b 1
    )
    echo ✅ Git repository initialized
)

echo.
echo 📁 Adding files to Git...
git add .
if %errorlevel% neq 0 (
    echo ❌ Failed to add files to Git
    pause
    exit /b 1
)

echo ✅ Files added to Git
echo.

REM Check if there are any changes to commit
git diff --cached --quiet
if %errorlevel% equ 0 (
    echo ℹ️  No changes to commit
) else (
    echo 💾 Creating commit...
    git commit -m "Healthcare Assistant App - Complete project with AI features, medicine recommendations, and deployment configurations"
    if %errorlevel% neq 0 (
        echo ❌ Failed to create commit
        pause
        exit /b 1
    )
    echo ✅ Commit created
)

echo.
echo 🌐 Setting up GitHub remote...
echo Please enter your GitHub username:
set /p username=Username: 

REM Remove existing origin if it exists
git remote remove origin >nul 2>&1

REM Add new origin
git remote add origin https://github.com/%username%/healthcare-assistant.git
if %errorlevel% neq 0 (
    echo ❌ Failed to add GitHub remote
    echo Make sure you created the repository: healthcare-assistant
    pause
    exit /b 1
)

echo ✅ GitHub remote added
echo.

echo 🚀 Pushing to GitHub...
echo Note: You may be prompted for your GitHub credentials
echo Use your Personal Access Token as password (not your GitHub password)
echo.

git push -u origin main
if %errorlevel% neq 0 (
    echo ❌ Failed to push to GitHub
    echo.
    echo Possible solutions:
    echo 1. Make sure you created the repository 'healthcare-assistant' on GitHub
    echo 2. Use Personal Access Token instead of password
    echo 3. Check your internet connection
    echo.
    pause
    exit /b 1
)

echo.
echo 🎉 SUCCESS! Your Healthcare Assistant project is now on GitHub!
echo.
echo 📍 Repository URL: https://github.com/%username%/healthcare-assistant
echo.
echo 🚀 Next Steps:
echo 1. Deploy backend to Vercel: https://vercel.com
echo 2. Setup MongoDB Atlas: https://mongodb.com/atlas
echo 3. Update frontend API URLs
echo 4. Test your deployed application
echo.
echo 📚 Check these files for deployment guides:
echo - VERCEL_DEPLOY_GUIDE.md
echo - BACKEND_DEPLOYMENT.md
echo - QUICK_DEPLOY.md
echo.
pause
