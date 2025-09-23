# test_user_management_integration.py - Integration test for user management
"""
Integration test to verify user management and trading functionality work correctly.
Run this to test TASK-008 implementation.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.user_service import UserService
from services.trading_service import TradingService
from strategy.user import UserContext, PositionInfo
from decimal import Decimal
from datetime import datetime, timezone

def test_user_service_integration():
    """Test UserService integration."""
    print("Testing UserService integration...")
    
    try:
        # Initialize service
        user_service = UserService()
        print("✅ UserService initialized successfully")
        
        # Test user creation
        test_user_id = f"test_user_{int(datetime.now().timestamp())}"
        user_context = user_service.create_user(
            user_id=test_user_id,
            email="test@example.com",
            name="Test User",
            equity=100000.0,
            risk_tolerance="MODERATE"
        )
        
        if user_context:
            print(f"✅ User created successfully: {user_context.user_id}")
            assert user_context.equity == 100000.0
            assert user_context.risk_per_trade_bps == 100  # MODERATE
            assert user_context.max_positions == 10  # MODERATE
        else:
            print("❌ User creation failed")
            return False
        
        # Test loading user context
        loaded_context = user_service.load_user_context(test_user_id)
        if loaded_context:
            print(f"✅ User context loaded successfully: {loaded_context.user_id}")
            assert loaded_context.user_id == test_user_id
            assert loaded_context.equity == 100000.0
        else:
            print("❌ User context loading failed")
            return False
        
        # Test user summary
        summary = user_service.get_user_summary(test_user_id)
        if summary:
            print(f"✅ User summary retrieved: {summary['user_id']}")
            assert summary['user_id'] == test_user_id
            assert summary['equity'] == 100000.0
        else:
            print("❌ User summary retrieval failed")
            return False
        
        print("\n🎉 All UserService tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_trading_service_integration():
    """Test TradingService integration."""
    print("\nTesting TradingService integration...")
    
    try:
        # Initialize service
        trading_service = TradingService()
        print("✅ TradingService initialized successfully")
        
        # Create a test user first
        user_service = UserService()
        test_user_id = f"trading_test_user_{int(datetime.now().timestamp())}"
        
        user_context = user_service.create_user(
            user_id=test_user_id,
            email="trading@example.com",
            name="Trading Test User",
            equity=50000.0,
            risk_tolerance="HIGH"
        )
        
        if not user_context:
            print("❌ Failed to create test user for trading")
            return False
        
        print(f"✅ Test user created: {test_user_id}")
        
        # Test order placement (buy)
        order = trading_service.place_order(
            user_id=test_user_id,
            ticker="AAPL",
            side="BUY",
            qty=10,
            price=Decimal('150.0'),
            fees=Decimal('1.0')
        )
        
        if order:
            print(f"✅ Buy order placed successfully: Order ID {order.get('id')}")
            assert order['ticker'] == 'AAPL'
            assert order['transaction_type'] == 'BUY'
            assert order['shares'] == 10.0
        else:
            print("❌ Buy order placement failed")
            return False
        
        # Test order placement (sell)
        sell_order = trading_service.place_order(
            user_id=test_user_id,
            ticker="AAPL",
            side="SELL",
            qty=5,
            price=Decimal('160.0'),
            fees=Decimal('1.0')
        )
        
        if sell_order:
            print(f"✅ Sell order placed successfully: Order ID {sell_order.get('id')}")
            assert sell_order['ticker'] == 'AAPL'
            assert sell_order['transaction_type'] == 'SELL'
            assert sell_order['shares'] == 5.0
        else:
            print("❌ Sell order placement failed")
            return False
        
        # Test position summary
        position_summary = trading_service.get_position_summary(test_user_id, "AAPL")
        if position_summary:
            print(f"✅ Position summary retrieved for AAPL")
            assert position_summary['ticker'] == 'AAPL'
            assert 'current_holding' in position_summary
            assert 'trade_history' in position_summary
        else:
            print("❌ Position summary retrieval failed")
            return False
        
        # Test order history
        order_history = trading_service.get_order_history(test_user_id, ticker="AAPL")
        if order_history:
            print(f"✅ Order history retrieved: {len(order_history)} orders")
            assert len(order_history) >= 2  # At least our buy and sell orders
        else:
            print("❌ Order history retrieval failed")
            return False
        
        # Test unrealized P&L calculation
        pnl = trading_service.calculate_unrealized_pnl(
            user_id=test_user_id,
            ticker="AAPL",
            current_price=Decimal('155.0')
        )
        if pnl:
            print(f"✅ Unrealized P&L calculated: {pnl['unrealized_pnl']}")
            assert pnl['ticker'] == 'AAPL'
            assert 'shares' in pnl
            assert 'unrealized_pnl' in pnl
        else:
            print("❌ Unrealized P&L calculation failed")
            return False
        
        print("\n🎉 All TradingService tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_user_context_validation():
    """Test user context validation."""
    print("\nTesting user context validation...")
    
    try:
        # Test risk tolerance mappings
        user_service = UserService()
        
        # Test LOW risk
        assert user_service._get_risk_per_trade('LOW') == 50
        assert user_service._get_max_positions('LOW') == 5
        
        # Test MODERATE risk
        assert user_service._get_risk_per_trade('MODERATE') == 100
        assert user_service._get_max_positions('MODERATE') == 10
        
        # Test HIGH risk
        assert user_service._get_risk_per_trade('HIGH') == 200
        assert user_service._get_max_positions('HIGH') == 20
        
        # Test default values
        assert user_service._get_risk_per_trade('UNKNOWN') == 100
        assert user_service._get_max_positions('UNKNOWN') == 10
        
        print("✅ User context validation passed")
        return True
        
    except Exception as e:
        print(f"❌ Validation test failed: {e}")
        return False

def main():
    """Run all integration tests."""
    print("=" * 60)
    print("USER MANAGEMENT INTEGRATION TESTS")
    print("=" * 60)
    
    tests = [
        test_user_service_integration,
        test_trading_service_integration,
        test_user_context_validation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 60)
    print(f"RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! TASK-008 implementation is working correctly.")
        return True
    else:
        print("❌ Some tests failed. Please check the implementation.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
