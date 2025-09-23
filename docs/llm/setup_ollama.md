# Ollama Setup and Configuration

This document describes the self-hosted LLM setup using Ollama for the PortAI system.

## Overview

PortAI uses Ollama to run a local LLM model for intent classification and chat orchestration. This provides:
- **Privacy**: All data stays local
- **Cost Control**: No per-token charges
- **Reliability**: No external API dependencies
- **Customization**: Full control over model selection and configuration

## Model Selection

### Current Model: DeepSeek-R1:1.5b

**Model**: `deepseek-r1:1.5b`  
**Provider**: DeepSeek AI  
**Size**: ~1.5 billion parameters  
**Context Length**: 64K tokens  
**Specialization**: Reasoning and tool use  

**Why This Model?**
- **Efficiency**: Small enough to run on modest hardware (4GB RAM minimum)
- **Quality**: Strong reasoning capabilities for financial analysis
- **Speed**: Fast inference for real-time chat responses
- **Reliability**: Consistent JSON output for intent classification

### Resource Requirements

#### Minimum System Requirements
- **RAM**: 4GB available memory
- **Storage**: 2GB for model files
- **CPU**: 2+ cores recommended
- **Network**: Internet for initial model download

#### Recommended System Requirements
- **RAM**: 8GB available memory
- **Storage**: 5GB for model files and cache
- **CPU**: 4+ cores with AVX support
- **GPU**: Optional NVIDIA GPU with 4GB+ VRAM for acceleration

#### Performance Expectations
- **Intent Classification**: 200-800ms per request
- **Chat Generation**: 1-3 seconds per response
- **Memory Usage**: 3-4GB during inference
- **Concurrent Requests**: 2-5 requests simultaneously

## Installation Steps

### 1. Install Ollama

#### macOS
```bash
# Download and install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Verify installation
ollama --version
```

#### Linux
```bash
# Download and install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Start Ollama service
ollama serve

# Verify installation
ollama --version
```

#### Docker (Recommended for Development)
```bash
# Run Ollama in Docker
docker run -d -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama

# Pull the model
docker exec ollama ollama pull deepseek-r1:1.5b
```

### 2. Pull the Model

```bash
# Pull the DeepSeek-R1 model
ollama pull deepseek-r1:1.5b

# Verify model is available
ollama list
```

Expected output:
```
NAME                ID              SIZE    MODIFIED
deepseek-r1:1.5b    7f2b1c8d9e0f   1.5GB   2 hours ago
```

### 3. Configure Environment Variables

Create or update your environment file:

```bash
# .env file
OLLAMA_HOST=http://localhost:11434
LLM_MODEL=deepseek-r1:1.5b
LLM_TIMEOUT_S=30
MOCK_LLM=false
```

#### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Ollama service URL |
| `LLM_MODEL` | `deepseek-r1:1.5b` | Model name to use |
| `LLM_TIMEOUT_S` | `30` | Request timeout in seconds |
| `MOCK_LLM` | `false` | Enable mock LLM for testing |
| `MOCK_LLM_RESPONSE_DELAY` | `1.0` | Mock response delay in seconds |

### 4. Test the Setup

#### Health Check
```bash
# Test Ollama service
curl http://localhost:11434/api/tags

# Expected response
{
  "models": [
    {
      "name": "deepseek-r1:1.5b",
      "modified_at": "2024-01-01T12:00:00.000Z",
      "size": 1500000000
    }
  ]
}
```

#### Direct Model Test
```bash
# Test model directly
curl http://localhost:11434/api/chat -d '{
  "model": "deepseek-r1:1.5b",
  "messages": [
    {
      "role": "user",
      "content": "Classify this: Recommend AAPL stock"
    }
  ],
  "stream": false
}'
```

#### Backend Health Check
```bash
# Test backend LLM integration
curl http://localhost:8000/api/health/llm

# Expected response
{
  "provider": "ollama",
  "model": "deepseek-r1:1.5b",
  "status": "ok",
  "available_models": ["deepseek-r1:1.5b"],
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

## Health Checks and Monitoring

### Service Health Checks

#### Ollama Service Check
```bash
# Check if Ollama is running
curl -f http://localhost:11434/api/tags || echo "Ollama not running"
```

#### Model Availability Check
```bash
# Check if model is loaded
curl http://localhost:11434/api/tags | jq '.models[] | select(.name=="deepseek-r1:1.5b")'
```

#### Backend Integration Check
```bash
# Check backend LLM service
curl http://localhost:8000/api/health/llm
```

### Monitoring Scripts

#### Health Monitor Script
```bash
#!/bin/bash
# health_monitor.sh

while true; do
    echo "$(date): Checking Ollama health..."
    
    # Check Ollama service
    if curl -s http://localhost:11434/api/tags > /dev/null; then
        echo "✅ Ollama service is running"
    else
        echo "❌ Ollama service is down"
    fi
    
    # Check model availability
    if curl -s http://localhost:11434/api/tags | grep -q "deepseek-r1:1.5b"; then
        echo "✅ Model is available"
    else
        echo "❌ Model not found"
    fi
    
    # Check backend integration
    if curl -s http://localhost:8000/api/health/llm | grep -q '"status":"ok"'; then
        echo "✅ Backend LLM integration is healthy"
    else
        echo "❌ Backend LLM integration failed"
    fi
    
    echo "---"
    sleep 30
done
```

### Docker Compose Health Checks

The system includes built-in health checks:

```yaml
# docker-compose.yml
services:
  llm:
    image: ollama/ollama
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:11434/api/tags"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
```

## Troubleshooting

### Common Issues

#### 1. Ollama Service Not Starting
```bash
# Check if port is in use
lsof -i :11434

# Kill existing process
sudo pkill ollama

# Restart Ollama
ollama serve
```

#### 2. Model Not Found
```bash
# Re-pull the model
ollama pull deepseek-r1:1.5b

# Check available models
ollama list
```

#### 3. Connection Refused
```bash
# Check Ollama status
ollama --version

# Check if service is running
ps aux | grep ollama

# Restart service
ollama serve
```

#### 4. Memory Issues
```bash
# Check memory usage
free -h

# Monitor Ollama memory usage
ps aux | grep ollama

# Restart Ollama to free memory
sudo pkill ollama && ollama serve
```

#### 5. Slow Responses
```bash
# Check system resources
htop

# Monitor Ollama logs
journalctl -u ollama -f

# Consider model optimization
ollama run deepseek-r1:1.5b --help
```

### Log Analysis

#### Ollama Logs
```bash
# View Ollama logs
journalctl -u ollama -f

# Or if running in Docker
docker logs ollama -f
```

#### Backend LLM Logs
```bash
# Check backend logs for LLM errors
tail -f logs/backend.log | grep -i "llm\|ollama"
```

### Performance Tuning

#### Memory Optimization
```bash
# Set Ollama memory limits
export OLLAMA_MAX_LOADED_MODELS=1
export OLLAMA_MAX_QUEUE=10

# Restart Ollama
sudo systemctl restart ollama
```

#### GPU Acceleration (Optional)
```bash
# Install NVIDIA drivers and CUDA
# Then Ollama will automatically use GPU if available

# Verify GPU usage
nvidia-smi
```

## Alternative Models

If you need different capabilities, consider these alternatives:

### Smaller/Faster Models
- `deepseek-coder:1.3b` - Faster, good for simple tasks
- `llama3.2:1b` - Very fast, basic reasoning

### Larger/More Capable Models
- `deepseek-r1:7b` - Better reasoning, requires more RAM
- `llama3.2:3b` - Balanced performance and capability

### Model Switching
```bash
# Pull new model
ollama pull deepseek-r1:7b

# Update environment variable
export LLM_MODEL=deepseek-r1:7b

# Restart backend
docker-compose restart backend
```

## Security Considerations

### Network Security
- Ollama runs on localhost by default
- No external network access required
- Consider firewall rules for production

### Data Privacy
- All data stays local
- No data sent to external services
- Model weights are downloaded once

### Resource Limits
- Set memory limits to prevent OOM
- Monitor CPU usage
- Implement request rate limiting

## Backup and Recovery

### Model Backup
```bash
# Backup model files
tar -czf ollama-models-backup.tar.gz ~/.ollama/models/

# Restore model files
tar -xzf ollama-models-backup.tar.gz -C ~/.ollama/
```

### Configuration Backup
```bash
# Backup configuration
cp .env .env.backup
cp docker-compose.yml docker-compose.yml.backup
```

## Production Deployment

### Docker Compose Production
```yaml
version: '3.8'
services:
  llm:
    image: ollama/ollama
    volumes:
      - ollama_models:/root/.ollama
    ports:
      - "11434:11434"
    environment:
      - OLLAMA_MAX_LOADED_MODELS=1
      - OLLAMA_MAX_QUEUE=10
    deploy:
      resources:
        limits:
          memory: 6G
        reservations:
          memory: 4G
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:11434/api/tags"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  ollama_models:
```

### Kubernetes Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ollama
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ollama
  template:
    metadata:
      labels:
        app: ollama
    spec:
      containers:
      - name: ollama
        image: ollama/ollama
        ports:
        - containerPort: 11434
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
          limits:
            memory: "6Gi"
            cpu: "4"
        volumeMounts:
        - name: models
          mountPath: /root/.ollama
      volumes:
      - name: models
        persistentVolumeClaim:
          claimName: ollama-models-pvc
```

This setup provides a robust, self-hosted LLM solution for the PortAI system with comprehensive monitoring and troubleshooting capabilities.
