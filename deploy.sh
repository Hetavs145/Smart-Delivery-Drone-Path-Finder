#!/bin/bash

echo "🚀 Deploying Smart Delivery Drone Path Finder to Firebase Hosting"
echo "=================================================================="

# Check if Firebase CLI is installed
if ! command -v firebase &> /dev/null; then
    echo "❌ Firebase CLI not found. Installing..."
    npm install -g firebase-tools
fi

# Login to Firebase (if not already logged in)
echo "🔐 Checking Firebase authentication..."
if ! firebase projects:list &> /dev/null; then
    echo "Please login to Firebase:"
    firebase login
fi

# Build the frontend
echo "🏗️  Building frontend..."
cd frontend
npm run build

if [ $? -ne 0 ]; then
    echo "❌ Frontend build failed!"
    exit 1
fi

cd ..

# Deploy to Firebase Hosting
echo "🚀 Deploying to Firebase Hosting..."
firebase deploy --only hosting

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Deployment successful!"
    echo "🌐 Your app is live at: https://drone-hetav.web.app"
    echo ""
    echo "📝 Note: Backend API calls will fail in production unless you:"
    echo "   1. Deploy the backend to a cloud service (Heroku, Railway, etc.)"
    echo "   2. Update REACT_APP_API_URL in frontend/.env"
    echo "   3. Rebuild and redeploy"
else
    echo "❌ Deployment failed!"
    exit 1
fi
