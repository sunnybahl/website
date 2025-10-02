#!/bin/bash

# Dynamic Credentials Manager - Installation Script
# This script sets up the Dynamic Credentials Manager demo

echo "🔐 Dynamic Credentials Manager - Installation Script"
echo "================================================="

# Check if we're in the right directory
if [ ! -f "backend/server.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    echo "   Current directory should contain 'backend' and 'frontend' folders"
    exit 1
fi

echo "📦 Installing backend dependencies..."
cd backend

# Install Python dependencies
if command -v pip &> /dev/null; then
    pip install -r requirements.txt
else
    echo "❌ Error: pip not found. Please install Python and pip first."
    exit 1
fi

echo "📦 Installing frontend dependencies..."
cd ../frontend

# Install Node.js dependencies
if command -v yarn &> /dev/null; then
    yarn install
elif command -v npm &> /dev/null; then
    npm install
else
    echo "❌ Error: Neither yarn nor npm found. Please install Node.js first."
    exit 1
fi

cd ..

echo "✅ Installation completed successfully!"
echo ""
echo "🚀 To start the application:"
echo "   1. Start MongoDB: sudo systemctl start mongod"
echo "   2. Start backend: cd backend && python server.py"
echo "   3. Start frontend: cd frontend && yarn start"
echo ""
echo "🌐 The application will be available at:"
echo "   Frontend: http://localhost:3000"
echo "   Backend API: http://localhost:8001"
echo ""
echo "📋 Demo Features:"
echo "   • Real-time credential rotation (10-second TTL)"
echo "   • Live dashboard with countdown timers"
echo "   • WebSocket real-time updates"
echo "   • MongoDB logging of all credential changes"
echo "   • High availability simulation (4 services)"
echo ""
echo "📖 For more information, check README.md"
