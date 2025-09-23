#!/bin/bash

# Quick local development startup
# This script starts all services in the background

echo "🚀 Starting PortAI locally..."

# Start Ollama in background
echo "Starting Ollama LLM service..."
ollama serve &
OLLAMA_PID=$!

# Wait for Ollama to start
sleep 3

# Start Backend in background
echo "Starting Backend..."
cd backend
export PYTHONPATH="$(pwd)"
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# Start Frontend in background
echo "Starting Frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ All services started!"
echo ""
echo "Service URLs:"
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000"
echo "  LLM:      http://localhost:11434"
echo ""
echo "Process IDs:"
echo "  Ollama:  $OLLAMA_PID"
echo "  Backend: $BACKEND_PID"
echo "  Frontend: $FRONTEND_PID"
echo ""
echo "To stop all services, run:"
echo "  kill $OLLAMA_PID $BACKEND_PID $FRONTEND_PID"
echo ""
echo "Or press Ctrl+C to stop this script"

# Wait for user to stop
trap "echo 'Stopping services...'; kill $OLLAMA_PID $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
wait
