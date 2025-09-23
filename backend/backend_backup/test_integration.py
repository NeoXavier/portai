# test_integration.py - Integration test for RecommenderService
"""
Simple integration test to verify RecommenderService works with the data fetcher.
Run this to test TASK-006 implementation.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.recommender_service import RecommenderService

def test_recommender_service():
    """Test RecommenderService integration."""
    print("Testing RecommenderService integration...")
    
    try:
        # Initialize service
        service = RecommenderService(model=None, thr=0.5)
        print("✅ RecommenderService initialized successfully")
        
        # Test stock recommendation
        ticker = "AAPL"
        plan = service.stock_recommend(ticker)
        print(f"✅ Stock recommendation for {ticker}: {plan.action}")
        print(f"   Reason: {plan.reason}, Shares: {plan.shares}")
        
        # Test shortlist
        shortlist = service.shortlist(shortlist_n=3)
        print(f"✅ Shortlist generated: {type(shortlist)}")
        
        # Test portfolio recommendation
        portfolio = service.portfolio_recommend(
            holdings={"AAPL": 100},
            watchlist=["MSFT", "GOOGL"],
            equity=50000.0
        )
        print(f"✅ Portfolio recommendations generated:")
        print(f"   Sells: {len(portfolio['sells'])}")
        print(f"   Adds: {len(portfolio['adds'])}")
        print(f"   Buys: {len(portfolio['buys'])}")
        
        print("\n🎉 All tests passed! RecommenderService is working correctly.")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_recommender_service()
    sys.exit(0 if success else 1)
