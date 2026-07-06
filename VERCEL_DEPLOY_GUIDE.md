# 🚀 Vercel Deployment Guide - Healthcare Assistant Backend

## 📋 Pre-Deployment Checklist

✅ **Files Created for Vercel:**
- `vercel.json` - Vercel configuration
- `api/index.js` - Serverless function entry point
- `api/package.json` - Dependencies for API
- All server routes and models in `/server` directory

## 🌐 Web-Based Deployment (Recommended)

### Step 1: Access Vercel Dashboard
1. Go to [vercel.com](https://vercel.com) (already opened)
2. Sign up/Login with GitHub account
3. Click "New Project"

### Step 2: Import Repository
1. **Import Git Repository**
2. **Select your healthcare-assistant repository**
3. **Configure Project Settings:**
   - **Project Name**: `healthcare-assistant-api`
   - **Framework Preset**: `Other`
   - **Root Directory**: `./` (leave as root)
   - **Build Command**: Leave empty
   - **Output Directory**: Leave empty
   - **Install Command**: `npm install`

### Step 3: Environment Variables
Click "Environment Variables" and add:

```
NODE_ENV=production
JWT_SECRET=d140af27e2f27fa4416bda3fbd9057f6cb688dadd10b11c8076682bb418245249d3cb27bf03de8b12bbcbbc4555a9a15b08392fd5e9c46e47f86ada97c615122
MONGODB_URI=mongodb://localhost:27017/healthcare_assistant
```

**Important**: Replace `MONGODB_URI` with your MongoDB Atlas connection string:
```
mongodb+srv://username:password@cluster.mongodb.net/healthcare_assistant?retryWrites=true&w=majority
```

### Step 4: Deploy
1. Click "Deploy"
2. Wait for deployment to complete
3. Get your deployment URL (e.g., `https://healthcare-assistant-api.vercel.app`)

## 🗄️ MongoDB Atlas Setup (Required)

### Step 1: Create MongoDB Atlas Account
1. Go to [mongodb.com/atlas](https://mongodb.com/atlas)
2. Sign up for free account
3. Create new cluster (M0 Sandbox - Free)

### Step 2: Configure Database Access
1. **Database Access** → Create database user
   - Username: `healthapp`
   - Password: Generate secure password
   - Database User Privileges: Read and write to any database

### Step 3: Configure Network Access
1. **Network Access** → Add IP Address
2. **Add Current IP Address** or **Allow Access from Anywhere** (`0.0.0.0/0`)

### Step 4: Get Connection String
1. **Clusters** → Connect → Connect your application
2. **Choose driver**: Node.js
3. **Copy connection string**
4. **Replace** `<password>` with your database user password
5. **Replace** `<dbname>` with `healthcare_assistant`

### Step 5: Update Vercel Environment Variables
1. Go to Vercel project dashboard
2. **Settings** → **Environment Variables**
3. **Edit** `MONGODB_URI` with your Atlas connection string

## 🔄 Update Frontend Configuration

### Step 1: Get Backend URL
After Vercel deployment, you'll get a URL like:
`https://healthcare-assistant-api.vercel.app`

### Step 2: Update Frontend Environment
Edit `client/.env.production`:
```env
REACT_APP_API_BASE_URL=https://healthcare-assistant-api.vercel.app
REACT_APP_AI_SERVICE_URL=https://healthcare-assistant-api.vercel.app
GENERATE_SOURCEMAP=false
```

### Step 3: Redeploy Frontend
```bash
cd client
npm run build
cd ..
firebase deploy --only hosting
```

## ✅ Testing Your Deployment

### Test Backend Endpoints:
1. **Health Check**: `https://your-vercel-url.vercel.app/api/health`
2. **Medicines**: `https://your-vercel-url.vercel.app/api/medicines`
3. **Root**: `https://your-vercel-url.vercel.app/`

### Test Full Application:
1. Open: `https://healthcare-assistant-app.web.app`
2. Navigate to **Medicine Recommendations**
3. Search for "paracetamol" - should show results from database
4. Test **AI Chat** functionality

## 🎯 Expected Results

### ✅ Successful Deployment:
- **Backend URL**: `https://healthcare-assistant-api.vercel.app`
- **Frontend URL**: `https://healthcare-assistant-app.web.app`
- **Database**: MongoDB Atlas connected
- **API Endpoints**: All working and returning data

### 🔍 Verification Steps:
1. **API Health**: Returns `{"status":"OK",...}`
2. **Medicines Endpoint**: Returns array of medicines
3. **Frontend Integration**: Medicine search works
4. **Database Connection**: Shows "connected" in health check

## 🚨 Troubleshooting

### Common Issues:

#### 1. **Build Failures**
- Check Node.js version (should be 18.x)
- Verify all dependencies in package.json
- Check Vercel build logs

#### 2. **Database Connection Errors**
- Verify MongoDB Atlas connection string
- Check network access settings (allow 0.0.0.0/0)
- Ensure database user has proper permissions

#### 3. **CORS Errors**
- Verify frontend domain is in CORS configuration
- Check environment variables are set correctly

#### 4. **Function Timeout**
- Vercel free tier has 10s timeout limit
- Optimize database queries
- Consider upgrading to Pro plan for 60s timeout

### Debug Commands:
```bash
# Check Vercel deployment logs
vercel logs your-deployment-url

# Test API endpoints
curl https://your-vercel-url.vercel.app/api/health
curl https://your-vercel-url.vercel.app/api/medicines
```

## 💰 Vercel Pricing

### Free Tier Includes:
- 100GB bandwidth/month
- 100 serverless function executions/day
- 10s function timeout
- Custom domains
- SSL certificates

### Pro Plan ($20/month):
- 1TB bandwidth
- Unlimited function executions
- 60s function timeout
- Advanced analytics

## 🎉 Success Checklist

- [ ] Vercel project created and deployed
- [ ] MongoDB Atlas cluster created and configured
- [ ] Environment variables set in Vercel
- [ ] Backend API endpoints responding
- [ ] Frontend updated with production API URL
- [ ] Frontend redeployed to Firebase
- [ ] Full application tested and working
- [ ] Medicine search returning database results
- [ ] AI chat functionality working

## 📞 Support

If you encounter issues:
1. Check Vercel deployment logs
2. Verify MongoDB Atlas connectivity
3. Test API endpoints individually
4. Check browser console for frontend errors

Your healthcare assistant will be fully deployed and operational! 🎉
