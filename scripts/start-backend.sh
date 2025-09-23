#!/bin/bash

# Start Backend with correct settings for local development

echo "🚀 Starting PortAI Backend..."

# Check if we're in the right directory
if [ ! -f "backend/app/main.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    echo "   Current directory: $(pwd)"
    echo "   Expected to find: backend/app/main.py"
    exit 1
fi

# Set environment variables
export DATABASE_URL="sqlite:///./backend/db/portai.db"
export OLLAMA_HOST="http://localhost:11434"
export PYTHONPATH="$(pwd)"
export CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
export ENVIRONMENT="development"
export DEBUG="true"

echo "✅ Environment variables set:"
echo "   DATABASE_URL: $DATABASE_URL"
echo "   OLLAMA_HOST: $OLLAMA_HOST"
echo "   PYTHONPATH: $PYTHONPATH"
echo "   CORS_ORIGINS: $CORS_ORIGINS"
echo ""

# Start the backend
echo "🚀 Starting FastAPI backend on http://localhost:8000"
echo "   Press Ctrl+C to stop"
echo ""

python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
