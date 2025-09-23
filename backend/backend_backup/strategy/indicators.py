# indicators.py - rsi, bbands, sma, atr
# TODO: Implement technical indicators (RSI, Bollinger Bands, SMA, ATR)
import pandas as pd
import numpy as np
from typing import Tuple

def sma(s: pd.Series, win: int) -> pd.Series:
    return s.rolling(win).mean()

def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0.0)
    dn = -d.clip(upper=0.0)
    roll_up = up.rolling(window).mean()
    roll_dn = dn.rolling(window).mean()
    rs = roll_up / (roll_dn.replace(0, np.nan))
    out = 100 - (100 / (1.0 + rs))
    return out

def bbands(close: pd.Series, win: int = 20, nstd: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
    mid = close.rolling(win).mean()
    sd = close.rolling(win).std(ddof=0)
    up = mid + nstd * sd
    lo = mid - nstd * sd
    return mid, up, lo

def atr(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(window).mean()
