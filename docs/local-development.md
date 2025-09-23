# Local Development Setup (Without Docker)

This guide shows how to run the PortAI full stack locally without Docker for development.

## Prerequisites

- **Node.js** (v18 or higher)
- **Python** (3.11 or higher)
- **Ollama** (for LLM service)
- **SQLite** (included with Python)

## Quick Start

### 1. Install Dependencies

#### Frontend Dependencies
```bash
cd frontend
npm install
```

#### Backend Dependencies
```bash
cd backend
pip install -r requirements.txt
```

#### Ollama (LLM Service)
```bash
# Install Ollama (macOS)
brew install ollama

# Install Ollama (Linux)
curl -fsSL https://ollama.ai/install.sh | sh

# Pull the required model
ollama pull deepseek-r1:1.5b
```

### 2. Initialize Database
```bash
cd backend
python -c "
from db.init_schema import init_schema
from db.init_data import initialize_test_data
print('Initializing database schema...')
init_schema()
print('Seeding test data...')
initialize_test_data()
print('Database initialization complete!')
"
```

### 3. Start Services

#### Terminal 1: Start Ollama LLM Service
```bash
ollama serve
```

#### Terminal 2: Start Backend
```bash
# Make sure you're in the project root directory
export DATABASE_URL="sqlite:///./backend/db/portai.db"
export OLLAMA_HOST="http://localhost:11434"
export PYTHONPATH="$(pwd)"
export CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Terminal 3: Start Frontend
```bash
cd frontend
export VITE_API_BASE_URL="http://localhost:8000"
npm run dev
```

## Service URLs

- **Frontend**: http://localhost:5173
- **Backend**: http://localhost:8000
- **LLM**: http://localhost:11434
- **Backend API Docs**: http://localhost:8000/docs

## Environment Variables

### Backend Environment Variables
Create a `.env` file in the `backend/` directory:

```bash
# Database
DATABASE_URL=sqlite:///./db/portai.db

# LLM Service
OLLAMA_HOST=http://localhost:11434
LLM_MODEL=deepseek-r1:1.5b
LLM_TIMEOUT_S=30

# Development
ENVIRONMENT=development
DEBUG=true

# Optional: Mock LLM for testing
# MOCK_LLM=true
# MOCK_LLM_RESPONSE_DELAY=1
```

### Frontend Environment Variables
Create a `.env` file in the `frontend/` directory:

```bash
VITE_API_BASE_URL=http://localhost:8000
```

## Development Scripts

### Backend Scripts
```bash
# Run backend with auto-reload
cd backend
python -m uvicorn backend.app.main:app --reload

# Run backend tests
python -m pytest

# Initialize/reset database
python -c "
from db.init_schema import init_schema
from db.init_data import initialize_test_data
init_schema()
initialize_test_data()
print('Database reset complete!')
"
```

### Frontend Scripts
```bash
# Start development server
cd frontend
npm run dev

# Build for production
npm run build

# Run tests
npm test

# Lint code
npm run lint
```

### LLM Scripts
```bash
# Start Ollama service
ollama serve

# Pull/update model
ollama pull deepseek-r1:1.5b

# List available models
ollama list

# Test LLM directly
curl http://localhost:11434/api/tags
```

## Health Checks

### Check Backend Health
```bash
curl http://localhost:8000/api/health/
```

### Check LLM Health
```bash
curl http://localhost:11434/api/tags
```

### Check Frontend
```bash
curl http://localhost:5173
```

## Troubleshooting

### Backend Issues

#### Module Import Errors
```bash
# Ensure PYTHONPATH is set
export PYTHONPATH="$(pwd)"

# Or run from project root
cd ..
python -m backend.app.main
```

#### Database Issues
```bash
# Reset database
rm backend/db/portai.db
cd backend
python -c "
from db.init_schema import init_schema
from db.init_data import initialize_test_data
init_schema()
initialize_test_data()
"
```

#### Missing Dependencies
```bash
# Install all requirements
pip install -r requirements.txt

# Or install individually
pip install fastapi uvicorn pandas numpy yfinance requests sqlalchemy psutil
```

### Frontend Issues

#### Port Already in Use
```bash
# Kill process on port 5173
lsof -ti:5173 | xargs kill -9

# Or use different port
npm run dev -- --port 3000
```

#### API Connection Issues
```bash
# Check if backend is running
curl http://localhost:8000/api/health/

# Verify API_BASE_URL in .env
echo $VITE_API_BASE_URL
```

### LLM Issues

#### Ollama Not Starting
```bash
# Check if Ollama is installed
which ollama

# Restart Ollama service
ollama serve

# Check if model is available
ollama list
```

#### Model Not Found
```bash
# Pull the required model
ollama pull deepseek-r1:1.5b

# Or use a different model
export LLM_MODEL=llama2
```

## Development Workflow

### 1. Start All Services
```bash
# Terminal 1: LLM
ollama serve

# Terminal 2: Backend
cd backend && python -m uvicorn backend.app.main:app --reload

# Terminal 3: Frontend
cd frontend && npm run dev
```

### 2. Make Changes
- **Backend**: Changes auto-reload with uvicorn --reload
- **Frontend**: Changes auto-reload with Vite
- **LLM**: Restart ollama serve if needed

### 3. Test Changes
```bash
# Test backend
curl http://localhost:8000/api/health/

# Test frontend
open http://localhost:5173

# Test full stack
# Use the web interface to chat, check portfolio, etc.
```

## Production Build (Local)

### Build Frontend
```bash
cd frontend
npm run build
```

### Run Backend (Production Mode)
```bash
cd backend
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

### Serve Frontend (Production)
```bash
# Option 1: Using Python's built-in server
cd frontend/dist
python -m http.server 3000

# Option 2: Using Node.js serve
npm install -g serve
serve -s dist -l 3000
```

## Advantages of Local Development

1. **Faster Iteration**: No Docker build times
2. **Better Debugging**: Direct access to Python debugger
3. **Hot Reload**: Both frontend and backend support hot reload
4. **Resource Efficient**: No Docker overhead
5. **Direct File Access**: Easier to modify and test files

## Switching Between Docker and Local

### From Docker to Local
```bash
# Stop Docker services
make down

# Start local services following this guide
```

### From Local to Docker
```bash
# Stop local services (Ctrl+C in each terminal)

# Start Docker services
make up
```

## Tips

1. **Use tmux/screen** for managing multiple terminals
2. **Set up aliases** for common commands
3. **Use .env files** for environment-specific settings
4. **Enable debug logging** in development
5. **Use VS Code debugger** for Python debugging
