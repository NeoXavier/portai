import warnings, math, time
from typing import Dict, List
import numpy as np
import pandas as pd
import yfinance as yf
import json
from .indicators import rsi, bbands, atr

from ..data.universe import get_universe as load_universe
from ..data.fetch import YFinanceAdapter
from .params import PRICE_BAR, START_PRICES, SECTOR_CAP, DEFAULT_SHORTLIST_N, TOPK_PER_BUCKET, TODAY


pd.set_option('display.float_format', lambda x: f"{x:,.4f}")
warnings.filterwarnings('ignore')

# ---- Helpers ----
def last_price(series):
    return float(series.dropna().iloc[-1]) if series.notna().any() else np.nan

def avg_dollar_vol(close, volume, window=60):
    dv = (close * volume).rolling(window).mean()
    return float(dv.dropna().iloc[-1]) if dv.notna().any() else np.nan

def downside_deviation(returns, rf=0.0):
    downside = np.minimum(returns - rf/252.0, 0.0)
    return np.sqrt((downside**2).mean())

def get_info_safely(ticker):
    try:
        tk = yf.Ticker(ticker)
        info = tk.info or {}
        fast = getattr(tk, 'fast_info', None)
        return tk, info, fast
    except Exception:
        return None, {}, None

def get_fundamentals_ttm(ticker):
    tk, info, fast = get_info_safely(ticker)
    if tk is None:
        return {}
    out = {
        'ticker': ticker,
        'sector': info.get('sector') or 'Unknown',
        'marketCap': info.get('marketCap') or np.nan,
        'sharesOutstanding': info.get('sharesOutstanding') or np.nan,
        'enterpriseValue': info.get('enterpriseValue') or np.nan,
        'trailingPE': info.get('trailingPE') or np.nan,
        'ebitda': info.get('ebitda') or np.nan,
        'totalCash': info.get('totalCash') or np.nan,
        'totalDebt': info.get('totalDebt') or np.nan,
        'revenueTTM': info.get('totalRevenue') or np.nan,
        'freeCashflow': info.get('freeCashflow') or np.nan,
    }
    # Try income/cashflow statements for annual proxies
    try:
        inc = tk.get_income_stmt(freq='annual')
        if inc is not None and not inc.empty and 'Net Income' in inc.index:
            out['netIncome_annual'] = float(inc.loc['Net Income'].iloc[0])
    except Exception:
        pass
    try:
        cfs = tk.get_cashflow(freq='annual')
        if cfs is not None and not cfs.empty and 'Free Cash Flow' in cfs.index:
            out['fcf_annual'] = float(cfs.loc['Free Cash Flow'].iloc[0])
    except Exception:
        pass
    total_debt = out.get('totalDebt')
    cash = out.get('totalCash')
    out['netDebt'] = (total_debt if pd.notna(total_debt) else 0) - (cash if pd.notna(cash) else 0)
    return out

def drop_top_percentile(series, p=0.98):
    if series.notna().sum()<10: return pd.Series(True, index=series.index)
    thr = series.quantile(p)
    return series <= thr

def liquidity_filter(prices, tickerList) -> pd.DataFrame:
    liquidity_rows = []
    for t in tickerList:
        if (t,'Close') not in prices.columns: continue
        close = prices[(t,'Close')]
        vol   = prices[(t,'Volume')].reindex(close.index).fillna(0)
        if close.dropna().shape[0] < 252: continue
        liquidity_rows.append({
            'ticker': t,
            'last_close': last_price(close),
            'adv60_usd': avg_dollar_vol(close, vol, window=60),
            'obs': close.dropna().shape[0]
        })
    liq_df = pd.DataFrame(liquidity_rows).dropna()
    universe_liq = liq_df[(liq_df['last_close']>=5) & (liq_df['adv60_usd']>=20_000_000) & (liq_df['obs']>=252)].copy()
    if type(universe_liq) is pd.Series:
        universe_liq = universe_liq.to_frame().T
    return universe_liq

def compute_fundamentals(df: pd.DataFrame) -> pd.DataFrame:
    fund_rows = [get_fundamentals_ttm(t) for t in df['ticker']]
    fund = pd.DataFrame(fund_rows).merge(df[['ticker','last_close']], on='ticker', how='left')
    fund['ps'] = fund['marketCap'] / fund['revenueTTM']
    fund['evs'] = fund['enterpriseValue'] / fund['revenueTTM']
    return fund

def hard_screen(df: pd.DataFrame) -> pd.DataFrame:
    profitable = (df.get('netIncome_annual', pd.Series(np.nan, index=df.index)) > 0) | \
                 (df.get('freeCashflow', pd.Series(np.nan, index=df.index)) > 0) | \
                 (df.get('fcf_annual', pd.Series(np.nan, index=df.index)) > 0)

    lev_ratio = df['netDebt'].astype(float) / df['ebitda'].astype(float).replace(0, np.nan)
    lev_ok = (lev_ratio <= 3) | lev_ratio.isna()  # don't fail if unknown

    earnings_ok = pd.Series(True, index=df.index)  # placeholder; supply EPS YoY in prod

    val_ok_list = []
    for sec, g in df.groupby('sector'):
        mask = pd.Series(True, index=g.index)
        mask &= drop_top_percentile(g['ps'])
        mask &= drop_top_percentile(g['evs'])
        val_ok_list.append(mask)
    val_ok = pd.concat(val_ok_list).reindex(df.index).fillna(True)

    hard_pass = profitable & lev_ok & earnings_ok & val_ok
    passed = df[hard_pass].copy()
    if type(passed) is pd.Series:
        passed = passed.to_frame().T
    return passed

# ---- Scoring ----
def winsorize_series(s, p=0.01):
    lo, hi = s.quantile(p), s.quantile(1-p)
    return s.clip(lower=lo, upper=hi)

def sector_neutral_rank(df, cols, higher_is_better, sector_col='sector'):
    df = df.copy()
    for col, hib in zip(cols, higher_is_better):
        zvals = []
        for sec, g in df.groupby(sector_col):
            x = g[col].astype(float)
            xw = winsorize_series(x.dropna()) if x.notna().sum()>5 else x
            z = (xw - xw.mean())/ (xw.std(ddof=0) + 1e-12)
            if not hib: z = -z
            r = z.rank(pct=True)
            zvals.append(r)
        df[f'score_{col}'] = pd.concat(zvals).reindex(df.index)
    return df

def sector_scoring(df: pd.DataFrame, prices) -> pd.DataFrame:
    # Build technical features per ticker
    px_feats = []
    for t in df['ticker']:
        try:
            close = prices[(t,'Close')].dropna()
            high  = prices[(t,'High')].reindex(close.index).fillna(method='ffill')
            low   = prices[(t,'Low')].reindex(close.index).fillna(method='ffill')

            # Momentum
            r_12m = (close / close.shift(252) - 1).iloc[-1] if close.shape[0]>252 else np.nan
            r_1m  = (close / close.shift(21) - 1).iloc[-1] if close.shape[0]>21 else np.nan
            r_12m1 = r_12m - r_1m
            ret_6m = (close / close.shift(126) - 1).iloc[-1] if close.shape[0]>126 else np.nan
            vol_6m = close.pct_change().iloc[-126:].std() * np.sqrt(252) if close.shape[0]>126 else np.nan
            ra_6m = ret_6m / (vol_6m + 1e-12)
            sma200 = close.rolling(200).mean().iloc[-1] if close.shape[0]>200 else np.nan
            gt_sma200 = float(close.iloc[-1] > (sma200 if not np.isnan(sma200) else -np.inf))
            # Low‑Vol
            dd_12m = downside_deviation(close.pct_change().iloc[-252:]) if close.shape[0]>252 else np.nan
            atr14  = atr(high, low, close, window=14).iloc[-1] if close.shape[0]>14 else np.nan
            atr_pct = atr14 / close.iloc[-1] if pd.notna(atr14) else np.nan
            # Technical overlay helpers
            rs = rsi(close, 14).iloc[-1] if close.shape[0]>14 else np.nan
            bbm, bbu, bbl = bbands(close, 20, 2.0)
            sma50 = close.rolling(50).mean().iloc[-1] if close.shape[0]>50 else np.nan

            px_feats.append({
                'ticker': t,
                'r_12m1': r_12m1,
                'ra_6m': ra_6m,
                'gt_sma200': gt_sma200,
                'dd_12m': dd_12m,
                'atr_pct': atr_pct,
                'rsi14': rs,
                'bb_mid': bbm.iloc[-1] if bbm.notna().any() else np.nan,
                'bb_up':  bbu.iloc[-1] if bbu.notna().any() else np.nan,
                'bb_low': bbl.iloc[-1] if bbl.notna().any() else np.nan,
                'sma50': sma50,
                'sma200': sma200,
                'last_price': close.iloc[-1]
            })
        except Exception as e:
            print(e)

    px = pd.DataFrame(px_feats)
    feat = df.merge(px, on='ticker', how='left')

    # Factor component proxies
    feat['ebitda_margin'] = feat['ebitda'] / feat['revenueTTM']
    feat['ev_fcf'] = feat['enterpriseValue'] / feat['freeCashflow']
    feat['pe'] = feat['trailingPE']
    for col in ['ebitda_margin','ev_fcf','pe','r_12m1','ra_6m','dd_12m','atr_pct']:
        feat[col] = feat[col].replace([np.inf, -np.inf], np.nan)

    dfQ = sector_neutral_rank(feat, ['ebitda_margin'], [True])
    dfV = sector_neutral_rank(dfQ,  ['ev_fcf','pe'],   [False, False])
    dfM = sector_neutral_rank(dfV,  ['r_12m1','ra_6m'], [True, True])
    dfL = sector_neutral_rank(dfM,  ['dd_12m','atr_pct'], [False, False])

    dfL['ScoreQ'] = dfL[['score_ebitda_margin']].mean(axis=1)
    dfL['ScoreV'] = dfL[['score_ev_fcf','score_pe']].mean(axis=1)
    dfL['ScoreM'] = dfL[['score_r_12m1','score_ra_6m']].mean(axis=1)
    dfL['ScoreL'] = dfL[['score_dd_12m','score_atr_pct']].mean(axis=1)
    dfL.loc[dfL['gt_sma200']<0.5, 'ScoreM'] = 0.0  # momentum gate
    dfL['ScoreComposite'] = 0.35*dfL['ScoreM'] + 0.25*dfL['ScoreQ'] + 0.25*dfL['ScoreV'] + 0.15*dfL['ScoreL']
    scores = dfL.copy()

    return scores

# Technicals
def tech_state_row(r):
    rsi14 = r['rsi14']; px = r['last_price']
    bb_low = r['bb_low']; bb_up = r['bb_up']; bb_mid = r['bb_mid']
    sma50 = r['sma50']; sma200 = r['sma200']
    bb_bw = (bb_up - bb_low) / (bb_mid + 1e-12) if pd.notna(bb_up) and pd.notna(bb_low) and pd.notna(bb_mid) else np.nan
    mean_rev = (pd.notna(rsi14) and rsi14 < 30) and (pd.notna(bb_low) and px <= bb_low)
    momentum = (pd.notna(rsi14) and 55 <= rsi14 <= 75) and (pd.notna(sma50) and px > sma50) and (pd.notna(sma200) and px > sma200) and (pd.notna(bb_bw) and bb_bw > 0)
    stretched = (pd.notna(rsi14) and rsi14 > 80) or (pd.notna(bb_up) and px > bb_up*1.02)
    return pd.Series({
        'tech_mean_reversion_long': bool(mean_rev),
        'tech_momentum_long': bool(momentum),
        'tech_avoid_stretched': bool(stretched),
        'bb_bandwidth': bb_bw
    })

def tech_overlay(df: pd.DataFrame) -> pd.DataFrame:
    tech = df.apply(tech_state_row, axis=1)
    stage4 = pd.concat([df, tech], axis=1)
    return stage4

# ---- Ranking and Diversity ----
def enforce_sector_caps(tickers, sectors, max_frac=SECTOR_CAP, total_n=DEFAULT_SHORTLIST_N) -> List[str]:
    cap = math.ceil(max_frac * total_n)
    kept = []
    per_sector = {}
    for t in tickers:
        sec = sectors.get(t, 'Unknown')
        if per_sector.get(sec,0) < cap:
            kept.append(t)
            per_sector[sec] = per_sector.get(sec,0) + 1
    return kept

def bucket_and_pick(df, k=TOPK_PER_BUCKET, shortlist_n=DEFAULT_SHORTLIST_N) -> List[str]:
    df = df.copy()
    # Rank descending inside each sector for each pillar
    picks = []
    pillars = ['ScoreQ','ScoreV','ScoreM','ScoreL']
    for p in pillars:
        # take global top k per pillar but track sector caps later
        topk = df.sort_values(p, ascending=False).head(k*5)  # collect more to survive caps
        picks.extend(topk['ticker'].tolist())
    picks = list(dict.fromkeys(picks))  # de‑duplicate, preserve order
    # Enforce sector caps
    sector_map = dict(zip(df['ticker'], df['sector']))
    picks = enforce_sector_caps(picks, sector_map, max_frac=SECTOR_CAP, total_n=shortlist_n)
    # If more than shortlist_n, trim by composite score; if less, backfill by composite
    comp_sorted = df.sort_values('ScoreComposite', ascending=False)
    if len(picks) < shortlist_n:
        for t in comp_sorted['ticker']:
            if t not in picks:
                picks.append(t)
            if len(picks) >= shortlist_n: break
    if len(picks) > shortlist_n:
        # trim by keeping those with highest composite
        picks = sorted(picks, key=lambda t: float(comp_sorted.loc[comp_sorted['ticker']==t, 'ScoreComposite'].values[0]), reverse=True)[:shortlist_n]
    return picks

# ---- Payload builder ----
def build_payload(picks, df, universe):
    sub = df[df['ticker'].isin(picks)].copy()
    sub = sub.sort_values('ScoreComposite', ascending=False)
    records = []
    for _, r in sub.iterrows():
        rec = {
            'ticker': r['ticker'],
            'sector': r['sector'],
            'scores': {
                'quality': float(r.get('ScoreQ', np.nan)),
                'value': float(r.get('ScoreV', np.nan)),
                'momentum': float(r.get('ScoreM', np.nan)),
                'lowvol': float(r.get('ScoreL', np.nan)),
                'composite': float(r.get('ScoreComposite', np.nan))
            },
            'technicals': {
                'rsi14': float(r.get('rsi14', np.nan)),
                'sma50': float(r.get('sma50', np.nan)),
                'sma200': float(r.get('sma200', np.nan)),
                'bb_low': float(r.get('bb_low', np.nan)),
                'bb_mid': float(r.get('bb_mid', np.nan)),
                'bb_up': float(r.get('bb_up', np.nan)),
                'mean_reversion_long': bool(r.get('tech_mean_reversion_long', False)),
                'momentum_long': bool(r.get('tech_momentum_long', False)),
                'avoid_stretched': bool(r.get('tech_avoid_stretched', False))
            },
            'why': None,
            'flags': []
        }
        # Simple rationale
        reasons = []
        if rec['scores']['momentum']>0.7 and rec['technicals']['momentum_long']:
            reasons.append('Quality+Momentum setup; price above SMAs with healthy trend')
        if rec['scores']['value']>0.7:
            reasons.append('Attractive value vs sector peers')
        if rec['scores']['lowvol']>0.7:
            reasons.append('Lower downside volatility')
        if rec['technicals']['mean_reversion_long']:
            reasons.append('Near lower Bollinger band with oversold RSI (MR entry)')
        rec['why'] = '; '.join(reasons) if reasons else 'Balanced factor profile with supportive technicals'
        if rec['technicals']['avoid_stretched']:
            rec['flags'].append('stretched')
        records.append(rec)

    method='bucket_topk_sector_neutral'
    payload = {
        'as_of': str(TODAY.date()),
        'universe': universe,
        'method': method,
        'shortlist_n': len(records),
        'shortlist': records
    }
    return payload

# ---- Main Function ----
def get_shortlist(
    universe_kind: str = "combined",
    shortlist_n: int = DEFAULT_SHORTLIST_N
) -> Dict:
    TICKERS = load_universe(kind=universe_kind)
    yf_adapter = YFinanceAdapter(interval=PRICE_BAR, start=START_PRICES)
    prices = yf_adapter.load_raw_df(TICKERS)

    universe_liq = liquidity_filter(prices, TICKERS)
    fund = compute_fundamentals(universe_liq)
    passed = hard_screen(fund)
    scores = sector_scoring(passed, prices)
    tech = tech_overlay(scores)
    picks = bucket_and_pick(tech, shortlist_n=shortlist_n)
    payload = build_payload(picks, tech, universe_kind)

    return payload

# ---- CLI testing ----
if __name__ == "__main__":
    start_time = time.time()
    shortlist = get_shortlist(universe_kind="default")
    print(json.dumps(shortlist, indent=2))
