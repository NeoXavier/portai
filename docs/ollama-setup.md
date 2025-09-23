# Ollama LLM Setup Guide

This guide explains how to set up and run Ollama with the PortAI backend for local LLM inference.

## Prerequisites

- Docker (optional)
- Python 3.8+
- At least 4GB RAM (8GB+ recommended for larger models)

## Local Setup

### 1. Install Ollama

Visit [ollama.ai](https://ollama.ai) and install Ollama for your platform:

- **macOS**: Download from the website or use `brew install ollama`
- **Linux**: Run `curl -fsSL https://ollama.ai/install.sh | sh`
- **Windows**: Download from the website

### 2. Start Ollama Service

```bash
# Start Ollama service
ollama serve
```

The service will run on `http://127.0.0.1:11434` by default.

### 3. Pull the Required Model

```bash
# Pull the default model (deepseek-r1:1.5b)
ollama pull deepseek-r1:1.5b

# Or pull a different model
ollama pull llama2:7b
```

### 4. Verify Model Installation

```bash
# List installed models
ollama list

# Test the model
ollama run deepseek-r1:1.5b "Hello, how are you?"
```

### 5. Configure Environment Variables

Create a `.env` file in the project root:

```bash
# LLM Configuration
LLM_MODEL=deepseek-r1:1.5b
OLLAMA_HOST=http://127.0.0.1:11434
LLM_TIMEOUT_S=30
```

### 6. Start PortAI Backend

```bash
# Activate virtual environment
pyenv activate financeAI

# Start the backend
python -m uvicorn backend.app.main:app --port 8000 --reload
```

### 7. Test LLM Integration

```bash
# Check LLM health
curl http://localhost:8000/api/health/llm

# Expected response:
{
  "provider": "ollama",
  "model": "deepseek-r1:1.5b",
  "status": "ok",
  "available_models": ["deepseek-r1:1.5b"],
  "timestamp": "2025-01-19T10:30:00Z"
}
```

## Docker Setup

### Option 1: Separate Ollama Container

```bash
# Run Ollama in Docker
docker run -d -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama

# Pull model in the container
docker exec -it ollama ollama pull deepseek-r1:1.5b

# Start PortAI with custom Ollama host
OLLAMA_HOST=http://localhost:11434 python -m uvicorn backend.app.main:app --port 8000
```

### Option 2: Docker Compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  ollama:
    image: ollama/ollama
    container_name: ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama:/root/.ollama
    environment:
      - OLLAMA_HOST=0.0.0.0

  portai-backend:
    build: .
    container_name: portai-backend
    ports:
      - "8000:8000"
    environment:
      - OLLAMA_HOST=http://ollama:11434
      - LLM_MODEL=deepseek-r1:1.5b
      - LLM_TIMEOUT_S=30
    depends_on:
      - ollama
    volumes:
      - ./db:/app/db

volumes:
  ollama:
```

Run with Docker Compose:

```bash
# Start services
docker-compose up -d

# Pull model in Ollama container
docker-compose exec ollama ollama pull deepseek-r1:1.5b

# Check health
curl http://localhost:8000/api/health/llm
```

## Model Recommendations

### Small Models (2-4GB RAM)
- `deepseek-r1:1.5b` (default) - Fast, good for classification
- `llama2:7b` - Balanced performance
- `mistral:7b` - Good for reasoning

### Medium Models (8-16GB RAM)
- `llama2:13b` - Better quality responses
- `codellama:13b` - Good for code generation

### Large Models (16GB+ RAM)
- `llama2:70b` - High quality, slow
- `gpt4all:13b` - Optimized for local inference

## Troubleshooting

### Common Issues

1. **Connection Refused**
   ```
   Error: Cannot connect to Ollama service
   ```
   - Ensure Ollama is running: `ollama serve`
   - Check the OLLAMA_HOST environment variable

2. **Model Not Found**
   ```
   Error: Model 'deepseek-r1:1.5b' not found
   ```
   - Pull the model: `ollama pull deepseek-r1:1.5b`
   - Check available models: `ollama list`

3. **Out of Memory**
   ```
   Error: OOM (Out of Memory)
   ```
   - Use a smaller model
   - Increase system RAM
   - Close other applications

4. **Timeout Errors**
   ```
   Error: Ollama service timeout
   ```
   - Increase LLM_TIMEOUT_S in environment
   - Use a faster model
   - Check system performance

### Health Check Endpoints

- **LLM Health**: `GET /api/health/llm`
- **General Health**: `GET /healthz`
- **Data Health**: `GET /api/health/data`

### Performance Tuning

1. **Model Selection**: Choose the right model for your hardware
2. **Timeout Configuration**: Adjust based on model speed
3. **Resource Monitoring**: Monitor CPU and RAM usage
4. **Batch Processing**: Process multiple requests together when possible

## Security Considerations

- Ollama runs without authentication by default
- For production, consider:
  - Network isolation
  - Authentication middleware
  - Rate limiting
  - Input validation

## Integration with PortAI

The LLM service integrates with PortAI for:

- **Intent Classification**: Understanding user queries
- **Financial Analysis**: Generating insights from market data
- **Chat Responses**: Providing conversational financial advice
- **Risk Assessment**: Analyzing portfolio risks

Example usage in code:

```python
from backend.services.llm_service import llm_service

# Health check
health = llm_service.health_check()

# Chat with the model
response = llm_service.chat([
    {"role": "system", "content": "You are a financial advisor."},
    {"role": "user", "content": "What should I invest in?"}
])
```
