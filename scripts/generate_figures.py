"""Generate publication figures from REAL experiment outputs (no invented data).

Usage: python scripts/generate_figures.py
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from hemalink import config as C

plt.rcParams.update({"figure.dpi": 130, "savefig.dpi": 200, "font.size": 10,
                     "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False,
                     "axes.spines.right": False})
FIG = C.FIGURES_DIR; FIG.mkdir(parents=True, exist_ok=True)
EXP = C.EXPERIMENTS_DIR


def _save(fig, name):
    p = FIG / name; fig.tight_layout(); fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    print("  wrote", p.name)


def forecasting():
    p = EXP / "forecasting" / "results_agg.csv"
    if not p.exists():
        return
    d = pd.read_csv(p).sort_values("mae_mean")
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.barh(d["model"], d["mae_mean"], color="#2250b4")
    ax.invert_yaxis(); ax.set_xlabel("MAE (days, lower better)")
    ax.set_title("Transfusion-window forecasting — MAE by model")
    _save(fig, "fig_forecasting_mae.png")


def donor_uci():
    p = EXP / "donor_prediction" / "uci_agg.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    x = np.arange(len(d)); w = 0.35
    ax.bar(x - w / 2, d["roc_auc_mean"], w, label="ROC-AUC", color="#2250b4")
    ax.bar(x + w / 2, d["pr_auc_mean"], w, label="PR-AUC", color="#059669")
    ax.set_xticks(x); ax.set_xticklabels(d["model"]); ax.legend()
    ax.set_title("Donor-return prediction — REAL UCI benchmark")
    _save(fig, "fig_donor_uci.png")


def graph_ranking():
    p = EXP / "graph_learning" / "ranking_agg.csv"
    if not p.exists():
        return
    d = pd.read_csv(p).set_index("model")
    metrics = [m for m in ["mrr_mean", "ndcg@5_mean", "p@1_mean"] if m in d.columns]
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    x = np.arange(len(metrics)); w = 0.25
    for i, model in enumerate(["non_graph", "static_graph", "temporal_graph"]):
        if model in d.index:
            ax.bar(x + (i - 1) * w, [d.loc[model, m] for m in metrics], w, label=model)
    ax.set_xticks(x); ax.set_xticklabels([m.replace("_mean", "") for m in metrics])
    ax.legend(fontsize=8); ax.set_ylim(0.3, 0.85)
    ax.set_title("Link prediction — ranking (graph vs tabular; gains are marginal)")
    _save(fig, "fig_graph_ranking.png")


def matching():
    p = EXP / "matching" / "results.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    x = np.arange(len(d)); w = 0.35
    ax.bar(x - w / 2, d["success_rate"], w, label="Success rate", color="#2250b4")
    ax.bar(x + w / 2, d["jain_fairness"], w, label="Jain fairness", color="#d97706")
    ax.set_xticks(x); ax.set_xticklabels(d["strategy"], rotation=15, ha="right")
    ax.legend(); ax.set_title("Allocation — success vs fairness trade-off")
    _save(fig, "fig_matching_fairness.png")


def robustness():
    p = EXP / "robustness" / "missingness.csv"
    if not p.exists():
        return
    d = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    for model, sub in d.groupby("model"):
        ax.plot(sub["missing_rate"] * 100, sub["mae"], marker="o", label=model)
    ax.set_xlabel("% missing records"); ax.set_ylabel("MAE (days)")
    ax.set_title("Robustness to missing data"); ax.legend()
    _save(fig, "fig_robustness.png")


def risk_coverage():
    p = EXP / "uncertainty" / "forecast_risk_coverage.json"
    if not p.exists():
        return
    rc = json.loads(p.read_text())
    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    ax.plot(rc["coverages"], rc["risks"], marker="o", color="#b91c1c")
    ax.set_xlabel("Coverage (fraction retained)"); ax.set_ylabel("Selective MAE (days)")
    ax.set_title(f"Selective prediction — risk vs coverage (AURC={rc['aurc']:.2f})")
    _save(fig, "fig_risk_coverage.png")


def main():
    print("Generating figures from experiment outputs:")
    for f in [forecasting, donor_uci, graph_ranking, matching, robustness, risk_coverage]:
        try:
            f()
        except Exception as e:  # noqa: BLE001
            print("  skip", f.__name__, e)
    print("Done ->", FIG)


if __name__ == "__main__":
    main()
