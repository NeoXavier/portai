# llm_service.py - Ollama LLM service
"""
Service for interacting with Ollama-hosted LLM models.
Provides health checks, model management, and chat functionality.
"""

import os
import logging
import requests
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# Import mock client for fallback
try:
    from .mock_llm_client import MockLLMClient
except ImportError:
    MockLLMClient = None

class OllamaService:
    """Service for interacting with Ollama-hosted LLM models."""
    
    def __init__(self, host: str = None, model: str = None, timeout: int = None):
        """
        Initialize Ollama service.
        
        Args:
            host: Ollama host URL (defaults to OLLAMA_HOST env var or http://127.0.0.1:11434)
            model: Model name (defaults to LLM_MODEL env var or deepseek-r1:1.5b)
            timeout: Request timeout in seconds (defaults to LLM_TIMEOUT_S env var or 30)
        """
        self.host = host or os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
        self.model = model or os.getenv("LLM_MODEL", "deepseek-r1:1.5b")
        self.timeout = timeout or int(os.getenv("LLM_TIMEOUT_S", "30"))
        self.use_mock = os.getenv("MOCK_LLM", "false").lower() == "true"
        
        # Remove trailing slash from host
        if self.host.endswith('/'):
            self.host = self.host[:-1]
        
        # Initialize mock client if needed
        self.mock_client = None
        if self.use_mock and MockLLMClient:
            response_delay = float(os.getenv("MOCK_LLM_RESPONSE_DELAY", "1.0"))
            self.mock_client = MockLLMClient(response_delay=response_delay)
            logger.info(f"Initialized Ollama service with MOCK mode: response_delay={response_delay}s")
        else:
            logger.info(f"Initialized Ollama service: host={self.host}, model={self.model}, timeout={self.timeout}s")
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check Ollama service health and model availability.
        
        Returns:
            Dict with provider, model, status, and optional error details
        """
        # If using mock mode, return mock health check
        if self.use_mock and self.mock_client:
            return self.mock_client.health_check()
        
        try:
            # Check if Ollama service is running
            response = requests.get(f"{self.host}/api/tags", timeout=5)
            
            if response.status_code == 200:
                # Check if our model is available
                models_data = response.json()
                available_models = [model['name'] for model in models_data.get('models', [])]
                
                if self.model in available_models:
                    return {
                        "provider": "ollama",
                        "model": self.model,
                        "status": "ok",
                        "available_models": available_models,
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }
                else:
                    return {
                        "provider": "ollama",
                        "model": self.model,
                        "status": "error",
                        "error": f"Model '{self.model}' not found",
                        "available_models": available_models,
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }
            else:
                return {
                    "provider": "ollama",
                    "model": self.model,
                    "status": "error",
                    "error": f"Ollama service returned status {response.status_code}",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                
        except requests.exceptions.ConnectionError:
            return {
                "provider": "ollama",
                "model": self.model,
                "status": "error",
                "error": "Cannot connect to Ollama service",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        except requests.exceptions.Timeout:
            return {
                "provider": "ollama",
                "model": self.model,
                "status": "error",
                "error": "Ollama service timeout",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        except Exception as e:
            logger.error(f"Unexpected error in Ollama health check: {e}")
            return {
                "provider": "ollama",
                "model": self.model,
                "status": "error",
                "error": f"Unexpected error: {str(e)}",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> Dict[str, Any]:
        """
        Send chat messages to the Ollama model.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            **kwargs: Additional parameters for the chat request
            
        Returns:
            Dict with the model's response
            
        Raises:
            requests.exceptions.RequestException: If the request fails
        """
        try:
            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                **kwargs
            }
            
            response = requests.post(
                f"{self.host}/api/chat",
                json=payload,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama chat request failed: {e}")
            raise
    
    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Generate text from a prompt using the Ollama model.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional parameters for the generation request
            
        Returns:
            Dict with the generated text
            
        Raises:
            requests.exceptions.RequestException: If the request fails
        """
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                **kwargs
            }
            
            response = requests.post(
                f"{self.host}/api/generate",
                json=payload,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama generate request failed: {e}")
            raise
    
    def pull_model(self, model_name: str = None) -> Dict[str, Any]:
        """
        Pull a model from Ollama registry.
        
        Args:
            model_name: Name of the model to pull (defaults to self.model)
            
        Returns:
            Dict with pull status and progress information
            
        Raises:
            requests.exceptions.RequestException: If the request fails
        """
        model_to_pull = model_name or self.model
        
        try:
            payload = {
                "name": model_to_pull,
                "stream": False
            }
            
            response = requests.post(
                f"{self.host}/api/pull",
                json=payload,
                timeout=300  # Longer timeout for model pulling
            )
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama pull model request failed: {e}")
            raise
    
    def list_models(self) -> List[str]:
        """
        List available models in Ollama.
        
        Returns:
            List of model names
            
        Raises:
            requests.exceptions.RequestException: If the request fails
        """
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=5)
            response.raise_for_status()
            
            models_data = response.json()
            return [model['name'] for model in models_data.get('models', [])]
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama list models request failed: {e}")
            raise

# Global instance
llm_service = OllamaService()
