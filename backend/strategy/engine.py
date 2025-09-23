# engine.py - backtest() + real-time entry/exit planning (plan_exits, dynamic_size)
# TODO: Implement backtesting engine and real-time planning
from dataclasses import dataclass

@dataclass
class Position:
    ticker: str
    entry_px: float
    shares: int
    tp: float
    sl: float
    trail: bool
    highest_close: float

def plan_exits(entry_px: float, atr_val: float, side: str = 'long') -> Tuple[float,float]:
    if side == 'long':
        tp = entry_px + TP_MULT * atr_val
        sl = entry_px - SL_MULT * atr_val
    elif side == 'short':
        tp = entry_px - TP_MULT * atr_val
        sl = entry_px + SL_MULT * atr_val
    else:
        raise ValueError("side must be 'long' or 'short'")
    return tp, sl

def dynamic_size(equity: float, price: float, atr_val: float) -> int:
    # Risk-based sizing: cap loss at RISK_PER_TRADE_BPS of equity at initial SL distance
    risk_cap = equity * (RISK_PER_TRADE_BPS / 10000.0)
    stop_dist = SL_MULT * atr_val
    if stop_dist <= 0 or price <= 0:
        return 0
    shares = int(math.floor(risk_cap / (stop_dist * price)))
    return max(shares, 0)

def backtest(data: Dict[str, pd.DataFrame], use_meta: bool = USE_META, model=None, thr: Optional[float] = None):
    # Build a common date index
    all_dates = sorted(set().union(*[df.index for df in data.values()]))
    if None in all_dates :
        print("NA detected")
    equity_curve = []
    equity = INIT_EQUITY
    cash = INIT_EQUITY
    positions: Dict[str, Position] = {}
    trades = []

    def price_now(t: str, date, field='close') -> float:
        df = data[t]
        if date in df.index:
            return float(df.loc[date, field])
        prev = df[df.index <= date]
        if prev.empty:
            return np.nan
        return float(prev.iloc[-1][field])

    for dt in all_dates:
        # Trailing updates before exits
        for t, pos in list(positions.items()):
            c = price_now(t, dt, 'close')
            if math.isnan(c):
                continue
            pos.highest_close = max(pos.highest_close, c)
            if TRAIL_ON and pos.trail:
                atr_val = price_now(t, dt, 'atr')
                if not math.isnan(atr_val):
                    if pos.shares > 0:
                        trail_sl = pos.highest_close - SL_MULT * atr_val
                        pos.sl = max(pos.sl, trail_sl)
                    elif pos.shares < 0:
                        trail_sl = pos.highest_close + SL_MULT * atr_val  # for shorts we would track lowest_close in a fuller impl
                        pos.sl = min(pos.sl, trail_sl)

        # Exits (stop priority, then TP). Evaluate with the day range.
        for t, pos in list(positions.items()):
            low = price_now(t, dt, 'low')
            high = price_now(t, dt, 'high')
            close_px = price_now(t, dt, 'close')
            if math.isnan(low) or math.isnan(high) or math.isnan(close_px):
                continue
            exit_reason = None
            exit_px = None
            if pos.shares > 0:  # long
                if low <= pos.sl:  # stop hits first
                    exit_px = pos.sl * (1 - SLIPPAGE_BPS/10000.0)
                    exit_reason = 'SL'
                elif high >= pos.tp:
                    exit_px = pos.tp * (1 - SLIPPAGE_BPS/10000.0)
                    exit_reason = 'TP'
            elif pos.shares < 0:  # short
                if high >= pos.sl:
                    exit_px = pos.sl * (1 + SLIPPAGE_BPS/10000.0)
                    exit_reason = 'SL'
                elif low <= pos.tp:
                    exit_px = pos.tp * (1 + SLIPPAGE_BPS/10000.0)
                    exit_reason = 'TP'

            if exit_px is not None:
                if pos.shares > 0:
                    proceeds = pos.shares * exit_px
                    cost = proceeds * (SLIPPAGE_BPS/10000.0) + FEES_PER_TRADE
                    pnl = proceeds - (pos.shares * pos.entry_px) - cost
                else:
                    # covering short: you sold at entry, buy back at exit
                    proceeds = pos.shares * pos.entry_px  # negative
                    cost = abs(pos.shares) * exit_px * (SLIPPAGE_BPS/10000.0) + FEES_PER_TRADE
                    pnl = (pos.entry_px - exit_px) * abs(pos.shares) - cost
                cash += (pos.shares * exit_px) - cost
                trades.append({"date": dt, "ticker": t, "side": "long" if pos.shares>0 else "short",
                               "entry": pos.entry_px, "exit": exit_px, "shares": pos.shares, "pnl": pnl,
                               "reason": exit_reason})
                del positions[t]

        # Entries (after exits), only if positions below cap
        if len(positions) < MAX_POSITIONS:
            for t, df in data.items():
                if t in positions:
                    continue
                if dt not in df.index:
                    continue
                row = df.loc[dt]
                long_mr  = bool(row.get('long_mr', False))
                long_mom = bool(row.get('long_mom', False))
                short_mr  = bool(row.get('short_mr', False))
                short_mom = bool(row.get('short_mom', False))

                # Choose which side triggers
                side = None
                if long_mom or long_mr:
                    side = 'long'
                elif ALLOW_SHORTS and (short_mom or short_mr):
                    side = 'short'
                if side is None:
                    continue

                # Optional meta-gate
                accept = True
                if use_meta and model is not None and thr is not None:
                    which = 1.0 if long_mom else (2.0 if long_mr else (3.0 if short_mom else (4.0 if short_mr else 0.0)))
                    feats = [
                        row['ret1'], row['rsi'],
                        (row['close']-row['bb_low'])/row['close'],
                        (row['bb_up']-row['close'])/row['close'],
                        int(row['close']>row['sma50']),
                        int(row['close']>row['sma200']),
                        (row['bb_up']-row['bb_low'])/max(row['bb_mid'],1e-9),
                        row['atr']/row['close'],
                        which
                    ]
                    p = float(model.predict_proba(np.array(feats, dtype=np.float32).reshape(1,-1))[:,1])
                    accept = p >= thr
                if not accept:
                    continue

                atr_val = row['atr']
                trig_px = row['close']  # trigger at close
                shares = dynamic_size(equity, trig_px, atr_val)
                if shares <= 0:
                    continue
                if side == 'short':
                    shares = -shares

                tp, sl = plan_exits(trig_px, atr_val, side=side)
                # Pay entry costs
                entry_cost = abs(shares) * trig_px * (SLIPPAGE_BPS/10000.0) + FEES_PER_TRADE
                cash -= shares * trig_px  # buy long (reduce cash) or short (increase cash); we subtract to reflect position cashflow, then adjust costs
                cash -= entry_cost
                positions[t] = Position(ticker=t, entry_px=trig_px, shares=shares, tp=tp, sl=sl, trail=TRAIL_ON, highest_close=trig_px)
                trades.append({"date": dt, "ticker": t, "side": side, "entry": trig_px, "exit": np.nan, "shares": shares, "pnl": 0.0, "reason": "ENTER"})

        # Mark-to-market
        m2m = 0.0
        for t, pos in positions.items():
            px = price_now(t, dt, 'close')
            if not math.isnan(px):
                m2m += pos.shares * px
        equity = cash + m2m
        equity_curve.append({"date": dt, "equity": equity, "cash": cash, "positions": len(positions)})

    curve = pd.DataFrame(equity_curve).set_index('date')
    tr = pd.DataFrame(trades)
    return curve, tr
