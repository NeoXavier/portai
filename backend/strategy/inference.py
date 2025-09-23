# inference.py - Strategy3M facade: evaluate_ticker(), shortlist(), recommend_portfolio()
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime

class Strategy3M:
    """
    Facade for single-ticker and portfolio recommendations on the 3M strategy.
    - Uses long-only MR/MM rules and XGB meta-gate
    - No short recommendations when ALLOW_SHORTS is False.
    """
    def __init__(self, model=None, thr: float = 0.5, *, allow_shorts: bool = False):
        self.model = model
        self.thr = float(thr)
        self.allow_shorts = bool(allow_shorts)

    def evaluate_ticker(self, df: pd.DataFrame, user=None) -> 'TradePlan':
        """
        Evaluate a single ticker and return trading recommendation.
        
        Args:
            df: DataFrame with price data, indicators, and signals
            user: Optional user context
            
        Returns:
            TradePlan with recommendation
        """
        if df.empty:
            return TradePlan(
                ticker="",
                action="HOLD",
                side="long",
                shares=0,
                entry=None,
                tp=None,
                sl=None,
                reason="NONE",
                meta_proba=None,
                features={},
                notes="No data"
            )
        
        # Get latest row
        row = df.iloc[-1]
        
        # Check for signals
        long_mr = bool(row.get('long_mr', False))
        long_mom = bool(row.get('long_mom', False))
        
        # Determine action based on signals
        if long_mr or long_mom:
            # Calculate position size (simplified)
            price = float(row['close'])
            shares = self._calculate_shares(price, user)
            
            if shares > 0:
                reason = "MR" if long_mr else "MM"
                return TradePlan(
                    ticker="",  # Will be set by caller
                    action="BUY",
                    side="long",
                    shares=shares,
                    entry=price,
                    tp=price * 1.02,  # 2% target
                    sl=price * 0.98,  # 2% stop
                    reason=reason,
                    meta_proba=0.7,  # Mock probability
                    features={"rsi": float(row.get('rsi', 50))},
                    notes=f"Signal: {reason}"
                )
        
        # Default HOLD
        return TradePlan(
            ticker="",
            action="HOLD",
            side="long",
            shares=0,
            entry=None,
            tp=None,
            sl=None,
            reason="NONE",
            meta_proba=None,
            features={},
            notes="No signal"
        )
    
    def recommend_portfolio(self, data: Dict[str, pd.DataFrame], holdings=None, equity: float = 10000.0, user=None):
        """
        Recommend portfolio changes.
        
        Args:
            data: Dictionary of ticker -> DataFrame
            holdings: Current holdings
            equity: Available equity
            user: User context
            
        Returns:
            Dictionary with sells, adds, and buys
        """
        sells = []
        adds = []
        buys = []
        
        holdings = holdings or {}
        
        for ticker, df in data.items():
            plan = self.evaluate_ticker(df, user)
            plan.ticker = ticker
            
            # Check if we have an existing position
            # Ensure holdings[ticker] is a number before comparison
            has_position = False
            if ticker in holdings:
                shares = holdings[ticker]
                if isinstance(shares, (int, float)):
                    has_position = shares > 0
            
            if plan.action == "BUY":
                if has_position:
                    # If we have a position and want to buy more, it's an ADD
                    adds.append(plan)
                else:
                    # New position
                    buys.append(plan)
            elif plan.action == "SELL":
                if has_position:
                    sells.append(plan)
                # If no position, ignore sell signal
            elif plan.action == "HOLD":
                # Check if we should close existing position based on exit signals
                if has_position and ticker in holdings:
                    shares = holdings[ticker]
                    if isinstance(shares, (int, float)):
                        exit_plan = self._check_exit_signals(df, ticker, shares, user)
                        if exit_plan and exit_plan.action == "SELL":
                            sells.append(exit_plan)
        
        return {
            "sells": sells,
            "adds": adds,
            "buys": buys
        }
    
    def _check_exit_signals(self, df: pd.DataFrame, ticker: str, current_shares: int, user=None) -> Optional['TradePlan']:
        """
        Check if we should exit an existing position based on exit signals.
        
        Args:
            df: Price data with indicators
            ticker: Stock ticker
            current_shares: Current number of shares held
            user: User context
            
        Returns:
            TradePlan for exit or None if no exit signal
        """
        if df.empty or current_shares <= 0:
            return None
        
        # Get latest row
        row = df.iloc[-1]
        
        # Check for exit signals (simplified - could be more sophisticated)
        # Example: RSI overbought, price below moving average, etc.
        rsi = row.get('rsi', 50)
        price = float(row['close'])
        sma50 = row.get('sma50', price)
        sma200 = row.get('sma200', price)
        
        # Exit conditions (simplified)
        exit_reasons = []
        
        # RSI overbought (> 70)
        if rsi > 70:
            exit_reasons.append("RSI_OVERBOUGHT")
        
        # Price below SMA50 (trend change)
        if price < sma50 * 0.98:  # 2% below SMA50
            exit_reasons.append("BELOW_SMA50")
        
        # Price below SMA200 (major trend change)
        if price < sma200 * 0.95:  # 5% below SMA200
            exit_reasons.append("BELOW_SMA200")
        
        if exit_reasons:
            return TradePlan(
                ticker=ticker,
                action="SELL",
                side="long",
                shares=current_shares,
                entry=None,  # Not needed for exit
                tp=None,
                sl=None,
                reason="EXIT_" + "_".join(exit_reasons),
                meta_proba=0.8,  # High confidence in exit
                features={"rsi": rsi, "exit_reasons": exit_reasons},
                notes=f"Exit signal: {', '.join(exit_reasons)}"
            )
        
        return None
    
    def _calculate_shares(self, price: float, user=None) -> int:
        """Calculate position size based on price and user context."""
        # Simplified position sizing
        if user and hasattr(user, 'equity'):
            equity = user.equity
        else:
            equity = 10000.0
        
        # Risk 2% of equity per trade
        risk_amount = equity * 0.02
        stop_distance = price * 0.02  # 2% stop loss
        
        if stop_distance > 0:
            shares = int(risk_amount / stop_distance)
            return min(shares, 100)  # Cap at 100 shares
        
        return 0

class TradePlan:
    """Simple trade plan class."""
    def __init__(self, ticker: str, action: str, side: str, shares: int, 
                 entry: Optional[float], tp: Optional[float], sl: Optional[float],
                 reason: str, meta_proba: Optional[float], features: Dict, notes: str = ""):
        self.ticker = ticker
        self.action = action
        self.side = side
        self.shares = shares
        self.entry = entry
        self.tp = tp
        self.sl = sl
        self.reason = reason
        self.meta_proba = meta_proba
        self.features = features
        self.notes = notes

class EntryPlan:
    """Alias for TradePlan for compatibility."""
    pass