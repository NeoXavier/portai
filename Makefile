# PortAI Development Makefile

.PHONY: help up down logs seed clean build pull-model test health local-setup local-dev start-backend

# Default target
help:
	@echo "PortAI Development Commands:"
	@echo ""
	@echo "  make up          - Start all services (frontend, backend, LLM)"
	@echo "  make down        - Stop all services"
	@echo "  make logs        - Show logs from all services"
	@echo "  make seed        - Initialize database with test data"
	@echo "  make clean       - Stop services and remove volumes"
	@echo "  make build       - Build all Docker images"
	@echo "  make pull-model  - Pull Ollama model (deepseek-r1:1.5b)"
	@echo "  make test        - Run frontend tests"
	@echo "  make dev         - Start development environment"
	@echo "  make health      - Check service health"
	@echo "  make local-setup - Setup local development (without Docker)"
	@echo "  make local-dev   - Show local development commands"
	@echo "  make start-backend - Start backend with correct CORS settings"
	@echo ""

# Start all services
up:
	@echo "🚀 Starting PortAI development environment..."
	docker-compose up -d
	@echo ""
	@echo "✅ Services starting up:"
	@echo "   Frontend: http://localhost:3000"
	@echo "   Backend:  http://localhost:8000"
	@echo "   LLM:      http://localhost:11434"
	@echo ""
	@echo "📋 To view logs: make logs"
	@echo "🌱 To seed database: make seed"

# Stop all services
down:
	@echo "🛑 Stopping PortAI services..."
	docker-compose down

# Show logs from all services
logs:
	@echo "📋 Showing logs from all services..."
	docker-compose logs -f

# Show logs from specific service
logs-frontend:
	docker-compose logs -f frontend

logs-backend:
	docker-compose logs -f backend

logs-llm:
	docker-compose logs -f llm

# Initialize database with test data
seed:
	@echo "🌱 Seeding database with test data..."
	docker-compose run --rm db-init
	@echo "✅ Database seeded successfully!"

# Clean up (stop services and remove volumes)
clean:
	@echo "🧹 Cleaning up PortAI environment..."
	docker-compose down -v
	docker-compose rm -f
	@echo "✅ Cleanup complete!"

# Build all Docker images
build:
	@echo "🔨 Building Docker images..."
	docker-compose build
	@echo "✅ Build complete!"

# Pull Ollama model
pull-model:
	@echo "📥 Pulling Ollama model (deepseek-r1:1.5b)..."
	docker-compose exec llm ollama pull deepseek-r1:1.5b
	@echo "✅ Model pulled successfully!"

# Run frontend tests
test:
	@echo "🧪 Running frontend tests..."
	cd frontend && npm test

# Development environment (up + seed)
dev: up
	@echo "⏳ Waiting for services to be ready..."
	@sleep 30
	@echo "🌱 Seeding database..."
	@make seed
	@echo ""
	@echo "🎉 Development environment ready!"
	@echo "   Frontend: http://localhost:3000"
	@echo "   Backend:  http://localhost:8000"
	@echo "   LLM:      http://localhost:11434"

# Check service health
health:
	@echo "🏥 Checking service health..."
	@echo "Frontend:"
	@curl -s http://localhost:3000/ > /dev/null && echo "  ✅ Frontend is healthy" || echo "  ❌ Frontend is not responding"
	@echo "Backend:"
	@curl -s http://localhost:8000/api/health > /dev/null && echo "  ✅ Backend is healthy" || echo "  ❌ Backend is not responding"
	@echo "LLM:"
	@curl -s http://localhost:11434/api/tags > /dev/null && echo "  ✅ LLM is healthy" || echo "  ❌ LLM is not responding"

# Restart specific service
restart-frontend:
	docker-compose restart frontend

restart-backend:
	docker-compose restart backend

restart-llm:
	docker-compose restart llm

# Shell access to services
shell-frontend:
	docker-compose exec frontend sh

shell-backend:
	docker-compose exec backend bash

shell-llm:
	docker-compose exec llm bash

# Production build
prod-build:
	@echo "🏗️  Building production images..."
	docker-compose -f docker-compose.prod.yml build

# Production deployment
prod-up:
	@echo "🚀 Starting production environment..."
	docker-compose -f docker-compose.prod.yml up -d

# Production logs
prod-logs:
	docker-compose -f docker-compose.prod.yml logs -f

# Local development setup (without Docker)
local-setup:
	@echo "🚀 Setting up local development environment..."
	@./scripts/start-local.sh

# Start local development services
local-dev:
	@echo "🚀 Starting local development services..."
	@echo "Run these commands in separate terminals:"
	@echo ""
	@echo "Terminal 1 (LLM):"
	@echo "  ollama serve"
	@echo ""
	@echo "Terminal 2 (Backend):"
	@echo "  export PYTHONPATH=\$$(pwd) && export CORS_ORIGINS=\"http://localhost:5173,http://127.0.0.1:5173\" && python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload"
	@echo ""
	@echo "Terminal 3 (Frontend):"
	@echo "  cd frontend && npm run dev"
	@echo ""
	@echo "URLs:"
	@echo "  Frontend: http://localhost:5173"
	@echo "  Backend:  http://localhost:8000"
	@echo "  LLM:      http://localhost:11434"

# Start backend with correct CORS settings
start-backend:
	@echo "🚀 Starting backend with correct CORS settings..."
	@./scripts/start-backend.sh
