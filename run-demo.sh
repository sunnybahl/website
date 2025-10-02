#!/bin/bash

# Dynamic Credentials Manager - Demo Runner
# This script starts all services and runs the demo

echo "🔐 Starting Dynamic Credentials Manager Demo"
echo "=========================================="

# Function to cleanup background processes
cleanup() {
    echo "\n🛑 Stopping demo services..."
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
        echo "   ✅ Backend stopped"
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null
        echo "   ✅ Frontend stopped"
    fi
    echo "   👋 Demo stopped. Thanks for watching!"
    exit 0
}

# Set trap for cleanup
trap cleanup INT TERM

# Check MongoDB
echo "🗄️  Checking MongoDB connection..."
if mongosh --eval "db.adminCommand('ping')" > /dev/null 2>&1; then
    echo "   ✅ MongoDB is running"
else
    echo "   ⚠️  MongoDB not detected. Starting local MongoDB..."
    sudo systemctl start mongod 2>/dev/null || {
        echo "   ❌ Failed to start MongoDB. Please start it manually:"
        echo "      sudo systemctl start mongod"
        echo "      or run: mongod --dbpath /data/db"
        exit 1
    }
    sleep 2
fi

# Start Backend
echo "🚀 Starting backend server..."
cd backend
python server.py &
BACKEND_PID=$!
echo "   ✅ Backend started (PID: $BACKEND_PID) on http://localhost:8001"

# Wait for backend to start
echo "   ⏳ Waiting for backend to initialize..."
sleep 3

# Test backend
if curl -s http://localhost:8001/api/ > /dev/null; then
    echo "   ✅ Backend health check passed"
else
    echo "   ❌ Backend health check failed"
    cleanup
    exit 1
fi

# Start Frontend
echo "🎨 Starting frontend application..."
cd ../frontend

# Set environment variable for local development
export REACT_APP_BACKEND_URL=http://localhost:8001

# Start frontend
if command -v yarn &> /dev/null; then
    yarn start &
else
    npm start &
fi
FRONTEND_PID=$!
echo "   ✅ Frontend started (PID: $FRONTEND_PID) on http://localhost:3000"

cd ..

echo ""
echo "🎯 Demo is now running!"
echo "================================"
echo "🌐 Open your browser and visit: http://localhost:3000"
echo ""
echo "📋 What you'll see:"
echo "   • 4 service credentials (Database A, Database B, API Service, Cache)"
echo "   • Real-time countdown timers (10-second rotation)"
echo "   • Live credential changes every 10 seconds"
echo "   • Activity logs showing generation/expiration events"
echo "   • WebSocket connection status indicator"
echo ""
echo "🔍 To monitor backend logs in real-time:"
echo "   tail -f backend/logs/credential_manager.log"
echo ""
echo "⚡ Live credential rotation happening every 10 seconds!"
echo "   Watch the countdown timers and see credentials change automatically."
echo ""
echo "🛑 Press Ctrl+C to stop the demo"
echo ""

# Keep script running and show live updates
echo "📊 Live Demo Status:"
echo "=================="
while true; do
    # Check if services are still running
    if ! kill -0 $BACKEND_PID 2>/dev/null; then
        echo "❌ Backend process died unexpectedly"
        cleanup
        exit 1
    fi
    
    if ! kill -0 $FRONTEND_PID 2>/dev/null; then
        echo "❌ Frontend process died unexpectedly"
        cleanup
        exit 1
    fi
    
    # Show current credential status
    current_time=$(date '+%H:%M:%S')
    credential_count=$(curl -s http://localhost:8001/api/credentials | jq -r '.credentials | length' 2>/dev/null || echo "?")
    echo "[$current_time] ✅ Services running | Active credentials: $credential_count | Frontend: http://localhost:3000"
    
    sleep 10
done
