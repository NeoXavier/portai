# API Docs

This folder contains the versioned OpenAPI schema and example payloads as defined in `TASK-003`.

## Available Endpoints

- **POST** `/api/v1/classify` - Classify user intent
- **POST** `/api/v1/predict` - Get stock price prediction  
- **POST** `/api/v1/chat` - Chat with AI financial advisor
- **GET** `/api/v1/news` - Get financial news
- **GET** `/api/v1/price/{ticker}` - Get current stock price
- **GET** `/healthz` - Health check endpoint

## OpenAPI Schema

- `openapi.json` - Complete OpenAPI 3.0.2 specification
- Interactive docs available at `/api/v1/docs` when backend is running
- ReDoc available at `/api/v1/redoc`

## Implementation Status

✅ **TASK-003 Completed** - All endpoints implemented with comprehensive DTOs
- Mock implementations ready for testing
- Full OpenAPI schema generated
- Ready for TASK-004 (SQLite schema) and TASK-005 (Data fetchers)

See `docs/decisions/TASK-003.md` for implementation details.

