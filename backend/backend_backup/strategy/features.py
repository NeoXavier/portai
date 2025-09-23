# features.py - feature_row(), FEATURE list, label_at() (shared with meta)
# TODO: Implement feature engineering and labeling
FEATURES = ["ret1","rsi","dist_low","dist_up","gt50","gt200","bb_bw","atr_pct","which"]

def feature_row(df: pd.DataFrame, i: int) -> Optional[List[float]]:
    if i <= 200:
        return None
    c = df['close'].iloc[i]
    bb_up, bb_lo, bb_md = df['bb_up'].iloc[i], df['bb_low'].iloc[i], df['bb_mid'].iloc[i]
    width = (bb_up - bb_lo)
    ret_1d = df['ret1'].iloc[i]
    rsi_t  = df['rsi'].iloc[i]
    dist_low = (c - bb_lo)/c if c>0 else 0.0
    dist_up  = (bb_up - c)/c if c>0 else 0.0
    gt50  = int(c > df['sma50'].iloc[i])
    gt200 = int(c > df['sma200'].iloc[i])
    bb_bw = width / (bb_md if bb_md else np.nan)
    if np.isnan(bb_bw):
        return None
    atr_pct = df['atr'].iloc[i] / c if c>0 else 0.0
    which = 1.0 if df.get('long_mom', pd.Series(index=df.index, dtype=bool)).iloc[i] else (2.0 if df.get('long_mr', pd.Series(index=df.index, dtype=bool)).iloc[i] else 0.0)
    return [ret_1d, rsi_t, dist_low, dist_up, gt50, gt200, bb_bw, atr_pct, which]

H_LOOKAHEAD = 5

def label_at(df: pd.DataFrame, i: int, H: int = H_LOOKAHEAD, cost_bps: int = 5) -> Optional[int]:
    if i+H >= len(df):
        return None
    p0, pH = df['close'].iloc[i], df['close'].iloc[i+H]
    ret = (pH - p0)/p0
    cost = cost_bps/10000.0
    # longs expect upward returns
    if df['long_mr'].iloc[i] or df['long_mom'].iloc[i]:
        return int(ret > cost)
    # shorts (if enabled) expect downward returns
    if ALLOW_SHORTS and (df['short_mr'].iloc[i] or df['short_mom'].iloc[i]):
        return int(ret < -cost)
    return None
