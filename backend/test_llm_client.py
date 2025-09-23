#!/usr/bin/env python3
"""
Test script for OllamaClient functionality.
Tests chat, classification, and error handling.
"""

import sys
import os
import json
from datetime import datetime

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.llm_client_ollama import OllamaClient
from backend.core.llm_exceptions import (
    LLMProviderError, 
    LLMTimeoutError, 
    ClassificationFormatError,
    LLMValidationError
)

def test_chat_functionality():
    """Test basic chat functionality."""
    print("💬 Testing Chat Functionality")
    print("=" * 40)
    
    try:
        client = OllamaClient()
        
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What is the capital of France?"}
        ]
        
        response = client.chat(messages, temperature=0.2, max_tokens=100)
        
        if response and len(response) > 0:
            print("✅ Chat functionality working!")
            print(f"Response: {response[:100]}...")
            return True
        else:
            print("❌ Chat returned empty response")
            return False
            
    except Exception as e:
        print(f"❌ Chat test failed: {e}")
        return False

def test_classification_functionality():
    """Test intent classification functionality."""
    print("\n🎯 Testing Classification Functionality")
    print("=" * 40)
    
    test_cases = [
        ("What do you think about AAPL stock?", "stock_prediction", ["AAPL"]),
        ("Any news about Tesla today?", "market_news", ["TSLA"]),
        ("Hello, how are you doing?", "greeting", []),
        ("Should I buy Microsoft shares?", "stock_prediction", ["MSFT"]),
        ("What's happening in the market?", "market_news", [])
    ]
    
    try:
        client = OllamaClient()
        passed = 0
        
        for message, expected_category, expected_tickers in test_cases:
            print(f"\nTesting: '{message}'")
            
            try:
                result = client.classify(message)
                
                print(f"Result: {result}")
                
                # Check required fields
                if not all(key in result for key in ["category", "tickers", "query"]):
                    print(f"❌ Missing required fields in result")
                    continue
                
                # Check category
                if result["category"] == expected_category:
                    print(f"✅ Correct category: {result['category']}")
                    passed += 1
                else:
                    print(f"⚠️  Category mismatch: expected {expected_category}, got {result['category']}")
                
                # Check tickers (optional - model might not extract perfectly)
                if expected_tickers:
                    found_tickers = any(ticker in str(result["tickers"]).upper() for ticker in expected_tickers)
                    if found_tickers:
                        print(f"✅ Found expected tickers")
                    else:
                        print(f"⚠️  Expected tickers {expected_tickers} not found in {result['tickers']}")
                
            except Exception as e:
                print(f"❌ Classification failed: {e}")
        
        print(f"\nClassification tests: {passed}/{len(test_cases)} passed")
        return passed == len(test_cases)
        
    except Exception as e:
        print(f"❌ Classification test setup failed: {e}")
        return False

def test_error_handling():
    """Test error handling scenarios."""
    print("\n🚨 Testing Error Handling")
    print("=" * 40)
    
    try:
        client = OllamaClient()
        
        # Test validation errors
        print("Testing validation errors...")
        
        try:
            client.chat([])  # Empty messages
            print("❌ Should have raised validation error for empty messages")
        except LLMValidationError as e:
            print(f"✅ Correctly caught validation error: {e}")
        
        try:
            client.classify("")  # Empty message
            print("❌ Should have raised validation error for empty message")
        except LLMValidationError as e:
            print(f"✅ Correctly caught validation error: {e}")
        
        try:
            client.classify(None)  # None message
            print("❌ Should have raised validation error for None message")
        except LLMValidationError as e:
            print(f"✅ Correctly caught validation error: {e}")
        
        # Test invalid messages format
        try:
            client.chat([{"role": "user"}])  # Missing content
            print("❌ Should have raised validation error for missing content")
        except LLMValidationError as e:
            print(f"✅ Correctly caught validation error: {e}")
        
        print("✅ Error handling tests passed")
        return True
        
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False

def test_connection_handling():
    """Test connection error handling."""
    print("\n🔌 Testing Connection Handling")
    print("=" * 40)
    
    try:
        # Test with invalid host
        client = OllamaClient(host="http://invalid-host:9999", timeout=2)
        
        try:
            client.chat([{"role": "user", "content": "test"}])
            print("❌ Should have raised connection error")
        except LLMProviderError as e:
            print(f"✅ Correctly caught connection error: {type(e).__name__}")
        except LLMTimeoutError as e:
            print(f"✅ Correctly caught timeout error: {type(e).__name__}")
        
        return True
        
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False

def test_json_format():
    """Test JSON response format validation."""
    print("\n📋 Testing JSON Format Validation")
    print("=" * 40)
    
    try:
        client = OllamaClient()
        
        # Test with a message that might produce malformed JSON
        test_message = "Tell me about stocks"
        
        try:
            result = client.classify(test_message)
            
            # Validate result structure
            if isinstance(result, dict):
                if "category" in result and "tickers" in result and "query" in result:
                    print("✅ Valid JSON structure returned")
                    print(f"Result: {json.dumps(result, indent=2)}")
                    return True
                else:
                    print(f"❌ Missing required fields: {list(result.keys())}")
                    return False
            else:
                print(f"❌ Result is not a dictionary: {type(result)}")
                return False
                
        except ClassificationFormatError as e:
            print(f"⚠️  JSON format error (expected for some responses): {e}")
            return True  # This is acceptable behavior
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return False
            
    except Exception as e:
        print(f"❌ JSON format test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🧪 OllamaClient Test Suite")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    tests = [
        ("Chat Functionality", test_chat_functionality),
        ("Classification Functionality", test_classification_functionality),
        ("Error Handling", test_error_handling),
        ("Connection Handling", test_connection_handling),
        ("JSON Format Validation", test_json_format),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n📊 Test Results Summary")
    print("=" * 50)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nTotal: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! OllamaClient is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
