#!/bin/bash

# AI Video Editor Backend Startup Script
echo "🚀 Starting AI Video Editor Backend..."

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Note: Using production Convex URL from .env file
echo "🔄 Using Convex production deployment..."
echo "📡 Convex URL: https://steady-crocodile-987.convex.site"

# Wait a moment for Convex to start
sleep 3

# Start FastAPI server
echo "🌐 Starting FastAPI server..."
echo "📊 Convex Dashboard: https://dashboard.convex.dev/d/steady-crocodile-987"
echo "🌍 FastAPI Server: http://localhost:8000"
echo ""
echo "Press Ctrl+C to stop all services"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping services..."
    echo "✅ FastAPI server stopped"
    exit 0
}

# Set trap to cleanup on exit
trap cleanup SIGINT SIGTERM

# Start FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
