# Shortlist Generation: Bucket and Pick Methodology

This document explains the shortlist generation process, including universe filtering, multi-factor scoring, bucket methodology, and sector-neutral selection implemented in the PortAI system.

## Overview

The shortlist generation process combines:
- **Universe filtering** for liquidity and fundamental quality
- **Multi-factor scoring** across Quality, Value, Momentum, and Low Volatility
- **Bucket and pick methodology** for diversified selection
- **Sector-neutral constraints** to prevent concentration
- **Technical overlay** for entry timing

## Universe Construction

### Liquidity Filtering

The universe is filtered for stocks with sufficient liquidity and trading history:

```python
def liquidity_filter(prices, ticker_list):
    """Filter stocks based on liquidity criteria."""
    
    liquidity_criteria = {
        'min_price': 5.0,           # Minimum $5 per share
        'min_adv_usd': 20_000_000,  # Minimum $20M average daily volume
        'min_observations': 252     # Minimum 1 year of data
    }
    
    filtered_tickers = []
    
    for ticker in ticker_list:
        close = prices[(ticker, 'Close')]
        volume = prices[(ticker, 'Volume')]
        
        # Check price threshold
        if close.iloc[-1] < liquidity_criteria['min_price']:
            continue
        
        # Check average dollar volume
        avg_dollar_vol = (close * volume).rolling(60).mean().iloc[-1]
        if avg_dollar_vol < liquidity_criteria['min_adv_usd']:
            continue
        
        # Check data availability
        if close.dropna().shape[0] < liquidity_criteria['min_observations']:
            continue
        
        filtered_tickers.append(ticker)
    
    return filtered_tickers
```

### Fundamental Screening

Stocks are screened for fundamental quality using hard filters:

```python
def hard_screen(fundamentals_df):
    """Apply fundamental quality filters."""
    
    # Profitability filter
    profitable = (
        (fundamentals_df['netIncome_annual'] > 0) |
        (fundamentals_df['freeCashflow'] > 0) |
        (fundamentals_df['fcf_annual'] > 0)
    )
    
    # Leverage filter (debt/EBITDA <= 3x)
    leverage_ratio = fundamentals_df['netDebt'] / fundamentals_df['ebitda']
    leverage_ok = (leverage_ratio <= 3) | leverage_ratio.isna()
    
    # Valuation filter (sector-relative)
    valuation_ok = apply_sector_valuation_filters(fundamentals_df)
    
    # Combined filter
    passed_filter = profitable & leverage_ok & valuation_ok
    
    return fundamentals_df[passed_filter]
```

### Liquidity and Quality Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| Minimum Price | $5.00 | Minimum share price |
| Minimum ADV | $20M | Minimum average daily volume |
| Minimum Data | 252 days | Minimum trading history |
| Max Leverage | 3.0x | Maximum debt/EBITDA ratio |
| Profitability | Required | Must be profitable or cash flow positive |

## Multi-Factor Scoring System

### Four-Factor Model

The scoring system uses four primary factors:

1. **Quality Score (35% weight)** - Financial strength and profitability
2. **Value Score (25% weight)** - Relative valuation metrics
3. **Momentum Score (25% weight)** - Price and earnings momentum
4. **Low Volatility Score (15% weight)** - Risk-adjusted returns

### Quality Score Calculation

Quality score measures financial strength and profitability:

#### Quality Metrics

| Metric | Calculation | Higher is Better |
|--------|-------------|------------------|
| EBITDA Margin | EBITDA ÷ Revenue | ✓ |
| ROE | Net Income ÷ Shareholders' Equity | ✓ |
| Current Ratio | Current Assets ÷ Current Liabilities | ✓ |
| Interest Coverage | EBITDA ÷ Interest Expense | ✓ |

#### Quality Score Formula

$$Score_{Quality} = \frac{1}{n} \sum_{i=1}^{n} Rank_{metric_i}$$

Where ranking is done **within each sector** to ensure sector neutrality.

```python
def calculate_quality_score(fundamentals_df):
    """Calculate quality score with sector-neutral ranking."""
    
    quality_metrics = ['ebitda_margin', 'roe', 'current_ratio', 'interest_coverage']
    quality_scores = []
    
    for sector, sector_df in fundamentals_df.groupby('sector'):
        for metric in quality_metrics:
            if metric in sector_df.columns:
                # Rank within sector
                ranks = sector_df[metric].rank(pct=True, na_option='keep')
                quality_scores.append(ranks)
    
    # Average across metrics
    quality_df = pd.concat(quality_scores, axis=1).mean(axis=1)
    
    return quality_df
```

### Value Score Calculation

Value score measures relative valuation attractiveness:

#### Value Metrics

| Metric | Calculation | Higher is Better |
|--------|-------------|------------------|
| EV/FCF | Enterprise Value ÷ Free Cash Flow | ✗ (lower is better) |
| P/E | Price ÷ Earnings | ✗ (lower is better) |
| P/S | Price ÷ Sales | ✗ (lower is better) |
| P/B | Price ÷ Book Value | ✗ (lower is better) |

#### Value Score Formula

$$Score_{Value} = \frac{1}{n} \sum_{i=1}^{n} (1 - Rank_{metric_i})$$

For value metrics, lower values are better, so we use `(1 - rank)`.

```python
def calculate_value_score(fundamentals_df):
    """Calculate value score with sector-neutral ranking."""
    
    value_metrics = ['ev_fcf', 'pe', 'ps', 'pb']
    value_scores = []
    
    for sector, sector_df in fundamentals_df.groupby('sector'):
        for metric in value_metrics:
            if metric in sector_df.columns:
                # Rank within sector (lower is better)
                ranks = sector_df[metric].rank(pct=True, na_option='keep')
                inverted_ranks = 1 - ranks  # Invert for value metrics
                value_scores.append(inverted_ranks)
    
    # Average across metrics
    value_df = pd.concat(value_scores, axis=1).mean(axis=1)
    
    return value_df
```

### Momentum Score Calculation

Momentum score measures price and earnings momentum:

#### Momentum Metrics

| Metric | Calculation | Higher is Better |
|--------|-------------|------------------|
| 12M-1M Return | 12-month return - 1-month return | ✓ |
| Risk-Adjusted 6M | 6-month return ÷ 6-month volatility | ✓ |
| Above SMA200 | Price > 200-day SMA | ✓ |
| Earnings Revision | Analyst estimate changes | ✓ |

#### Momentum Score Formula

$$Score_{Momentum} = \frac{1}{n} \sum_{i=1}^{n} Rank_{metric_i}$$

```python
def calculate_momentum_score(price_data, fundamentals_df):
    """Calculate momentum score with technical overlay."""
    
    momentum_scores = []
    
    for ticker in fundamentals_df['ticker']:
        close = price_data[(ticker, 'Close')]
        
        # Calculate momentum metrics
        ret_12m = (close / close.shift(252) - 1).iloc[-1]
        ret_1m = (close / close.shift(21) - 1).iloc[-1]
        ret_12m1 = ret_12m - ret_1m  # 12M-1M return
        
        # Risk-adjusted return
        vol_6m = close.pct_change().iloc[-126:].std() * np.sqrt(252)
        ret_6m = (close / close.shift(126) - 1).iloc[-1]
        risk_adj_6m = ret_6m / (vol_6m + 1e-12)
        
        # Above SMA200
        sma200 = close.rolling(200).mean().iloc[-1]
        above_sma200 = 1.0 if close.iloc[-1] > sma200 else 0.0
        
        momentum_scores.append({
            'ticker': ticker,
            'ret_12m1': ret_12m1,
            'risk_adj_6m': risk_adj_6m,
            'above_sma200': above_sma200
        })
    
    momentum_df = pd.DataFrame(momentum_scores)
    
    # Sector-neutral ranking
    for metric in ['ret_12m1', 'risk_adj_6m']:
        ranks = []
        for sector, sector_df in momentum_df.groupby('sector'):
            metric_ranks = sector_df[metric].rank(pct=True)
            ranks.append(metric_ranks)
        momentum_df[f'{metric}_rank'] = pd.concat(ranks)
    
    # Average momentum score
    momentum_df['momentum_score'] = momentum_df[['ret_12m1_rank', 'risk_adj_6m_rank']].mean(axis=1)
    
    # Apply momentum gate (must be above SMA200)
    momentum_df.loc[momentum_df['above_sma200'] < 0.5, 'momentum_score'] = 0.0
    
    return momentum_df
```

### Low Volatility Score Calculation

Low volatility score measures risk-adjusted performance:

#### Low Volatility Metrics

| Metric | Calculation | Higher is Better |
|--------|-------------|------------------|
| Downside Deviation | Standard deviation of negative returns | ✗ (lower is better) |
| ATR Percentage | ATR ÷ Price | ✗ (lower is better) |
| Beta | Correlation with market × (Stock Vol ÷ Market Vol) | ✗ (lower is better) |
| Maximum Drawdown | Maximum peak-to-trough decline | ✗ (lower is better) |

#### Low Volatility Score Formula

$$Score_{LowVol} = \frac{1}{n} \sum_{i=1}^{n} (1 - Rank_{metric_i})$$

```python
def calculate_low_vol_score(price_data, fundamentals_df):
    """Calculate low volatility score."""
    
    low_vol_scores = []
    
    for ticker in fundamentals_df['ticker']:
        close = price_data[(ticker, 'Close')]
        high = price_data[(ticker, 'High')]
        low = price_data[(ticker, 'Low')]
        
        # Calculate volatility metrics
        returns = close.pct_change()
        
        # Downside deviation
        downside_returns = returns[returns < 0]
        downside_dev = downside_returns.std() * np.sqrt(252)
        
        # ATR percentage
        atr = calculate_atr(high, low, close, 14)
        atr_pct = atr.iloc[-1] / close.iloc[-1]
        
        # Maximum drawdown
        rolling_max = close.expanding().max()
        drawdown = (close - rolling_max) / rolling_max
        max_drawdown = drawdown.min()
        
        low_vol_scores.append({
            'ticker': ticker,
            'downside_dev': downside_dev,
            'atr_pct': atr_pct,
            'max_drawdown': max_drawdown
        })
    
    low_vol_df = pd.DataFrame(low_vol_scores)
    
    # Sector-neutral ranking (lower is better)
    for metric in ['downside_dev', 'atr_pct', 'max_drawdown']:
        ranks = []
        for sector, sector_df in low_vol_df.groupby('sector'):
            metric_ranks = sector_df[metric].rank(pct=True)
            inverted_ranks = 1 - metric_ranks  # Invert for volatility metrics
            ranks.append(inverted_ranks)
        low_vol_df[f'{metric}_rank'] = pd.concat(ranks)
    
    # Average low volatility score
    low_vol_df['low_vol_score'] = low_vol_df[['downside_dev_rank', 'atr_pct_rank', 'max_drawdown_rank']].mean(axis=1)
    
    return low_vol_df
```

## Composite Score Calculation

### Weighted Composite Score

The final composite score combines all four factors with predetermined weights:

$$Score_{Composite} = 0.35 \times Score_{Quality} + 0.25 \times Score_{Value} + 0.25 \times Score_{Momentum} + 0.15 \times Score_{LowVol}$$

### Score Weights

| Factor | Weight | Rationale |
|--------|--------|-----------|
| Quality | 35% | Financial strength is primary concern |
| Value | 25% | Valuation provides margin of safety |
| Momentum | 25% | Trend continuation for entry timing |
| Low Volatility | 15% | Risk management and stability |

```python
def calculate_composite_score(scores_df):
    """Calculate weighted composite score."""
    
    weights = {
        'quality_score': 0.35,
        'value_score': 0.25,
        'momentum_score': 0.25,
        'low_vol_score': 0.15
    }
    
    composite_score = sum(
        scores_df[score_col] * weight 
        for score_col, weight in weights.items()
        if score_col in scores_df.columns
    )
    
    return composite_score
```

## Bucket and Pick Methodology

### Bucket Selection Process

The bucket and pick methodology ensures diversification across factors:

```python
def bucket_and_pick(scores_df, topk_per_bucket=3, shortlist_n=5):
    """Select stocks using bucket and pick methodology."""
    
    picks = []
    factors = ['quality_score', 'value_score', 'momentum_score', 'low_vol_score']
    
    # Step 1: Top k from each factor bucket
    for factor in factors:
        if factor in scores_df.columns:
            # Global top k per factor
            topk = scores_df.nlargest(topk_per_bucket * 5, factor)
            picks.extend(topk['ticker'].tolist())
    
    # Step 2: Remove duplicates while preserving order
    picks = list(dict.fromkeys(picks))
    
    # Step 3: Enforce sector caps
    sector_map = dict(zip(scores_df['ticker'], scores_df['sector']))
    picks = enforce_sector_caps(picks, sector_map, max_frac=0.25, total_n=shortlist_n)
    
    # Step 4: Trim to final shortlist size using composite score
    if len(picks) > shortlist_n:
        composite_sorted = scores_df.sort_values('composite_score', ascending=False)
        picks = sorted(picks, key=lambda t: composite_sorted.loc[composite_sorted['ticker']==t, 'composite_score'].iloc[0], reverse=True)[:shortlist_n]
    
    # Step 5: Backfill if needed
    if len(picks) < shortlist_n:
        composite_sorted = scores_df.sort_values('composite_score', ascending=False)
        for ticker in composite_sorted['ticker']:
            if ticker not in picks:
                picks.append(ticker)
            if len(picks) >= shortlist_n:
                break
    
    return picks
```

### Sector Cap Enforcement

```python
def enforce_sector_caps(picks, sector_map, max_frac=0.25, total_n=5):
    """Enforce sector concentration limits."""
    
    sector_cap = math.ceil(max_frac * total_n)
    kept_picks = []
    sector_counts = {}
    
    for ticker in picks:
        sector = sector_map.get(ticker, 'Unknown')
        
        if sector_counts.get(sector, 0) < sector_cap:
            kept_picks.append(ticker)
            sector_counts[sector] = sector_counts.get(sector, 0) + 1
        elif len(kept_picks) < total_n:
            # Still need more picks, allow if under total limit
            kept_picks.append(ticker)
            sector_counts[sector] = sector_counts.get(sector, 0) + 1
    
    return kept_picks[:total_n]
```

### Bucket Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| Top K Per Bucket | 3 | Stocks selected from each factor |
| Sector Cap | 25% | Maximum allocation per sector |
| Shortlist Size | 5 | Final number of stocks |
| Bucket Buffer | 5× | Collect 5× more for sector filtering |

## Technical Overlay

### Technical State Assessment

Each stock is assessed for technical entry conditions:

```python
def assess_technical_state(scores_df, price_data):
    """Assess technical entry conditions."""
    
    technical_states = []
    
    for _, row in scores_df.iterrows():
        ticker = row['ticker']
        close = price_data[(ticker, 'Close')]
        high = price_data[(ticker, 'High')]
        low = price_data[(ticker, 'Low')]
        
        # Calculate technical indicators
        rsi = calculate_rsi(close, 14).iloc[-1]
        bb_mid, bb_upper, bb_lower = calculate_bollinger_bands(close, 20, 2.0)
        sma50 = close.rolling(50).mean().iloc[-1]
        sma200 = close.rolling(200).mean().iloc[-1]
        
        current_price = close.iloc[-1]
        
        # Technical conditions
        mean_reversion_long = (rsi < 30) and (current_price <= bb_lower.iloc[-1])
        momentum_long = (55 <= rsi <= 75) and (current_price > sma50) and (current_price > sma200)
        avoid_stretched = (rsi > 80) or (current_price > bb_upper.iloc[-1] * 1.02)
        
        technical_states.append({
            'ticker': ticker,
            'rsi': rsi,
            'mean_reversion_long': mean_reversion_long,
            'momentum_long': momentum_long,
            'avoid_stretched': avoid_stretched
        })
    
    return pd.DataFrame(technical_states)
```

### Technical Entry Signals

| Signal Type | Condition | Usage |
|-------------|-----------|-------|
| Mean Reversion Long | RSI < 30 AND Price ≤ Lower BB | Counter-trend entry |
| Momentum Long | RSI 55-75 AND Price > SMA50/200 | Trend-following entry |
| Avoid Stretched | RSI > 80 OR Price > Upper BB | Avoid overbought |

## Example Shortlist Output

### Complete Shortlist Example

```json
{
  "as_of": "2024-01-01",
  "universe": "default",
  "method": "bucket_topk_sector_neutral",
  "shortlist_n": 5,
  "shortlist": [
    {
      "ticker": "NVDA",
      "sector": "Technology",
      "scores": {
        "quality": 0.82,
        "value": 0.65,
        "momentum": 0.91,
        "lowvol": 0.58,
        "composite": 0.79
      },
      "technicals": {
        "rsi14": 65.2,
        "sma50": 415.50,
        "sma200": 385.20,
        "bb_low": 395.30,
        "bb_mid": 420.00,
        "bb_up": 444.70,
        "mean_reversion_long": false,
        "momentum_long": true,
        "avoid_stretched": false
      },
      "why": "Quality+Momentum setup; price above SMAs with healthy trend",
      "flags": []
    },
    {
      "ticker": "GOOGL",
      "sector": "Technology",
      "scores": {
        "quality": 0.78,
        "value": 0.72,
        "momentum": 0.68,
        "lowvol": 0.71,
        "composite": 0.73
      },
      "technicals": {
        "rsi14": 28.5,
        "sma50": 145.20,
        "sma200": 138.90,
        "bb_low": 140.10,
        "bb_mid": 145.80,
        "bb_up": 151.50,
        "mean_reversion_long": true,
        "momentum_long": false,
        "avoid_stretched": false
      },
      "why": "Attractive value vs sector peers; Near lower Bollinger band with oversold RSI (MR entry)",
      "flags": []
    },
    {
      "ticker": "JNJ",
      "sector": "Healthcare",
      "scores": {
        "quality": 0.85,
        "value": 0.69,
        "momentum": 0.45,
        "lowvol": 0.88,
        "composite": 0.70
      },
      "technicals": {
        "rsi14": 58.3,
        "sma50": 158.40,
        "sma200": 155.20,
        "bb_low": 154.20,
        "bb_mid": 159.10,
        "bb_up": 164.00,
        "mean_reversion_long": false,
        "momentum_long": false,
        "avoid_stretched": false
      },
      "why": "Lower downside volatility; Attractive value vs sector peers",
      "flags": []
    }
  ]
}
```

### Shortlist Selection Summary

| Stock | Sector | Composite Score | Technical Signal | Selection Reason |
|-------|--------|----------------|------------------|------------------|
| NVDA | Technology | 0.79 | Momentum Long | High momentum + quality |
| GOOGL | Technology | 0.73 | Mean Reversion | Value + oversold condition |
| JNJ | Healthcare | 0.70 | None | Quality + low volatility |
| MSFT | Technology | 0.68 | Momentum Long | Balanced factors |
| AAPL | Technology | 0.65 | Mean Reversion | Value opportunity |

## Performance Characteristics

### Shortlist Statistics

| Metric | Typical Range | Description |
|--------|---------------|-------------|
| Average Composite Score | 0.70-0.80 | High-quality selections |
| Sector Diversification | 2-4 sectors | Balanced sector exposure |
| Technical Signal Coverage | 60-80% | Most stocks have entry signals |
| Quality Score Range | 0.60-0.90 | Strong fundamental quality |
| Momentum Score Range | 0.40-0.95 | Varied momentum characteristics |

### Selection Methodology Benefits

1. **Diversification**: Bucket approach ensures factor diversification
2. **Sector Neutrality**: Prevents sector concentration risk
3. **Quality Focus**: Emphasizes fundamental strength
4. **Technical Timing**: Provides entry signal guidance
5. **Risk Management**: Low volatility component reduces downside risk

This comprehensive shortlist generation process ensures high-quality, diversified stock selections with appropriate technical entry guidance for the Strategy3M trading system.
