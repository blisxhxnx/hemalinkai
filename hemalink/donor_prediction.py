"""Module 2 - donor availability / return prediction.

Two settings:
  (a) REAL UCI donor-return benchmark (cross-sectional; stratified split, seeds).
  (b) SYNTHETIC donor-response prediction (time-aware chronological split).

Separate concepts (never conflated): medical ELIGIBILITY (hard, human-verified),
WILLINGNESS, RESPONSE probability, AVAILABILITY. This module estimates *response
probability* only. It never authorises donation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.calibration import CalibratedClassifierCV

from .evaluation import classification_metrics, calibration_curve_points

UCI_FEATURES = ["recency_months", "frequency", "monetary_cc", "time_months", "avg_months_between"]
SYN_FEATURES = ["distance_km", "days_since_last_donation", "donor_rested_ratio",
                "donor_prior_donations", "donor_recent_requests", "donor_prev_accept",
                "season", "eligible_spacing"]


def _build(name, seed, pos_weight=1.0):
    if name == "logreg":
        return Pipeline([("sc", StandardScaler()),
                         ("clf", LogisticRegression(max_iter=1000, class_weight="balanced",
                                                    random_state=seed))])
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=400, min_samples_leaf=3, n_jobs=-1,
                                      class_weight="balanced_subsample", random_state=seed)
    if name == "xgboost":
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=400, max_depth=4, learning_rate=0.05,
                             subsample=0.9, colsample_bytree=0.9, n_jobs=-1,
                             random_state=seed, eval_metric="logloss",
                             scale_pos_weight=pos_weight)
    raise ValueError(name)


def _fit_predict(name, Xtr, ytr, Xte, seed, calibrate=True):
    pos_weight = float((ytr == 0).sum() / max(1, (ytr == 1).sum())) if name == "xgboost" else 1.0
    base = _build(name, seed, pos_weight)
    if calibrate and len(np.unique(ytr)) == 2:
        # calibrate probabilities with isotonic on a CV of the training set
        model = CalibratedClassifierCV(base, method="isotonic", cv=3)
        model.fit(Xtr, ytr)
    else:
        model = base.fit(Xtr, ytr)
    prob = model.predict_proba(Xte)[:, 1]
    return model, prob


# ----------------------------------------------------------------- UCI (real)
def run_uci(df: pd.DataFrame, seeds=(0, 1, 2, 3, 4), test_frac=0.25) -> pd.DataFrame:
    from sklearn.model_selection import train_test_split
    X = df[UCI_FEATURES].to_numpy(float); y = df["donated"].to_numpy(int)
    rows = []
    for name in ["logreg", "random_forest", "xgboost"]:
        for seed in seeds:
            Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=test_frac,
                                                  stratify=y, random_state=seed)
            _, prob = _fit_predict(name, Xtr, ytr, Xte, seed)
            m = classification_metrics(yte, prob)
            rows.append({"dataset": "real_uci", "model": name, "seed": seed, **m})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- synthetic
def _chrono_split(df, val_frac=0.2, test_frac=0.2):
    df = df.sort_values("date").reset_index(drop=True)
    n = len(df); nt = int(n * test_frac); nv = int(n * val_frac)
    return df.iloc[:n - nv - nt], df.iloc[n - nv - nt:n - nt], df.iloc[n - nt:]


def run_synthetic(responses: pd.DataFrame, seeds=(0, 1, 2)) -> pd.DataFrame:
    tr, va, te = _chrono_split(responses)
    Xtr, ytr = tr[SYN_FEATURES].to_numpy(float), tr["responded"].to_numpy(int)
    Xte, yte = te[SYN_FEATURES].to_numpy(float), te["responded"].to_numpy(int)
    rows = []
    # trivial baseline: predict base rate
    base_rate = float(ytr.mean())
    m = classification_metrics(yte, np.full(len(yte), base_rate))
    rows.append({"dataset": "synthetic", "model": "base_rate", "seed": -1, **m})
    for name in ["logreg", "random_forest", "xgboost"]:
        for seed in seeds:
            _, prob = _fit_predict(name, Xtr, ytr, Xte, seed)
            m = classification_metrics(yte, prob)
            rows.append({"dataset": "synthetic", "model": name, "seed": seed, **m})
    return pd.DataFrame(rows)


def fit_response_model(responses: pd.DataFrame, seed=0):
    """Fit a calibrated response-probability model for backend/matching use."""
    tr, va, te = _chrono_split(responses)
    X, y = tr[SYN_FEATURES].to_numpy(float), tr["responded"].to_numpy(int)
    model, _ = _fit_predict("xgboost", X, y, X[:1], seed)  # fit; dummy predict
    return model


def calibration_points(responses: pd.DataFrame, seed=0):
    tr, va, te = _chrono_split(responses)
    _, prob = _fit_predict("xgboost", tr[SYN_FEATURES].to_numpy(float),
                           tr["responded"].to_numpy(int),
                           te[SYN_FEATURES].to_numpy(float), seed)
    return calibration_curve_points(te["responded"].to_numpy(int), prob)
