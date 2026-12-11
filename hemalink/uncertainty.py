"""Module 5 - uncertainty-aware decision support.

Split-conformal prediction intervals + selective prediction (abstention). Confidence
tiers are derived from VALIDATED thresholds (validation-set quantiles), not arbitrary
labels. When evidence is weak the system is designed to defer to human review.
"""
from __future__ import annotations

import numpy as np


class ConformalRegressor:
    """Normalised split-conformal intervals; confidence tiers from val-set quantiles."""

    def __init__(self, alpha=0.1):
        self.alpha = alpha

    def calibrate(self, y_val, pred_val, scale_val=None):
        resid = np.abs(np.asarray(y_val) - np.asarray(pred_val))
        self.normalised = scale_val is not None
        s = resid / scale_val if self.normalised else resid
        n = len(s)
        level = min(1.0, np.ceil((n + 1) * (1 - self.alpha)) / n)
        self.q_ = float(np.quantile(s, level))
        # confidence-tier thresholds from the distribution of (scaled) residuals
        self.t_high_ = float(np.quantile(s, 0.5))
        self.t_mod_ = float(np.quantile(s, 0.8))
        return self

    def interval(self, pred, scale=None):
        hw = self.q_ * (scale if (self.normalised and scale is not None) else 1.0)
        return pred - hw, pred + hw

    def tier(self, scale=None):
        """high / moderate / insufficient, from the per-point scale (uncertainty)."""
        if not self.normalised or scale is None:
            return "moderate"
        if scale <= self.t_high_:
            return "high"
        if scale <= self.t_mod_:
            return "moderate"
        return "insufficient"


def risk_coverage(errors, confidence, n_points=20):
    """Selective risk--coverage: sort by confidence desc, report risk vs coverage, AURC."""
    errors = np.asarray(errors, float)
    order = np.argsort(-np.asarray(confidence, float))
    e = errors[order]
    covs = np.linspace(1.0 / n_points, 1.0, n_points)
    risks = [float(e[: max(1, int(round(c * len(e))))].mean()) for c in covs]
    return {"coverages": covs.tolist(), "risks": risks, "aurc": float(np.trapz(risks, covs))}


def selective_classification(y_true, y_prob, confidence, target_coverage=0.8):
    """At a coverage level, report accuracy on retained (most-confident) predictions."""
    y_true = np.asarray(y_true); y_prob = np.asarray(y_prob)
    order = np.argsort(-np.asarray(confidence))
    k = max(1, int(round(target_coverage * len(y_true))))
    keep = order[:k]
    pred = (y_prob[keep] >= 0.5).astype(int)
    return {"coverage": k / len(y_true),
            "selective_accuracy": float((pred == y_true[keep]).mean()),
            "full_accuracy": float(((y_prob >= 0.5).astype(int) == y_true).mean())}
