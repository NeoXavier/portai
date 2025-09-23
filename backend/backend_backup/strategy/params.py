# params.py - Canonical constants (RSI_OS, MOM range, windows, etc.)
# TODO: Implement strategy parameters and constants
import pandas as pd

UNIVERSE = "default" # options: "default", "custom", "combined"

# Strategy knobs
RSI_OB = 70
RSI_OS = 30
MOM_LO = 55
MOM_HI = 75
BB_WIN = 20
BB_STD = 2.0
ATR_WIN = 14
TP_MULT = 2.0
SL_MULT = 1.5
TRAIL_ON = True

# Meta-gate
ACCEPT_PCT = 0.60   # accept trades with proba >= this validation quantile

# Optional: allow short trades (defaults False to match provided engine which is long-focused)
ALLOW_SHORTS = False

MAX_POSITIONS = 10
RISK_PER_TRADE_BPS = 100   # 1.00% of equity at initial stop

# Pyramiding controls
PYRAMID_MAX_LEGS = 2          # allow up to 2 adds after the initial BUY
PYRAMID_MIN_ADD_DELTA = 0.05  # add only if meta_proba >= (thr + 0.05)

# Pipeline Controls
TODAY = pd.Timestamp.today().normalize()
START_PRICES = TODAY - pd.DateOffset(years=3)
PRICE_BAR = '1d'

TOPK_PER_BUCKET = 3   # for bucket+pick in Step 5
SECTOR_CAP = 0.25     # 25% of list max per sector
DEFAULT_SHORTLIST_N = 5     # default shortlist size


