#!/bin/bash

# PortAI Local Development Startup Script
# This script helps you start the full stack locally without Docker

set -e

echo "🚀 Starting PortAI Full Stack Locally..."
echo "========================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if a port is in use
port_in_use() {
    lsof -i :$1 >/dev/null 2>&1
}

# Check prerequisites
echo -e "${BLUE}Checking prerequisites...${NC}"

if ! command_exists node; then
    echo -e "${RED}❌ Node.js not found. Please install Node.js (v18+).${NC}"
    exit 1
fi

if ! command_exists python3; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.11+.${NC}"
    exit 1
fi

if ! command_exists ollama; then
    echo -e "${RED}❌ Ollama not found. Please install Ollama.${NC}"
    echo -e "${YELLOW}Install: brew install ollama (macOS) or curl -fsSL https://ollama.ai/install.sh | sh (Linux)${NC}"
    exit 1
fi

echo -e "${GREEN}✅ All prerequisites found${NC}"

# Check if services are already running
echo -e "${BLUE}Checking if services are already running...${NC}"

if port_in_use 5173; then
    echo -e "${YELLOW}⚠️  Port 5173 (Frontend) is already in use${NC}"
fi

if port_in_use 8000; then
    echo -e "${YELLOW}⚠️  Port 8000 (Backend) is already in use${NC}"
fi

if port_in_use 11434; then
    echo -e "${YELLOW}⚠️  Port 11434 (LLM) is already in use${NC}"
fi

# Install dependencies
echo -e "${BLUE}Installing dependencies...${NC}"

# Frontend dependencies
if [ ! -d "frontend/node_modules" ]; then
    echo -e "${YELLOW}Installing frontend dependencies...${NC}"
    cd frontend
    npm install
    cd ..
else
    echo -e "${GREEN}✅ Frontend dependencies already installed${NC}"
fi

# Backend dependencies
if [ ! -d "backend/.venv" ] && [ ! -d "venv" ]; then
    echo -e "${YELLOW}Installing backend dependencies...${NC}"
    cd backend
    pip install -r requirements.txt
    cd ..
else
    echo -e "${GREEN}✅ Backend dependencies already installed${NC}"
fi

# Pull Ollama model
echo -e "${BLUE}Checking Ollama model...${NC}"
if ! ollama list | grep -q "deepseek-r1:1.5b"; then
    echo -e "${YELLOW}Pulling deepseek-r1:1.5b model...${NC}"
    ollama pull deepseek-r1:1.5b
else
    echo -e "${GREEN}✅ Ollama model already available${NC}"
fi

# Initialize database
echo -e "${BLUE}Initializing database...${NC}"
cd backend
if [ ! -f "db/portai.db" ]; then
    echo -e "${YELLOW}Creating database...${NC}"
    python -c "
from db.init_schema import init_schema
from db.init_data import initialize_test_data
print('Initializing database schema...')
init_schema()
print('Seeding test data...')
initialize_test_data()
print('Database initialization complete!')
"
else
    echo -e "${GREEN}✅ Database already exists${NC}"
fi
cd ..

# Create environment files if they don't exist
echo -e "${BLUE}Setting up environment files...${NC}"

# Backend .env
if [ ! -f "backend/.env" ]; then
    cat > backend/.env << EOF
DATABASE_URL=sqlite:///./db/portai.db
OLLAMA_HOST=http://localhost:11434
LLM_MODEL=deepseek-r1:1.5b
LLM_TIMEOUT_S=30
ENVIRONMENT=development
DEBUG=true
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080,http://127.0.0.1:8080
EOF
    echo -e "${GREEN}✅ Created backend/.env${NC}"
fi

# Frontend .env
if [ ! -f "frontend/.env" ]; then
    cat > frontend/.env << EOF
VITE_API_BASE_URL=http://localhost:8000
EOF
    echo -e "${GREEN}✅ Created frontend/.env${NC}"
fi

echo ""
echo -e "${GREEN}🎉 Setup complete!${NC}"
echo ""
echo -e "${BLUE}To start the full stack, run these commands in separate terminals:${NC}"
echo ""
echo -e "${YELLOW}Terminal 1 (LLM Service):${NC}"
echo "ollama serve"
echo ""
echo -e "${YELLOW}Terminal 2 (Backend):${NC}"
echo "cd backend"
echo "export PYTHONPATH=\$(pwd)"
echo "python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload"
echo ""
echo -e "${YELLOW}Terminal 3 (Frontend):${NC}"
echo "cd frontend"
echo "npm run dev"
echo ""
echo -e "${BLUE}Service URLs:${NC}"
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000"
echo "  LLM:      http://localhost:11434"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo -e "${GREEN}Happy coding! 🚀${NC}"
