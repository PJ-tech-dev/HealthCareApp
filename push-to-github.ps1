# Healthcare Assistant - GitHub Push Script (PowerShell)
Write-Host "🚀 Healthcare Assistant - GitHub Push Script" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""

# Check if Git is installed
try {
    $gitVersion = git --version
    Write-Host "✅ Git is installed: $gitVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Git is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Git from: https://git-scm.com/download/win" -ForegroundColor Yellow
    Write-Host "Then restart this script" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""

# Check if this is already a Git repository
if (Test-Path ".git") {
    Write-Host "✅ Git repository already initialized" -ForegroundColor Green
} else {
    Write-Host "📦 Initializing Git repository..." -ForegroundColor Yellow
    git init
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to initialize Git repository" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
    Write-Host "✅ Git repository initialized" -ForegroundColor Green
}

Write-Host ""
Write-Host "📁 Adding files to Git..." -ForegroundColor Yellow
git add .
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to add files to Git" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "✅ Files added to Git" -ForegroundColor Green
Write-Host ""

# Check if there are any changes to commit
git diff --cached --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "ℹ️  No changes to commit" -ForegroundColor Blue
} else {
    Write-Host "💾 Creating commit..." -ForegroundColor Yellow
    git commit -m "Healthcare Assistant App - Complete project with AI features, medicine recommendations, and deployment configurations"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to create commit" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
    Write-Host "✅ Commit created" -ForegroundColor Green
}

Write-Host ""
Write-Host "🌐 Setting up GitHub remote..." -ForegroundColor Yellow
$username = Read-Host "Please enter your GitHub username"

# Remove existing origin if it exists
git remote remove origin 2>$null

# Add new origin
git remote add origin "https://github.com/$username/healthcare-assistant.git"
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to add GitHub remote" -ForegroundColor Red
    Write-Host "Make sure you created the repository: healthcare-assistant" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "✅ GitHub remote added" -ForegroundColor Green
Write-Host ""

Write-Host "🚀 Pushing to GitHub..." -ForegroundColor Yellow
Write-Host "Note: You may be prompted for your GitHub credentials" -ForegroundColor Cyan
Write-Host "Use your Personal Access Token as password (not your GitHub password)" -ForegroundColor Cyan
Write-Host ""

git push -u origin main
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to push to GitHub" -ForegroundColor Red
    Write-Host ""
    Write-Host "Possible solutions:" -ForegroundColor Yellow
    Write-Host "1. Make sure you created the repository 'healthcare-assistant' on GitHub" -ForegroundColor White
    Write-Host "2. Use Personal Access Token instead of password" -ForegroundColor White
    Write-Host "3. Check your internet connection" -ForegroundColor White
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "🎉 SUCCESS! Your Healthcare Assistant project is now on GitHub!" -ForegroundColor Green
Write-Host ""
Write-Host "📍 Repository URL: https://github.com/$username/healthcare-assistant" -ForegroundColor Cyan
Write-Host ""
Write-Host "🚀 Next Steps:" -ForegroundColor Yellow
Write-Host "1. Deploy backend to Vercel: https://vercel.com" -ForegroundColor White
Write-Host "2. Setup MongoDB Atlas: https://mongodb.com/atlas" -ForegroundColor White
Write-Host "3. Update frontend API URLs" -ForegroundColor White
Write-Host "4. Test your deployed application" -ForegroundColor White
Write-Host ""
Write-Host "📚 Check these files for deployment guides:" -ForegroundColor Yellow
Write-Host "- VERCEL_DEPLOY_GUIDE.md" -ForegroundColor White
Write-Host "- BACKEND_DEPLOYMENT.md" -ForegroundColor White
Write-Host "- QUICK_DEPLOY.md" -ForegroundColor White
Write-Host ""
Read-Host "Press Enter to exit"
