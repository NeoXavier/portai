# meta.py - build_meta_dataset(), train_meta_xgb(), load_meta_model()
# TODO: load_meta_model()

def build_meta_dataset(all_df: Dict[str, pd.DataFrame]) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    rowsX, rowsY, meta = [], [], []
    for t, df in all_df.items():
        df2 = rule_signals(df)
        mask = (df2['long_mr'] | df2['long_mom'] | df2['short_mr'] | df2['short_mom']).values
        idxs = np.where(mask)[0]
        for i in idxs:
            feats = feature_row(df2, i)
            if feats is None:
                continue
            y = label_at(df2, i)
            if y is None:
                continue
            rowsX.append(feats)
            rowsY.append(y)
            meta.append({"ticker": t, "when": df2.index[i]})
    X = pd.DataFrame(rowsX, columns=FEATURES)
    y = pd.Series(rowsY, dtype=int)
    meta = pd.DataFrame(meta)
    return X, y, meta

def train_meta_xgb(X: pd.DataFrame, y: pd.Series, accept_pct: float = ACCEPT_PCT, seed: int = 42):
    if not HAS_XGB:
        raise RuntimeError("xgboost not installed.")
    n = len(X)
    cut = int(n * 0.7)
    X_train, y_train = X.iloc[:cut], y.iloc[:cut]
    X_val, y_val = X.iloc[cut:], y.iloc[cut:]
    pos = y_train.sum()
    neg = len(y_train) - pos
    spw = float(neg / max(pos, 1))  # scale_pos_weight
    model = XGBClassifier(
        n_estimators=400, max_depth=4, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, reg_lambda=5.0,
        objective='binary:logistic', eval_metric='logloss',
        tree_method='hist', scale_pos_weight=spw, random_state=seed
    )
    model.fit(X_train, y_train)
    pva = model.predict_proba(X_val)[:,1]
    thr = float(np.quantile(pva, accept_pct))
    print(f"Meta-gate threshold (q{int(accept_pct*100)}): {thr:.3f}")
    return model, thr
