#!/bin/bash

# Pull Ollama model script for PortAI
# This script pulls the required Ollama model for the application

set -e

MODEL_NAME="deepseek-r1:1.5b"
OLLAMA_HOST="${OLLAMA_HOST:-http://localhost:11434}"

echo "🤖 Pulling Ollama model: $MODEL_NAME"
echo "📍 Ollama host: $OLLAMA_HOST"

# Check if Ollama is running
echo "🔍 Checking if Ollama is running..."
if ! curl -s "$OLLAMA_HOST/api/tags" > /dev/null; then
    echo "❌ Ollama is not running at $OLLAMA_HOST"
    echo "💡 Please start Ollama first:"
    echo "   docker-compose up -d llm"
    echo "   # or"
    echo "   ollama serve"
    exit 1
fi

echo "✅ Ollama is running"

# Check if model is already pulled
echo "🔍 Checking if model is already available..."
if curl -s "$OLLAMA_HOST/api/tags" | grep -q "$MODEL_NAME"; then
    echo "✅ Model $MODEL_NAME is already available"
    exit 0
fi

echo "📥 Pulling model $MODEL_NAME..."
if curl -X POST "$OLLAMA_HOST/api/pull" \
    -H "Content-Type: application/json" \
    -d "{\"name\":\"$MODEL_NAME\"}" \
    --no-buffer; then
    echo "✅ Model $MODEL_NAME pulled successfully!"
else
    echo "❌ Failed to pull model $MODEL_NAME"
    exit 1
fi

echo "🎉 Model setup complete!"
