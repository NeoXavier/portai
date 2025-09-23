# Self-hosted LLM Setup Guide

This guide covers setting up and running PortAI with a self-hosted LLM using Ollama. This setup provides privacy, cost control, and offline capabilities.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Ollama Installation](#ollama-installation)
3. [Model Setup](#model-setup)
4. [Environment Configuration](#environment-configuration)
5. [Running the System](#running-the-system)
6. [Health Checks and Troubleshooting](#health-checks-and-troubleshooting)
7. [Docker Compose Setup](#docker-compose-setup)
8. [Monitoring and Metrics](#monitoring-and-metrics)

## Prerequisites

- Python 3.8+ with pip
- Docker (optional, for containerized setup)
- 8GB+ RAM (recommended for LLM operations)
- 10GB+ free disk space for models

## Ollama Installation

### Option 1: Direct Installation

#### macOS
```bash
# Install using Homebrew
brew install ollama

# Or download from https://ollama.ai/download
```

#### Linux
```bash
# Install using curl
curl -fsSL https://ollama.ai/install.sh | sh

# Or download from https://ollama.ai/download
```

#### Windows
```bash
# Download installer from https://ollama.ai/download
# Run the installer as administrator
```

### Option 2: Docker Installation
```bash
# Run Ollama in Docker
docker run -d -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama
```

## Model Setup

### 1. Start Ollama Service
```bash
# Start Ollama service
ollama serve

# Or if using Docker
docker start ollama
```

### 2. Download Recommended Model
```bash
# Download the recommended model (1.5B parameters, ~1GB)
ollama pull deepseek-r1:1.5b

# Alternative models (larger, better performance):
# ollama pull deepseek-r1:7b    # 7B parameters, ~4GB
# ollama pull deepseek-r1:14b   # 14B parameters, ~8GB
# ollama pull llama3.2:3b       # Meta's Llama 3.2 3B model
```

### 3. Verify Model Installation
```bash
# List installed models
ollama list

# Test the model
ollama run deepseek-r1:1.5b "Hello, how are you?"
```

## Environment Configuration

### Backend Environment Variables

Create a `.env` file in the backend directory or set these environment variables:

```bash
# Ollama Configuration
OLLAMA_HOST=http://127.0.0.1:11434
LLM_MODEL=deepseek-r1:1.5b
LLM_TIMEOUT=30
LLM_MAX_RETRIES=3

# Optional: Override default settings
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=512
```

### Validation on Startup

The backend will validate Ollama connectivity on startup and fail fast with actionable error messages:

```
INFO:backend.services.llm_service:Initialized Ollama service: host=http://127.0.0.1:11434, model=deepseek-r1:1.5b, timeout=30s
INFO:backend.services.llm_client_ollama:Initialized OllamaClient: host=http://127.0.0.1:11434, model=deepseek-r1:1.5b, timeout=30s, package_available=True
```

If Ollama is not accessible:
```
ERROR:backend.services.llm_service:Failed to connect to Ollama at http://127.0.0.1:11434
ERROR:backend.services.llm_service:Please ensure Ollama is running and accessible
```

## Running the System

### 1. Start Ollama
```bash
# In terminal 1: Start Ollama service
ollama serve
```

### 2. Start Backend
```bash
# In terminal 2: Start the backend
cd backend
source venv/bin/activate  # or activate your virtual environment
python -m uvicorn backend.app.main:app --reload --port 8000
```

### 3. Verify Health Checks
```bash
# Check overall health
curl http://localhost:8000/healthz

# Check LLM health specifically
curl http://localhost:8000/api/health/llm
```

Expected response:
```json
{
  "status": "ok",
  "model": "deepseek-r1:1.5b",
  "host": "http://127.0.0.1:11434",
  "timestamp": "2025-09-19T12:00:00Z"
}
```

### 4. Test Chat Functionality
```bash
# Test chat endpoint
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the price of AAPL?"}'
```

## Health Checks and Troubleshooting

### Health Check Endpoints

| Endpoint | Purpose | Expected Response |
|----------|---------|-------------------|
| `/healthz` | Overall system health | `{"status": "ok"}` |
| `/api/health/llm` | LLM service health | `{"status": "ok", "model": "..."}` |
| `/api/health/data` | Data services health | `{"status": "ok"}` |

### Common Issues and Solutions

#### 1. "Connection refused" Error
```bash
# Check if Ollama is running
ps aux | grep ollama

# Start Ollama if not running
ollama serve

# Check if port 11434 is accessible
curl http://127.0.0.1:11434/api/version
```

#### 2. "Model not found" Error
```bash
# List available models
ollama list

# Download the required model
ollama pull deepseek-r1:1.5b

# Verify model is available
ollama show deepseek-r1:1.5b
```

#### 3. "Timeout" Errors
```bash
# Increase timeout in environment
export LLM_TIMEOUT=60

# Check system resources
free -h  # Check available memory
df -h    # Check disk space
```

#### 4. "Invalid JSON" Errors
This usually indicates the model is not responding correctly. Try:
```bash
# Test model directly
ollama run deepseek-r1:1.5b "Respond with valid JSON: {\"test\": \"value\"}"

# If issues persist, try a different model
ollama pull llama3.2:3b
export LLM_MODEL=llama3.2:3b
```

### Log Analysis

Check logs for detailed error information:
```bash
# Backend logs show detailed LLM interaction
tail -f backend.log | grep -E "(llm|ollama|LLM)"

# Example log entries:
# INFO:backend.services.llm_client_ollama:Chat request: 2 messages, model=deepseek-r1:1.5b
# INFO:backend.services.llm_client_ollama:Chat response length: 156 characters
# {"metric": "llm_calls_total", "request_id": "abc123", "model": "deepseek-r1:1.5b", "operation": "chat", "count": 42}
```

## Docker Compose Setup

For a complete containerized setup, use the provided Docker Compose configuration:

### 1. Create docker-compose.yml
```yaml
version: '3.8'

services:
  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_HOST=0.0.0.0
    restart: unless-stopped

  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OLLAMA_HOST=http://ollama:11434
      - LLM_MODEL=deepseek-r1:1.5b
    depends_on:
      - ollama
    restart: unless-stopped

volumes:
  ollama_data:
```

### 2. Run with Docker Compose
```bash
# Start services
docker-compose up -d

# Download model
docker-compose exec ollama ollama pull deepseek-r1:1.5b

# Check logs
docker-compose logs -f backend
```

## Monitoring and Metrics

### Metrics Collection

The system collects comprehensive metrics for LLM operations:

```bash
# Check current metrics
curl http://localhost:8000/api/metrics

# Example metrics response:
{
  "llm_calls_total": 42,
  "llm_errors_total": 2,
  "llm_latency_ms": 1250.5,
  "intent_classifications_total": 38,
  "intent_fallback_total": 4,
  "chat_requests_total": 42,
  "chat_errors_total": 2
}
```

### JSON Logging

All LLM operations are logged in structured JSON format:

```json
{
  "metric": "llm_calls_total",
  "request_id": "abc123-def456",
  "model": "deepseek-r1:1.5b",
  "operation": "chat",
  "count": 42,
  "timestamp": "2025-09-19T12:00:00Z"
}
```

### Performance Monitoring

Monitor key metrics:
- **Latency**: Average LLM response time
- **Error Rate**: Failed requests / total requests
- **Fallback Rate**: Intent classification fallbacks / total classifications

## Quick Start Summary

For a new developer to bring up the system in under 10 minutes:

```bash
# 1. Install Ollama (2 minutes)
curl -fsSL https://ollama.ai/install.sh | sh

# 2. Start Ollama and download model (3 minutes)
ollama serve &
ollama pull deepseek-r1:1.5b

# 3. Set environment variables (1 minute)
export OLLAMA_HOST=http://127.0.0.1:11434
export LLM_MODEL=deepseek-r1:1.5b

# 4. Start backend (2 minutes)
cd backend
source venv/bin/activate
python -m uvicorn backend.app.main:app --reload

# 5. Verify setup (1 minute)
curl http://localhost:8000/api/health/llm
curl -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" -d '{"message": "Hello"}'

# 6. Check metrics (1 minute)
curl http://localhost:8000/api/metrics
```

Total setup time: **~10 minutes**

## Support and Resources

- **Ollama Documentation**: https://ollama.ai/docs
- **Model Library**: https://ollama.ai/library
- **PortAI Issues**: Create an issue in the project repository
- **Community**: Join the discussion in project forums

For additional help, check the troubleshooting section or create an issue with your system configuration and error logs.
