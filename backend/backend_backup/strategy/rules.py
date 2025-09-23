# rules.py - rule_signals() – MR/MM long rules (shorts optional flag)
# TODO: Implement trading rules and signal generation
import pandas as pd
from .params import RSI_OB, RSI_OS, MOM_LO, MOM_HI, ALLOW_SHORTS

def rule_signals(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    # Mean Reversion (long)
    out['long_mr']  = (out['rsi'] < RSI_OS) & (out['close'] <= out['bb_low'])
    # Momentum (long with trend filter)
    out['long_mom'] = out['rsi'].between(MOM_LO, MOM_HI) & (out['close'] > out['sma50']) & (out['close'] > out['sma200'])

    if ALLOW_SHORTS:
        # Symmetric short rules (optional)
        out['short_mr']  = (out['rsi'] > RSI_OB) & (out['close'] >= out['bb_up'])
        out['short_mom'] = out['rsi'].between(100-MOM_HI, 100-MOM_LO) & (out['close'] < out['sma50']) & (out['close'] < out['sma200'])
    else:
        out['short_mr'] = False
        out['short_mom'] = False
    return out
