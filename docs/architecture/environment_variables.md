# Environment Variables Configuration

This document provides comprehensive environment variable tables for each component in the PortAI system.

## Frontend Environment Variables

### Core Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `VITE_API_BASE_URL` | Backend API base URL | `http://localhost:8000` | Yes | All |
| `VITE_ENVIRONMENT` | Application environment | `development` | No | All |
| `VITE_DEBUG` | Enable debug mode | `false` | No | Development |

### Frontend Build Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `VITE_BUILD_MODE` | Build mode (dev/prod) | `development` | No | Build |
| `VITE_SOURCE_MAP` | Enable source maps | `true` | No | Development |
| `VITE_ANALYZE_BUNDLE` | Bundle analysis | `false` | No | Build |

### Frontend Runtime Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `VITE_APP_NAME` | Application name | `PortAI` | No | All |
| `VITE_APP_VERSION` | Application version | `1.0.0` | No | All |
| `VITE_ENABLE_ANALYTICS` | Enable analytics | `false` | No | Production |

## Backend Environment Variables

### Core Server Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `ENVIRONMENT` | Server environment | `development` | Yes | All |
| `DEBUG` | Enable debug mode | `false` | No | Development |
| `LOG_LEVEL` | Logging level | `INFO` | No | All |
| `HOST` | Server host | `0.0.0.0` | No | All |
| `PORT` | Server port | `8000` | No | All |
| `WORKERS` | Number of workers | `1` | No | Production |

### CORS Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:8080,http://127.0.0.1:8080,http://localhost:3000,http://127.0.0.1:3000` | No | All |

### Database Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `DATABASE_URL` | Database connection string | `sqlite:///./db/portai.db` | Yes | All |
| `DB_PATH` | SQLite database file path | `./db/portai.db` | No | Development |
| `DB_POOL_SIZE` | Connection pool size | `10` | No | Production |
| `DB_TIMEOUT` | Connection timeout (seconds) | `30` | No | All |

### Security Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `SECRET_KEY` | JWT secret key | `None` | Yes | Production |
| `JWT_EXPIRY` | JWT token expiry (hours) | `24` | No | All |
| `BCRYPT_ROUNDS` | Password hashing rounds | `12` | No | All |
| `ALLOWED_ORIGINS` | Additional allowed origins | `None` | No | Production |

## LLM Service Environment Variables

### Ollama Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `OLLAMA_HOST` | Ollama server URL | `http://127.0.0.1:11434` | Yes | All |
| `LLM_MODEL` | LLM model name | `deepseek-r1:1.5b` | Yes | All |
| `LLM_TIMEOUT_S` | LLM request timeout | `30` | No | All |
| `OLLAMA_MODELS_PATH` | Models storage path | `/root/.ollama/models` | No | Docker |

### Mock LLM Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `MOCK_LLM` | Enable mock LLM | `false` | No | Development |
| `MOCK_LLM_RESPONSE_DELAY` | Mock response delay (ms) | `1000` | No | Development |
| `MOCK_LLM_ERROR_RATE` | Mock error rate (0-1) | `0.0` | No | Development |

### LLM Performance Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `LLM_TEMPERATURE` | Response creativity (0-1) | `0.1` | No | All |
| `LLM_MAX_TOKENS` | Maximum response tokens | `200` | No | All |
| `LLM_RETRY_ATTEMPTS` | Retry attempts on failure | `3` | No | All |
| `LLM_CACHE_ENABLED` | Enable response caching | `true` | No | All |

## External API Configuration

### Yahoo Finance API
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `YFINANCE_TIMEOUT` | API request timeout | `10` | No | All |
| `YFINANCE_RETRY_ATTEMPTS` | Retry attempts | `3` | No | All |
| `YFINANCE_RATE_LIMIT` | Requests per minute | `60` | No | All |

### NewsAPI Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `NEWSAPI_KEY` | NewsAPI authentication key | `None` | Yes | Production |
| `NEWSAPI_TIMEOUT` | API request timeout | `10` | No | All |
| `NEWSAPI_RETRY_ATTEMPTS` | Retry attempts | `3` | No | All |
| `NEWSAPI_RATE_LIMIT` | Requests per day | `1000` | No | All |

## ML Model Configuration

### Model Training Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `ML_MODEL_PATH` | Model storage path | `./models/` | No | All |
| `ML_BATCH_SIZE` | Training batch size | `32` | No | Training |
| `ML_EPOCHS` | Training epochs | `100` | No | Training |
| `ML_LEARNING_RATE` | Learning rate | `0.001` | No | Training |

### Model Inference Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `ML_PREDICTION_TIMEOUT` | Inference timeout | `5` | No | All |
| `ML_CACHE_PREDICTIONS` | Cache predictions | `true` | No | All |
| `ML_CACHE_TTL` | Cache TTL (minutes) | `15` | No | All |

## Docker Configuration

### Docker Compose Environment
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `COMPOSE_PROJECT_NAME` | Docker project name | `portai` | No | Docker |
| `COMPOSE_FILE` | Compose file path | `docker-compose.yml` | No | Docker |
| `DOCKER_BUILDKIT` | Enable BuildKit | `1` | No | Docker |

### Container Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `CONTAINER_MEMORY_LIMIT` | Memory limit | `512m` | No | Docker |
| `CONTAINER_CPU_LIMIT` | CPU limit | `0.5` | No | Docker |
| `CONTAINER_RESTART_POLICY` | Restart policy | `unless-stopped` | No | Docker |

## Monitoring and Observability

### Logging Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `LOG_FORMAT` | Log format (json/text) | `text` | No | All |
| `LOG_FILE_PATH` | Log file path | `None` | No | Production |
| `LOG_ROTATION_SIZE` | Log rotation size | `10MB` | No | Production |
| `LOG_RETENTION_DAYS` | Log retention days | `30` | No | Production |

### Metrics Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `METRICS_ENABLED` | Enable metrics collection | `true` | No | All |
| `METRICS_PORT` | Metrics server port | `9090` | No | All |
| `METRICS_PATH` | Metrics endpoint path | `/metrics` | No | All |

### Health Check Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `HEALTH_CHECK_INTERVAL` | Health check interval (s) | `30` | No | All |
| `HEALTH_CHECK_TIMEOUT` | Health check timeout (s) | `5` | No | All |
| `HEALTH_CHECK_RETRIES` | Health check retries | `3` | No | All |

## Development Environment

### Development Tools
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `DEV_HOT_RELOAD` | Enable hot reload | `true` | No | Development |
| `DEV_DEBUG_TOOLBAR` | Enable debug toolbar | `false` | No | Development |
| `DEV_MOCK_EXTERNAL_APIS` | Mock external APIs | `false` | No | Development |

### Testing Configuration
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `TEST_DATABASE_URL` | Test database URL | `sqlite:///./test.db` | No | Testing |
| `TEST_MOCK_LLM` | Use mock LLM in tests | `true` | No | Testing |
| `TEST_TIMEOUT` | Test timeout (seconds) | `30` | No | Testing |

## Production Environment

### Production Security
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `PROD_HTTPS_ONLY` | Force HTTPS | `true` | No | Production |
| `PROD_SECURE_COOKIES` | Secure cookies | `true` | No | Production |
| `PROD_CSP_ENABLED` | Content Security Policy | `true` | No | Production |

### Production Performance
| Variable | Purpose | Default Value | Required | Environment |
|----------|---------|---------------|----------|-------------|
| `PROD_WORKERS` | Number of workers | `4` | No | Production |
| `PROD_WORKER_CLASS` | Worker class | `uvicorn.workers.UvicornWorker` | No | Production |
| `PROD_MAX_REQUESTS` | Max requests per worker | `1000` | No | Production |

## Environment-Specific Configurations

### Development Environment
```bash
# .env.development
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
MOCK_LLM=true
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
DATABASE_URL=sqlite:///./db/portai_dev.db
```

### Production Environment
```bash
# .env.production
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
SECRET_KEY=your-secure-secret-key
CORS_ORIGINS=https://yourdomain.com
DATABASE_URL=sqlite:///./db/portai.db
OLLAMA_HOST=http://llm:11434
NEWSAPI_KEY=your-newsapi-key
```

### Testing Environment
```bash
# .env.testing
ENVIRONMENT=testing
TEST_DATABASE_URL=sqlite:///./test.db
MOCK_LLM=true
MOCK_EXTERNAL_APIS=true
LOG_LEVEL=WARNING
```

## Environment Variable Validation

### Required Variables by Environment
| Environment | Required Variables |
|-------------|-------------------|
| **Development** | `DATABASE_URL`, `OLLAMA_HOST` |
| **Production** | `SECRET_KEY`, `NEWSAPI_KEY`, `DATABASE_URL`, `OLLAMA_HOST` |
| **Testing** | `TEST_DATABASE_URL` |
| **Docker** | `DATABASE_URL`, `OLLAMA_HOST`, `CORS_ORIGINS` |

### Variable Validation Rules
| Variable | Validation Rule | Error Message |
|----------|----------------|---------------|
| `PORT` | Must be integer 1-65535 | Invalid port number |
| `LLM_TIMEOUT_S` | Must be positive integer | Invalid timeout value |
| `CORS_ORIGINS` | Must be comma-separated URLs | Invalid CORS origins format |
| `DATABASE_URL` | Must be valid SQLite URL | Invalid database URL |

## Environment Variable Loading Order

1. **System Environment Variables** (highest priority)
2. **Environment-specific .env files** (`.env.production`, `.env.development`)
3. **Default .env file**
4. **Default values in code** (lowest priority)

## Security Considerations

### Sensitive Variables
| Variable | Security Level | Handling |
|----------|----------------|----------|
| `SECRET_KEY` | Critical | Encrypt in production, never commit |
| `NEWSAPI_KEY` | High | Store securely, rotate regularly |
| `DATABASE_URL` | Medium | Use connection pooling, limit access |
| `OLLAMA_HOST` | Low | Internal network only |

### Environment Variable Protection
- Never commit `.env` files to version control
- Use environment-specific files for different deployments
- Rotate secrets regularly in production
- Use secure secret management services (AWS Secrets Manager, etc.)
- Implement proper access controls for environment variables
