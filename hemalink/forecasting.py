"""Module 1 - patient transfusion-window forecasting.

Predicts days-to-next-transfusion from longitudinal interval history, with conformal
prediction intervals. Chronological (leakage-safe) splitting. Baselines must be beaten
before any contribution is claimed.

The system predicts a *window*, never a prescription; clinical teams decide timing.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from .evaluation import regression_metrics, interval_metrics

FEATURES = ["n_past_intervals", "last_interval", "mean_interval", "median_interval",
            "std_interval", "min_interval", "max_interval", "recent3_mean", "trend"]
TARGET = "target_days_to_next"


def chrono_split(df: pd.DataFrame, val_frac=0.2, test_frac=0.2):
    df = df.sort_values("event_date").reset_index(drop=True)
    n = len(df); n_test = int(n * test_frac); n_val = int(n * val_frac)
    train = df.iloc[: n - n_val - n_test]
    val = df.iloc[n - n_val - n_test: n - n_test]
    test = df.iloc[n - n_test:]
    return train, val, test


# ----------------------------------------------------------------- baselines
def _pred_baseline(name, X: pd.DataFrame):
    if name == "last_interval":
        return X["last_interval"].to_numpy(float)
    if name == "moving_average":
        return X["mean_interval"].to_numpy(float)
    if name == "exp_smoothing":  # heuristic EWMA over available summaries
        return (0.5 * X["last_interval"] + 0.3 * X["recent3_mean"]
                + 0.2 * X["mean_interval"]).to_numpy(float)
    raise ValueError(name)


def _make_model(name, seed):
    if name == "random_forest":
        return RandomForestRegressor(n_estimators=300, min_samples_leaf=3,
                                     n_jobs=-1, random_state=seed)
    if name == "xgboost":
        from xgboost import XGBRegressor
        return XGBRegressor(n_estimators=400, max_depth=4, learning_rate=0.05,
                            subsample=0.9, colsample_bytree=0.9, n_jobs=-1,
                            random_state=seed, objective="reg:squarederror")
    raise ValueError(name)


def _conformal_halfwidth(resid_abs, alpha=0.1):
    n = len(resid_abs)
    level = min(1.0, np.ceil((n + 1) * (1 - alpha)) / n)
    return float(np.quantile(resid_abs, level))


def run_forecasting(df: pd.DataFrame, seeds=(0, 1, 2), alpha=0.1) -> pd.DataFrame:
    """Return tidy per-(model, seed) metrics with conformal intervals."""
    train, val, test = chrono_split(df)
    Xtr, ytr = train[FEATURES], train[TARGET].to_numpy(float)
    Xval, yval = val[FEATURES], val[TARGET].to_numpy(float)
    Xte, yte = test[FEATURES], test[TARGET].to_numpy(float)
    rows = []

    # baselines (deterministic; conformal width calibrated on val)
    for name in ["last_interval", "moving_average", "exp_smoothing"]:
        val_pred = _pred_baseline(name, Xval)
        hw = _conformal_halfwidth(np.abs(yval - val_pred), alpha)
        pred = _pred_baseline(name, Xte)
        m = regression_metrics(yte, pred)
        m.update(interval_metrics(yte, pred - hw, pred + hw))
        rows.append({"model": name, "seed": -1, **m})

    # ML models (seeded)
    for name in ["random_forest", "xgboost"]:
        for seed in seeds:
            model = _make_model(name, seed).fit(Xtr, ytr)
            val_pred = model.predict(Xval)
            hw = _conformal_halfwidth(np.abs(yval - val_pred), alpha)
            pred = model.predict(Xte)
            m = regression_metrics(yte, pred)
            m.update(interval_metrics(yte, pred - hw, pred + hw))
            rows.append({"model": name, "seed": seed, **m})
    out = pd.DataFrame(rows)
    out["n_test"] = len(test)
    return out


def fit_best(df: pd.DataFrame, seed=0):
    """Fit an RF forecaster on all-but-test for backend/demo use; return (model, hw)."""
    train, val, test = chrono_split(df)
    model = _make_model("random_forest", seed).fit(train[FEATURES], train[TARGET])
    hw = _conformal_halfwidth(np.abs(val[TARGET].to_numpy(float) - model.predict(val[FEATURES])))
    return model, hw


def subgroup_metrics(df: pd.DataFrame, seed=0):
    """MAE by history-length subgroup on the test split (fairness/robustness view)."""
    train, val, test = chrono_split(df)
    model = _make_model("random_forest", seed).fit(train[FEATURES], train[TARGET])
    test = test.copy()
    test["pred"] = model.predict(test[FEATURES])
    test["hist_bucket"] = pd.cut(test["n_past_intervals"], [0, 3, 6, 10, 100],
                                 labels=["1-3", "4-6", "7-10", "11+"])
    rows = []
    for b, sub in test.groupby("hist_bucket", observed=True):
        if len(sub):
            rows.append({"subgroup": str(b), "n": len(sub),
                         "mae": float(np.mean(np.abs(sub["pred"] - sub[TARGET])))})
    return pd.DataFrame(rows)
