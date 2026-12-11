"""Evaluation metrics: classification, calibration, ranking, regression."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (roc_auc_score, average_precision_score, f1_score,
                             precision_score, recall_score, brier_score_loss,
                             confusion_matrix)


# ------------------------------------------------------------------ classification
def classification_metrics(y_true, y_prob, threshold=0.5) -> dict:
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob >= threshold).astype(int)
    out = {}
    try:
        out["roc_auc"] = float(roc_auc_score(y_true, y_prob))
    except ValueError:
        out["roc_auc"] = float("nan")
    try:
        out["pr_auc"] = float(average_precision_score(y_true, y_prob))
    except ValueError:
        out["pr_auc"] = float("nan")
    out["precision"] = float(precision_score(y_true, y_pred, zero_division=0))
    out["recall"] = float(recall_score(y_true, y_pred, zero_division=0))
    out["f1"] = float(f1_score(y_true, y_pred, zero_division=0))
    out["brier"] = float(brier_score_loss(y_true, y_prob))
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    out.update({"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)})
    out["prevalence"] = float(y_true.mean())
    return out


def calibration_curve_points(y_true, y_prob, n_bins=10):
    y_true = np.asarray(y_true); y_prob = np.asarray(y_prob)
    bins = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(y_prob, bins) - 1, 0, n_bins - 1)
    xs, ys, ece = [], [], 0.0
    for b in range(n_bins):
        m = idx == b
        if m.sum() == 0:
            continue
        conf = y_prob[m].mean(); acc = y_true[m].mean()
        xs.append(conf); ys.append(acc)
        ece += (m.sum() / len(y_true)) * abs(acc - conf)
    return np.array(xs), np.array(ys), float(ece)


# ------------------------------------------------------------------ ranking
def precision_at_k(ranked_labels, k):
    r = np.asarray(ranked_labels[:k])
    return float(r.sum() / k) if k > 0 else 0.0


def recall_at_k(ranked_labels, k, n_relevant):
    r = np.asarray(ranked_labels[:k])
    return float(r.sum() / n_relevant) if n_relevant > 0 else 0.0


def ndcg_at_k(ranked_labels, k):
    r = np.asarray(ranked_labels[:k], dtype=float)
    if r.sum() == 0:
        return 0.0
    discounts = 1.0 / np.log2(np.arange(2, len(r) + 2))
    dcg = float((r * discounts).sum())
    ideal = np.sort(ranked_labels)[::-1][:k].astype(float)
    idcg = float((ideal * discounts[:len(ideal)]).sum())
    return dcg / idcg if idcg > 0 else 0.0


def mrr(ranked_labels):
    for i, v in enumerate(ranked_labels):
        if v:
            return 1.0 / (i + 1)
    return 0.0


def ranking_metrics_per_query(scores, labels, ks=(1, 3, 5, 10)):
    """scores, labels for one query's candidates. Returns dict of ranking metrics."""
    order = np.argsort(-np.asarray(scores))
    ranked = np.asarray(labels)[order]
    n_rel = int(np.sum(labels))
    out = {"mrr": mrr(ranked), "n_rel": n_rel, "n_cand": len(labels)}
    for k in ks:
        out[f"p@{k}"] = precision_at_k(ranked, k)
        out[f"r@{k}"] = recall_at_k(ranked, k, n_rel)
        out[f"ndcg@{k}"] = ndcg_at_k(ranked, k)
    return out


def aggregate_ranking(per_query, ks=(1, 3, 5, 10)):
    """Mean over queries that have >=1 relevant candidate."""
    valid = [q for q in per_query if q["n_rel"] > 0]
    if not valid:
        return {}
    keys = ["mrr"] + [f"{m}@{k}" for k in ks for m in ("p", "r", "ndcg")]
    return {k: float(np.mean([q[k] for q in valid])) for k in keys} | \
           {"n_queries": len(valid)}


# ------------------------------------------------------------------ regression
def regression_metrics(y_true, y_pred):
    y_true = np.asarray(y_true, float); y_pred = np.asarray(y_pred, float)
    err = y_pred - y_true
    return {"mae": float(np.mean(np.abs(err))),
            "rmse": float(np.sqrt(np.mean(err ** 2))),
            "medae": float(np.median(np.abs(err))),
            "bias": float(np.mean(err))}


def interval_metrics(y_true, lower, upper):
    y_true = np.asarray(y_true, float)
    inside = (y_true >= lower) & (y_true <= upper)
    return {"picp": float(np.mean(inside)),
            "mpiw": float(np.mean(np.asarray(upper) - np.asarray(lower)))}
