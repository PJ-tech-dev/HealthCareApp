# Backend Deployment Guide

## 🚀 Quick Deploy Options (Free Tier Available)

### Option 1: Railway (Recommended)
**Free Tier**: $5 credit monthly, no credit card required

1. **Setup**:
   ```bash
   # Install Railway CLI
   npm install -g @railway/cli
   
   # Login to Railway
   railway login
   ```

2. **Deploy**:
   ```bash
   # Initialize Railway project
   railway init
   
   # Deploy
   railway up
   ```

3. **Environment Variables**:
   ```bash
   railway variables set JWT_SECRET="your-jwt-secret"
   railway variables set MONGODB_URI="your-mongodb-uri"
   railway variables set NODE_ENV="production"
   ```

### Option 2: Render
**Free Tier**: 750 hours/month, sleeps after 15min inactivity

1. **Setup**:
   - Go to [render.com](https://render.com)
   - Connect your GitHub repository
   - Create new Web Service

2. **Configuration**:
   - **Build Command**: `cd server && npm install`
   - **Start Command**: `cd server && npm start`
   - **Environment**: Node
   - **Plan**: Free

3. **Environment Variables**:
   - `NODE_ENV`: production
   - `JWT_SECRET`: your-jwt-secret
   - `MONGODB_URI`: your-mongodb-uri
   - `PORT`: 10000

### Option 3: Heroku
**Free Tier**: Discontinued, but still popular

1. **Setup**:
   ```bash
   # Install Heroku CLI
   # Create Heroku app
   heroku create healthcare-assistant-api
   ```

2. **Deploy**:
   ```bash
   # Deploy to Heroku
   git subtree push --prefix server heroku main
   ```

3. **Environment Variables**:
   ```bash
   heroku config:set JWT_SECRET="your-jwt-secret"
   heroku config:set MONGODB_URI="your-mongodb-uri"
   heroku config:set NODE_ENV="production"
   ```

### Option 4: Vercel (Serverless)
**Free Tier**: 100GB bandwidth, 100 serverless functions

1. **Setup**:
   ```bash
   # Install Vercel CLI
   npm install -g vercel
   
   # Login and deploy
   vercel login
   vercel --prod
   ```

2. **Environment Variables**:
   - Set in Vercel dashboard or CLI
   - `JWT_SECRET`, `MONGODB_URI`, `NODE_ENV`

## 🗄️ Database Setup (MongoDB Atlas)

### Free MongoDB Atlas Setup:
1. Go to [mongodb.com/atlas](https://mongodb.com/atlas)
2. Create free cluster (512MB storage)
3. Create database user
4. Whitelist IP addresses (0.0.0.0/0 for all)
5. Get connection string

### Connection String Format:
```
mongodb+srv://username:password@cluster.mongodb.net/healthcare_assistant?retryWrites=true&w=majority
```

## 🔧 Update Frontend Configuration

After backend deployment, update frontend to use production API:

### Update client/.env.production:
```env
REACT_APP_API_BASE_URL=https://your-backend-url.com
REACT_APP_AI_SERVICE_URL=https://your-backend-url.com
GENERATE_SOURCEMAP=false
```

### Redeploy Frontend:
```bash
# Rebuild and redeploy frontend
cd client && npm run build
firebase deploy --only hosting
```

## 📋 Complete Deployment Checklist

### Backend Deployment:
- [ ] Choose hosting platform (Railway/Render/Vercel)
- [ ] Set up MongoDB Atlas database
- [ ] Configure environment variables
- [ ] Deploy backend service
- [ ] Test API endpoints

### Frontend Update:
- [ ] Update API URLs in .env.production
- [ ] Rebuild React app
- [ ] Redeploy to Firebase Hosting
- [ ] Test full application

### Database Setup:
- [ ] Seed database with sample medicines
- [ ] Configure database security rules
- [ ] Set up database backups

## 🌐 Expected URLs After Deployment

### Frontend:
- **Firebase Hosting**: https://healthcare-assistant-app.web.app

### Backend Options:
- **Railway**: https://your-app.railway.app
- **Render**: https://healthcare-assistant-api.onrender.com
- **Vercel**: https://healthcare-assistant-api.vercel.app
- **Heroku**: https://healthcare-assistant-api.herokuapp.com

## 🔍 Testing Deployment

### Test Backend API:
```bash
# Health check
curl https://your-backend-url.com/api/health

# Test medicines endpoint
curl https://your-backend-url.com/api/medicines
```

### Test Frontend:
1. Open https://healthcare-assistant-app.web.app
2. Navigate to Medicine Recommendations
3. Search for medicines (should load from backend)
4. Test AI chat functionality

## 💰 Cost Estimation

### Free Tier Limits:
- **Railway**: $5 credit/month
- **Render**: 750 hours/month
- **Vercel**: 100GB bandwidth
- **MongoDB Atlas**: 512MB storage

### Typical Monthly Costs:
- **Small app**: $0-10/month
- **Medium traffic**: $10-50/month
- **High traffic**: $50+/month

## 🚨 Troubleshooting

### Common Issues:
1. **CORS errors**: Check backend CORS configuration
2. **Database connection**: Verify MongoDB URI and network access
3. **Environment variables**: Ensure all required vars are set
4. **Build failures**: Check Node.js version compatibility

### Debug Commands:
```bash
# Check backend logs
railway logs
# or
heroku logs --tail
# or
vercel logs

# Test local backend
cd server && npm start
```

## 📞 Support

For deployment issues:
1. Check platform-specific documentation
2. Verify environment variables
3. Test API endpoints individually
4. Check database connectivity
