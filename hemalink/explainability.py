"""Module 6 - explainability (association-based, NOT causal/clinical).

Global: permutation importance. Local: per-feature contribution relative to a
reference (a lightweight model-agnostic attribution). These explain the MODEL's
behaviour; they are statistical associations, never clinical causal claims.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance


def global_importance(model, X, y, feature_names, scoring=None, n_repeats=10, seed=0):
    r = permutation_importance(model, X, y, n_repeats=n_repeats, random_state=seed,
                               scoring=scoring)
    return (pd.DataFrame({"feature": feature_names,
                          "importance_mean": r.importances_mean,
                          "importance_std": r.importances_std})
            .sort_values("importance_mean", ascending=False).reset_index(drop=True))


def local_attribution(predict_fn, x_row, X_background, feature_names):
    """Occlusion-style local attribution: effect of replacing each feature with its
    background median on the prediction. Returns per-feature contribution."""
    x_row = np.asarray(x_row, float).reshape(1, -1)
    base = np.median(X_background, axis=0)
    full = float(predict_fn(x_row)[0])
    contribs = []
    for j in range(x_row.shape[1]):
        x_mod = x_row.copy(); x_mod[0, j] = base[j]
        contribs.append(full - float(predict_fn(x_mod)[0]))
    return (pd.DataFrame({"feature": feature_names, "contribution": contribs})
            .sort_values("contribution", key=np.abs, ascending=False).reset_index(drop=True))
