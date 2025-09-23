# Risk Management and Position Sizing

This document explains the risk management framework, position sizing rules, risk caps, trailing stops, and constraints implemented in the PortAI trading system.

## Overview

The PortAI risk management system implements a comprehensive framework to:
- **Control individual trade risk** through position sizing
- **Limit portfolio exposure** through position caps and sector limits
- **Manage drawdown** through trailing stops and exit rules
- **Ensure capital preservation** through risk budgeting

## Position Sizing Framework

### Risk-Based Position Sizing

Position size is calculated based on the amount of capital at risk, not the amount invested:

$$Shares = \frac{Risk Amount}{Stop Distance \times Price}$$

Where:
- $Risk Amount = Equity \times Risk Per Trade$
- $Stop Distance = Entry Price \times Stop Loss Percentage$

#### Core Formula

```python
def calculate_position_size(equity, price, risk_per_trade=0.02, stop_loss=0.02):
    """
    Calculate position size based on risk management.
    
    Args:
        equity: Total portfolio equity
        price: Entry price per share
        risk_per_trade: Risk as percentage of equity (default 2%)
        stop_loss: Stop loss as percentage of entry price (default 2%)
    
    Returns:
        Number of shares to purchase
    """
    risk_amount = equity * risk_per_trade
    stop_distance = price * stop_loss
    
    if stop_distance > 0 and price > 0:
        shares = int(risk_amount / stop_distance)
        return min(shares, MAX_SHARES_PER_POSITION)
    
    return 0
```

### Risk Parameters

| Parameter | Default Value | Description |
|-----------|---------------|-------------|
| Risk Per Trade | 2% | Maximum risk per trade as % of equity |
| Stop Loss Distance | 2% | Initial stop loss from entry price |
| Take Profit Target | 2% | Take profit target from entry price |
| Max Shares Per Position | 100 | Maximum shares per individual position |
| Max Positions | 10 | Maximum concurrent positions |

### Numeric Examples

#### Example 1: Standard Position Sizing

**Given:**
- Portfolio Equity: $100,000
- Risk Per Trade: 2%
- Entry Price: $150.00
- Stop Loss: 2%

**Calculation:**
- Risk Amount = $100,000 × 0.02 = $2,000
- Stop Distance = $150.00 × 0.02 = $3.00
- Shares = $2,000 ÷ $3.00 = 666.67 → 666 shares
- Position Value = 666 × $150.00 = $99,900

**Risk Check:**
- Actual Risk = 666 × $3.00 = $1,998 (≈ 2% of equity) ✓

#### Example 2: High-Price Stock

**Given:**
- Portfolio Equity: $50,000
- Risk Per Trade: 2%
- Entry Price: $500.00
- Stop Loss: 2%

**Calculation:**
- Risk Amount = $50,000 × 0.02 = $1,000
- Stop Distance = $500.00 × 0.02 = $10.00
- Shares = $1,000 ÷ $10.00 = 100 shares
- Position Value = 100 × $500.00 = $50,000

**Risk Check:**
- Actual Risk = 100 × $10.00 = $1,000 (2% of equity) ✓

#### Example 3: Low-Price Stock

**Given:**
- Portfolio Equity: $25,000
- Risk Per Trade: 2%
- Entry Price: $25.00
- Stop Loss: 2%

**Calculation:**
- Risk Amount = $25,000 × 0.02 = $500
- Stop Distance = $25.00 × 0.02 = $0.50
- Shares = $500 ÷ $0.50 = 1,000 shares
- Position Value = 1,000 × $25.00 = $25,000
- **Capped at 100 shares** (MAX_SHARES_PER_POSITION)

**Final Result:**
- Shares = 100 (capped)
- Position Value = 100 × $25.00 = $2,500
- Actual Risk = 100 × $0.50 = $50 (0.2% of equity)

## Portfolio Risk Constraints

### Position Limits

#### Maximum Positions Constraint

```python
def check_position_limit(current_positions, max_positions=10):
    """Check if we can add another position."""
    return len(current_positions) < max_positions
```

#### Sector Concentration Limits

```python
def check_sector_limit(portfolio, new_ticker, sector, max_sector_weight=0.25):
    """Check sector concentration limits."""
    
    # Calculate current sector weight
    sector_value = sum(pos.value for pos in portfolio if pos.sector == sector)
    total_value = sum(pos.value for pos in portfolio)
    
    if total_value > 0:
        current_sector_weight = sector_value / total_value
        return current_sector_weight < max_sector_weight
    
    return True  # No positions yet
```

### Risk Budgeting

#### Portfolio Risk Calculation

$$Portfolio Risk = \sum_{i=1}^{n} Position Risk_i$$

Where each position risk is:
$$Position Risk_i = Shares_i \times Stop Distance_i$$

#### Example Portfolio Risk Analysis

**Portfolio Composition:**
- Position 1: 100 shares AAPL @ $150, SL = $3.00 → Risk = $300
- Position 2: 50 shares MSFT @ $300, SL = $6.00 → Risk = $300
- Position 3: 200 shares TSLA @ $200, SL = $4.00 → Risk = $800

**Total Portfolio:**
- Total Risk = $300 + $300 + $800 = $1,400
- Portfolio Equity = $100,000
- Portfolio Risk % = $1,400 ÷ $100,000 = 1.4%

**Risk Budget Check:**
- Maximum Portfolio Risk = 20% of equity = $20,000
- Current Portfolio Risk = $1,400
- Available Risk Budget = $20,000 - $1,400 = $18,600 ✓

## Trailing Stop Management

### Trailing Stop Logic

Trailing stops are updated based on Average True Range (ATR) to adapt to market volatility:

```python
def update_trailing_stop(position, current_price, atr, trail_multiplier=1.5):
    """
    Update trailing stop based on ATR.
    
    Args:
        position: Current position object
        current_price: Current market price
        atr: Average True Range value
        trail_multiplier: ATR multiplier for stop distance
    """
    
    if position.side == 'long':
        # Calculate new trailing stop
        trail_stop = current_price - (trail_multiplier * atr)
        
        # Only move stop up (for long positions)
        position.sl = max(position.sl, trail_stop)
        
        # Update highest close
        position.highest_close = max(position.highest_close, current_price)
    
    return position
```

### Trailing Stop Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| ATR Period | 14 | ATR calculation period |
| Trail Multiplier | 1.5 | ATR multiplier for stop distance |
| Minimum Trail | 1% | Minimum trailing distance |
| Maximum Trail | 5% | Maximum trailing distance |

### Trailing Stop Examples

#### Example 1: Normal Trailing

**Initial Position:**
- Entry: $100.00
- Initial Stop: $98.00 (2% stop loss)
- ATR: $2.00

**Price Movement:**
- Day 1: Price = $102.00, ATR = $2.00
  - New Trail Stop = $102.00 - (1.5 × $2.00) = $99.00
  - Updated Stop = max($98.00, $99.00) = $99.00

- Day 2: Price = $105.00, ATR = $2.50
  - New Trail Stop = $105.00 - (1.5 × $2.50) = $101.25
  - Updated Stop = max($99.00, $101.25) = $101.25

#### Example 2: High Volatility

**Position:**
- Entry: $100.00
- Current Price: $110.00
- ATR: $5.00 (high volatility)

**Trailing Stop Calculation:**
- Trail Stop = $110.00 - (1.5 × $5.00) = $102.50
- **Capped at 5%** = $110.00 × 0.95 = $104.50
- Final Stop = min($102.50, $104.50) = $102.50

## Risk Caps and Limits

### Individual Position Caps

#### Maximum Position Size

```python
def apply_position_caps(shares, price, equity, max_position_pct=0.10):
    """Apply position size caps."""
    
    # Cap 1: Maximum shares per position
    shares = min(shares, MAX_SHARES_PER_POSITION)
    
    # Cap 2: Maximum position value as % of equity
    max_position_value = equity * max_position_pct
    max_shares_by_value = int(max_position_value / price)
    
    shares = min(shares, max_shares_by_value)
    
    return shares
```

#### Position Size Caps

| Cap Type | Limit | Description |
|----------|-------|-------------|
| Maximum Shares | 100 | Hard limit on shares per position |
| Maximum Position % | 10% | Maximum position value as % of equity |
| Maximum Risk % | 2% | Maximum risk per trade as % of equity |

### Portfolio-Level Caps

#### Sector Concentration Limits

```python
def enforce_sector_caps(portfolio, new_position, max_sector_weight=0.25):
    """Enforce sector concentration limits."""
    
    # Calculate current sector allocation
    sector = new_position.sector
    sector_value = sum(pos.value for pos in portfolio if pos.sector == sector)
    total_value = sum(pos.value for pos in portfolio) + new_position.value
    
    # Check sector limit
    if sector_value / total_value > max_sector_weight:
        # Reduce position size to meet sector limit
        max_sector_value = total_value * max_sector_weight
        max_new_position_value = max_sector_value - sector_value
        
        if max_new_position_value > 0:
            new_position.shares = int(max_new_position_value / new_position.price)
        else:
            new_position.shares = 0  # Cannot add more to this sector
    
    return new_position
```

#### Portfolio Risk Limits

| Limit Type | Value | Description |
|------------|-------|-------------|
| Maximum Portfolio Risk | 20% | Total portfolio risk as % of equity |
| Maximum Positions | 10 | Maximum concurrent positions |
| Maximum Sector Weight | 25% | Maximum allocation to any single sector |

## Exit Rules and Constraints

### Stop Loss Rules

#### Initial Stop Loss

```python
def set_initial_stop_loss(entry_price, side, stop_loss_pct=0.02):
    """Set initial stop loss level."""
    
    if side == 'long':
        stop_loss = entry_price * (1 - stop_loss_pct)
    else:  # short
        stop_loss = entry_price * (1 + stop_loss_pct)
    
    return stop_loss
```

#### Stop Loss Types

| Stop Type | Distance | Usage |
|-----------|----------|-------|
| Fixed Stop | 2% | Initial stop loss |
| ATR Stop | 1.5× ATR | Volatility-adjusted stop |
| Trailing Stop | Dynamic | Profit-protecting stop |

### Take Profit Rules

#### Take Profit Calculation

```python
def set_take_profit(entry_price, side, take_profit_pct=0.02):
    """Set take profit level."""
    
    if side == 'long':
        take_profit = entry_price * (1 + take_profit_pct)
    else:  # short
        take_profit = entry_price * (1 - take_profit_pct)
    
    return take_profit
```

### Exit Signal Integration

#### Technical Exit Signals

```python
def check_exit_signals(position, market_data):
    """Check for exit signals."""
    
    exit_reasons = []
    
    # Stop loss hit
    if position.side == 'long' and market_data.low <= position.sl:
        exit_reasons.append("STOP_LOSS")
    
    # Take profit hit
    if position.side == 'long' and market_data.high >= position.tp:
        exit_reasons.append("TAKE_PROFIT")
    
    # Technical exit signals
    if market_data.rsi > 70:
        exit_reasons.append("RSI_OVERBOUGHT")
    
    if market_data.price < market_data.sma50 * 0.98:
        exit_reasons.append("BELOW_SMA50")
    
    return exit_reasons
```

## Risk Monitoring and Alerts

### Real-Time Risk Monitoring

#### Portfolio Risk Dashboard

```python
def calculate_portfolio_metrics(portfolio):
    """Calculate real-time portfolio risk metrics."""
    
    metrics = {
        'total_equity': 0,
        'total_risk': 0,
        'position_count': len(portfolio),
        'sector_allocation': {},
        'risk_by_position': []
    }
    
    for position in portfolio:
        # Position metrics
        position_value = position.shares * position.current_price
        position_risk = position.shares * (position.entry_price - position.sl)
        
        metrics['total_equity'] += position_value
        metrics['total_risk'] += position_risk
        
        # Sector allocation
        sector = position.sector
        metrics['sector_allocation'][sector] = \
            metrics['sector_allocation'].get(sector, 0) + position_value
        
        # Risk by position
        metrics['risk_by_position'].append({
            'ticker': position.ticker,
            'risk_amount': position_risk,
            'risk_percent': position_risk / metrics['total_equity']
        })
    
    # Calculate percentages
    if metrics['total_equity'] > 0:
        metrics['portfolio_risk_percent'] = metrics['total_risk'] / metrics['total_equity']
        
        for sector in metrics['sector_allocation']:
            metrics['sector_allocation'][sector] /= metrics['total_equity']
    
    return metrics
```

### Risk Alerts

#### Alert Thresholds

| Alert Type | Threshold | Action |
|------------|-----------|---------|
| Position Risk | > 3% of equity | Warning |
| Portfolio Risk | > 15% of equity | Warning |
| Portfolio Risk | > 20% of equity | Block new positions |
| Sector Concentration | > 20% | Warning |
| Sector Concentration | > 25% | Block sector additions |
| Maximum Positions | >= 10 | Block new positions |

#### Alert Implementation

```python
def check_risk_alerts(portfolio, new_position=None):
    """Check for risk limit violations."""
    
    alerts = []
    metrics = calculate_portfolio_metrics(portfolio)
    
    # Portfolio risk alerts
    if metrics['portfolio_risk_percent'] > 0.20:
        alerts.append({
            'type': 'CRITICAL',
            'message': f"Portfolio risk exceeds 20%: {metrics['portfolio_risk_percent']:.1%}",
            'action': 'BLOCK_NEW_POSITIONS'
        })
    elif metrics['portfolio_risk_percent'] > 0.15:
        alerts.append({
            'type': 'WARNING',
            'message': f"Portfolio risk high: {metrics['portfolio_risk_percent']:.1%}",
            'action': 'MONITOR'
        })
    
    # Position count alerts
    if metrics['position_count'] >= 10:
        alerts.append({
            'type': 'WARNING',
            'message': f"Maximum positions reached: {metrics['position_count']}",
            'action': 'BLOCK_NEW_POSITIONS'
        })
    
    # Sector concentration alerts
    for sector, allocation in metrics['sector_allocation'].items():
        if allocation > 0.25:
            alerts.append({
                'type': 'CRITICAL',
                'message': f"Sector {sector} exceeds 25%: {allocation:.1%}",
                'action': 'BLOCK_SECTOR_ADDITIONS'
            })
        elif allocation > 0.20:
            alerts.append({
                'type': 'WARNING',
                'message': f"Sector {sector} concentration high: {allocation:.1%}",
                'action': 'MONITOR'
            })
    
    return alerts
```

## Risk Management Examples

### Example 1: New Position Addition

**Scenario:**
- Current Portfolio: 8 positions, $95,000 equity
- New Signal: BUY AAPL @ $150, 2% stop loss
- AAPL Sector: Technology (currently 20% of portfolio)

**Risk Calculation:**
1. Position Size = $95,000 × 0.02 ÷ $3.00 = 633 shares
2. Position Value = 633 × $150 = $94,950
3. Position Risk = 633 × $3.00 = $1,899

**Risk Checks:**
- ✅ Position count: 8 < 10 (max)
- ✅ Portfolio risk: Current 12% + 2% = 14% < 20%
- ✅ Sector concentration: 20% + 100% = 120% > 25% ❌

**Result:** Position size reduced to meet sector limit

### Example 2: Trailing Stop Update

**Position:**
- Entry: $100.00
- Current Price: $108.00
- ATR: $2.50
- Current Stop: $101.00

**Trailing Stop Update:**
1. New Trail Stop = $108.00 - (1.5 × $2.50) = $104.25
2. Updated Stop = max($101.00, $104.25) = $104.25
3. Risk Reduction = $104.25 - $101.00 = $3.25 per share

**Risk Impact:**
- Original Risk: $101.00 - $100.00 = $1.00 per share
- New Risk: $104.25 - $100.00 = $4.25 per share
- **Note:** Risk increased due to profit protection

### Example 3: Portfolio Rebalancing

**Current Portfolio:**
- Technology: 30% (limit exceeded)
- Healthcare: 15%
- Finance: 10%
- Cash: 45%

**Actions:**
1. **Block** new Technology positions
2. **Allow** Healthcare and Finance additions
3. **Monitor** for rebalancing opportunities

This comprehensive risk management framework ensures capital preservation while allowing for controlled growth through systematic position sizing and portfolio constraints.
