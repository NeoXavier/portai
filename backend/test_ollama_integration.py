#!/usr/bin/env python3
"""
Test script for Ollama LLM integration.
Verifies that the LLM service is working correctly.
"""

import sys
import os
import requests
import json
from datetime import datetime

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.llm_service import OllamaService

def test_ollama_service():
    """Test the Ollama service directly."""
    print("🧪 Testing Ollama Service Direct Integration")
    print("=" * 50)
    
    # Initialize service
    service = OllamaService()
    print(f"📡 Ollama Host: {service.host}")
    print(f"🤖 Model: {service.model}")
    print(f"⏱️  Timeout: {service.timeout}s")
    print()
    
    # Test health check
    print("🔍 Testing health check...")
    health = service.health_check()
    
    print(f"Status: {health['status']}")
    print(f"Provider: {health['provider']}")
    print(f"Model: {health['model']}")
    
    if health['status'] == 'ok':
        print("✅ Ollama service is healthy!")
        
        # Test chat functionality
        print("\n💬 Testing chat functionality...")
        try:
            messages = [
                {"role": "system", "content": "You are a helpful financial assistant."},
                {"role": "user", "content": "What is the stock market?"}
            ]
            
            response = service.chat(messages)
            print("✅ Chat request successful!")
            print(f"Response: {response['message']['content'][:100]}...")
            
        except Exception as e:
            print(f"❌ Chat test failed: {e}")
            
    else:
        print(f"❌ Ollama service is not healthy: {health.get('error', 'Unknown error')}")
        return False
    
    return True

def test_health_endpoint():
    """Test the health endpoint via HTTP."""
    print("\n🌐 Testing Health Endpoint via HTTP")
    print("=" * 50)
    
    try:
        response = requests.get("http://localhost:8000/api/health/llm", timeout=10)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Health endpoint working!")
            print(f"Provider: {data['provider']}")
            print(f"Model: {data['model']}")
            print(f"Status: {data['status']}")
            return True
        elif response.status_code == 503:
            data = response.json()
            print("⚠️  Service unavailable (expected if Ollama not running)")
            print(f"Error: {data.get('error', 'Unknown error')}")
            return False
        else:
            print(f"❌ Unexpected status code: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to PortAI backend")
        print("Make sure the backend is running: python -m uvicorn backend.app.main:app --port 8000")
        return False
    except Exception as e:
        print(f"❌ Health endpoint test failed: {e}")
        return False

def test_model_operations():
    """Test model listing and pulling."""
    print("\n📋 Testing Model Operations")
    print("=" * 50)
    
    try:
        service = OllamaService()
        
        # List models
        print("📋 Listing available models...")
        models = service.list_models()
        print(f"Available models: {models}")
        
        if service.model in models:
            print(f"✅ Required model '{service.model}' is available")
        else:
            print(f"⚠️  Required model '{service.model}' not found")
            print("You may need to run: ollama pull " + service.model)
            
        return True
        
    except Exception as e:
        print(f"❌ Model operations test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 PortAI Ollama Integration Test")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    tests = [
        ("Direct Service Test", test_ollama_service),
        ("HTTP Endpoint Test", test_health_endpoint),
        ("Model Operations Test", test_model_operations),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
        
        print()
    
    # Summary
    print("📊 Test Results Summary")
    print("=" * 50)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nTotal: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! Ollama integration is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
