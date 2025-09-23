# Docker Development Setup

This document provides comprehensive instructions for setting up and running the PortAI application using Docker Compose.

## Prerequisites

- Docker Desktop (4.0+) or Docker Engine (20.10+)
- Docker Compose (2.0+)
- Make (optional, for convenience commands)

## Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd portai
cp env.example .env  # Optional: customize environment variables
```

### 2. Start Development Environment

```bash
# Using Make (recommended)
make dev

# Or using Docker Compose directly
docker-compose up -d
docker-compose run --rm db-init  # Initialize database
```

### 3. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **LLM Service**: http://localhost:11434
- **API Documentation**: http://localhost:8000/docs

## Service Architecture

### Frontend Service
- **Image**: Custom Node.js 18 Alpine
- **Port**: 3000 (maps to internal 5173)
- **Features**: Hot reload, source mounting
- **Environment**: `VITE_API_BASE_URL=http://localhost:8000`

### Backend Service
- **Image**: Custom Python 3.11 Slim
- **Port**: 8000
- **Features**: Auto-reload, database mounting
- **Environment**: Database URL, Ollama host configuration

### LLM Service
- **Image**: `ollama/ollama:latest`
- **Port**: 11434
- **Features**: Shared models volume, health checks
- **Model**: `deepseek-r1:1.5b` (automatically pulled)

### Database Initialization
- **Service**: Runs once to create schema and seed data
- **Features**: Automatic test user creation, mock portfolio data

## Environment Variables

### Frontend
```bash
VITE_API_BASE_URL=http://localhost:8000  # Backend API URL
```

### Backend
```bash
DATABASE_URL=sqlite:///./db/portai.db    # Database connection
OLLAMA_HOST=http://llm:11434            # LLM service URL
OLLAMA_MODEL=deepseek-r1:1.5b           # Model to use
ENVIRONMENT=development                  # Environment mode
```

### LLM
```bash
OLLAMA_HOST=0.0.0.0                     # Bind address
OLLAMA_MODELS=/root/.ollama/models      # Models storage path
```

## Make Commands

### Basic Commands
```bash
make help          # Show all available commands
make up            # Start all services
make down          # Stop all services
make logs          # Show logs from all services
make seed          # Initialize database with test data
make clean         # Stop services and remove volumes
```

### Development Commands
```bash
make dev           # Start development environment (up + seed)
make build         # Build all Docker images
make pull-model    # Pull Ollama model
make test          # Run frontend tests
make health        # Check service health
```

### Service-Specific Commands
```bash
make logs-frontend    # Frontend logs only
make logs-backend     # Backend logs only
make logs-llm         # LLM logs only
make restart-frontend # Restart frontend service
make shell-frontend   # Shell access to frontend
make shell-backend    # Shell access to backend
make shell-llm        # Shell access to LLM
```

## Health Checks

All services include health checks to ensure they're running properly:

### Frontend Health Check
- **Endpoint**: `GET /`
- **Interval**: 30s
- **Timeout**: 10s
- **Retries**: 3

### Backend Health Check
- **Endpoint**: `GET /api/health`
- **Interval**: 30s
- **Timeout**: 10s
- **Retries**: 3

### LLM Health Check
- **Endpoint**: `GET /api/tags`
- **Interval**: 30s
- **Timeout**: 10s
- **Retries**: 5

## Development Workflow

### 1. First Time Setup
```bash
# Clone repository
git clone <repository-url>
cd portai

# Start development environment
make dev

# Wait for services to be ready (check health)
make health
```

### 2. Daily Development
```bash
# Start services
make up

# View logs
make logs

# Make changes to code (hot reload enabled)

# Run tests
make test

# Stop when done
make down
```

### 3. Database Management
```bash
# Reset database
make clean
make dev

# Seed additional data
make seed
```

## Troubleshooting

### Common Issues

#### 1. Port Already in Use
```bash
# Check what's using the port
lsof -i :3000  # or :8000, :11434

# Kill the process or change ports in docker-compose.yml
```

#### 2. LLM Model Not Found
```bash
# Pull the model manually
make pull-model

# Or check available models
docker-compose exec llm ollama list
```

#### 3. Database Issues
```bash
# Reset database completely
make clean
make dev
```

#### 4. Frontend Build Issues
```bash
# Rebuild frontend image
docker-compose build frontend
docker-compose up -d frontend
```

#### 5. Backend Import Errors
```bash
# Check Python path
docker-compose exec backend python -c "import sys; print(sys.path)"

# Rebuild backend image
docker-compose build backend
```

### Debugging Commands

```bash
# Check service status
docker-compose ps

# View detailed logs
docker-compose logs -f --tail=100

# Access service shells
make shell-backend
make shell-frontend

# Check health endpoints manually
curl http://localhost:3000/
curl http://localhost:8000/api/health
curl http://localhost:11434/api/tags
```

## Production Deployment

### Using Production Compose
```bash
# Build production images
make prod-build

# Start production environment
make prod-up

# View production logs
make prod-logs
```

### Production Configuration
- Frontend served by Nginx
- Backend with multiple workers
- Persistent volumes for data
- Health checks enabled
- Restart policies configured

## Performance Considerations

### Resource Limits
- **LLM Service**: 4GB memory limit, 2GB reservation
- **Backend**: Auto-scaling based on load
- **Frontend**: Minimal resource usage

### Optimization Tips
1. Use SSD storage for better Docker performance
2. Allocate sufficient memory to Docker (8GB+ recommended)
3. Use `make clean` periodically to free up space
4. Monitor logs for memory leaks or performance issues

## Security Notes

### Development
- Services run in isolated network
- No external database connections
- Local-only access by default

### Production
- Use environment variables for secrets
- Enable HTTPS in production
- Configure proper CORS settings
- Use secrets management for sensitive data

## Integration with IDE

### VS Code
1. Install "Docker" extension
2. Install "Remote - Containers" extension
3. Use "Attach to Running Container" for debugging

### IntelliJ/PyCharm
1. Install Docker plugin
2. Configure Docker Compose run configuration
3. Set up remote debugging for backend

## Contributing

### Before Making Changes
1. Ensure all tests pass: `make test`
2. Check service health: `make health`
3. Review logs for any issues: `make logs`

### After Making Changes
1. Test the full flow: chat, portfolio, trading
2. Verify all services start correctly: `make clean && make dev`
3. Update documentation if needed

## Support

For issues with the Docker setup:
1. Check the troubleshooting section above
2. Review service logs: `make logs`
3. Verify Docker and Docker Compose versions
4. Check available disk space and memory
5. Create an issue with logs and system information
