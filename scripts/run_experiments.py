"""Run the full HemaLinkAI experiment programme and save machine-readable results.

Covers: forecasting (M1), donor prediction (M2, real UCI + synthetic), temporal graph
link prediction (M3), fair matching (M4), uncertainty/selective prediction (M5),
ablations, and robustness (missingness). Writes raw + aggregated CSV/JSON per module
and a hypothesis summary. Figures: scripts/generate_figures.py.

Usage:
    python scripts/run_experiments.py [--quick]
"""
import sys, pathlib, argparse, traceback
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from hemalink import config as C
from hemalink.utils import set_seed, save_json, hardware_info
from hemalink.data_generation import generate, SynthConfig
from hemalink import datasets, forecasting, donor_prediction, graph_learning, matching
from hemalink import uncertainty


def _load_bundle(seed=0):
    if not datasets.synthetic_available():
        generate(SynthConfig(seed=seed), save=True)
    names = ["patients", "donors", "blood_banks", "transfusions", "donations",
             "requests", "responses", "forecasting", "graph_nodes", "graph_edges"]
    return {n: datasets.load_synthetic(n) for n in names}


def _agg(df, group=("model",), metrics=None):
    metrics = metrics or [c for c in df.columns if df[c].dtype != object and c != "seed"]
    g = df[df["seed"] != -1] if "seed" in df else df
    out = g.groupby(list(group))[metrics].agg(["mean", "std"]).reset_index()
    out.columns = ["_".join(c).strip("_") for c in out.columns.to_flat_index()]
    # include deterministic baselines (seed==-1) as mean with std 0
    if "seed" in df and (df["seed"] == -1).any():
        base = df[df["seed"] == -1].groupby(list(group))[metrics].mean().reset_index()
        base.columns = list(group) + [f"{m}_mean" for m in metrics]
        out = pd.concat([out, base], ignore_index=True)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    C.ensure_dirs(); set_seed(0)
    seeds = (0, 1) if args.quick else (0, 1, 2)
    g_epochs = 30 if args.quick else 45
    hw = hardware_info()
    print(f"=== HemaLinkAI experiments | seeds={seeds} | {hw.get('platform')} ===")

    bundle = _load_bundle()
    summary = {"hardware": hw, "seeds": list(seeds), "data": {
        "synthetic_responses": len(bundle["responses"]),
        "synthetic_response_rate": float(bundle["responses"]["responded"].mean())}}

    # ---------- M1 forecasting ----------
    try:
        print("[M1] forecasting ...")
        fc = forecasting.run_forecasting(bundle["forecasting"], seeds=seeds)
        fc.to_csv(C.RESULTS_DIRS["forecasting"] / "results_raw.csv", index=False)
        _agg(fc).to_csv(C.RESULTS_DIRS["forecasting"] / "results_agg.csv", index=False)
        forecasting.subgroup_metrics(bundle["forecasting"]).to_csv(
            C.RESULTS_DIRS["forecasting"] / "subgroup.csv", index=False)
        best_ml = fc[fc.model.isin(["random_forest", "xgboost"])].groupby("model")["mae"].mean().min()
        best_base = fc[fc.model.isin(["last_interval", "moving_average", "exp_smoothing"])]["mae"].min()
        summary["H1_forecasting"] = {"best_ml_mae": float(best_ml),
                                     "best_baseline_mae": float(best_base),
                                     "supported": bool(best_ml < best_base)}
    except Exception:
        traceback.print_exc(); summary["H1_forecasting"] = {"error": True}

    # ---------- M2 donor prediction ----------
    try:
        print("[M2] donor prediction (real UCI + synthetic) ...")
        uci = donor_prediction.run_uci(datasets.load_uci_donor(),
                                       seeds=seeds + ((3, 4) if not args.quick else ()))
        uci.to_csv(C.RESULTS_DIRS["donor_prediction"] / "uci_raw.csv", index=False)
        _agg(uci).to_csv(C.RESULTS_DIRS["donor_prediction"] / "uci_agg.csv", index=False)
        syn = donor_prediction.run_synthetic(bundle["responses"], seeds=seeds)
        syn.to_csv(C.RESULTS_DIRS["donor_prediction"] / "synthetic_raw.csv", index=False)
        _agg(syn).to_csv(C.RESULTS_DIRS["donor_prediction"] / "synthetic_agg.csv", index=False)
        summary["M2_uci_best_pr_auc"] = float(uci.groupby("model")["pr_auc"].mean().max())
        summary["M2_syn_best_pr_auc"] = float(syn[syn.seed != -1].groupby("model")["pr_auc"].mean().max())
    except Exception:
        traceback.print_exc(); summary["M2"] = {"error": True}

    # ---------- M3 temporal graph ----------
    try:
        print("[M3] temporal graph link prediction ...")
        link, rank = graph_learning.run_graph_models(bundle, seeds=seeds, epochs=g_epochs)
        link.to_csv(C.RESULTS_DIRS["graph_learning"] / "link_raw.csv", index=False)
        rank.to_csv(C.RESULTS_DIRS["graph_learning"] / "ranking_raw.csv", index=False)
        _agg(link).to_csv(C.RESULTS_DIRS["graph_learning"] / "link_agg.csv", index=False)
        _agg(rank).to_csv(C.RESULTS_DIRS["graph_learning"] / "ranking_agg.csv", index=False)
        pr = link.groupby("model")["pr_auc"].mean()
        nd = rank.groupby("model")["ndcg@5"].mean() if "ndcg@5" in rank else None
        summary["H3_graph"] = {
            "pr_auc": {k: float(v) for k, v in pr.items()},
            "ndcg@5": ({k: float(v) for k, v in nd.items()} if nd is not None else {}),
            "temporal_beats_nongraph": bool(pr.get("temporal_graph", 0) > pr.get("non_graph", 1)),
            "temporal_beats_static": bool(pr.get("temporal_graph", 0) > pr.get("static_graph", 1)),
        }
    except Exception:
        traceback.print_exc(); summary["H3_graph"] = {"error": True}

    # ---------- M4 matching + fairness ----------
    try:
        print("[M4] fair matching ...")
        probs = matching.probs_from_responses(bundle)
        rows = [matching.simulate(bundle, probs, strategy=s) for s in
                ["greedy_nearest", "prob_greedy", "hungarian_eff", "hungarian_fair"]]
        mdf = pd.DataFrame(rows)
        mdf.to_csv(C.RESULTS_DIRS["matching"] / "results.csv", index=False)
        eff = mdf.set_index("strategy")
        summary["H2_willingness"] = {
            "greedy_nearest_success": float(eff.loc["greedy_nearest", "success_rate"]),
            "prob_greedy_success": float(eff.loc["prob_greedy", "success_rate"]),
            "supported": bool(eff.loc["prob_greedy", "success_rate"] >
                              eff.loc["greedy_nearest", "success_rate"])}
        summary["H4_fairness"] = {
            "eff_jain": float(eff.loc["hungarian_eff", "jain_fairness"]),
            "fair_jain": float(eff.loc["hungarian_fair", "jain_fairness"]),
            "eff_success": float(eff.loc["hungarian_eff", "success_rate"]),
            "fair_success": float(eff.loc["hungarian_fair", "success_rate"]),
            "supported": bool(eff.loc["hungarian_fair", "jain_fairness"] >
                              eff.loc["hungarian_eff", "jain_fairness"])}
    except Exception:
        traceback.print_exc(); summary["H4_fairness"] = {"error": True}

    # ---------- M5 uncertainty / selective prediction ----------
    try:
        print("[M5] uncertainty / selective prediction ...")
        fdf = bundle["forecasting"]
        tr, va, te = forecasting.chrono_split(fdf)
        from sklearn.ensemble import RandomForestRegressor
        rf = RandomForestRegressor(n_estimators=300, min_samples_leaf=3, n_jobs=-1,
                                   random_state=0).fit(tr[forecasting.FEATURES], tr[forecasting.TARGET])
        # per-point uncertainty = std across trees
        import numpy as np
        all_tree = np.stack([t.predict(te[forecasting.FEATURES].to_numpy())
                             for t in rf.estimators_])
        pred = all_tree.mean(0); unc = all_tree.std(0)
        err = np.abs(pred - te[forecasting.TARGET].to_numpy())
        rc = uncertainty.risk_coverage(err, -unc)
        save_json(rc, C.RESULTS_DIRS["uncertainty"] / "forecast_risk_coverage.json")
        # donor selective classification
        syn_resp = bundle["responses"]
        tr2, va2, te2 = donor_prediction._chrono_split(syn_resp)
        _, prob = donor_prediction._fit_predict(
            "xgboost", tr2[donor_prediction.SYN_FEATURES].to_numpy(float),
            tr2["responded"].to_numpy(int),
            te2[donor_prediction.SYN_FEATURES].to_numpy(float), 0)
        conf = np.abs(prob - 0.5)
        sel = uncertainty.selective_classification(te2["responded"].to_numpy(int), prob, conf)
        save_json(sel, C.RESULTS_DIRS["uncertainty"] / "donor_selective.json")
        summary["H5_uncertainty"] = {"forecast_aurc": rc["aurc"],
                                     "risk_full": rc["risks"][-1], "risk_at_50pct": rc["risks"][len(rc["risks"]) // 2],
                                     "donor_selective": sel,
                                     "supported": bool(rc["risks"][len(rc["risks"]) // 2] < rc["risks"][-1])}
    except Exception:
        traceback.print_exc(); summary["H5_uncertainty"] = {"error": True}

    # ---------- robustness (missingness) ----------
    try:
        print("[robustness] missingness sweep ...")
        rob_rows = []
        rng = np.random.default_rng(0)
        for rate in [0.0, 0.1, 0.2, 0.3]:
            fdf = bundle["forecasting"].copy()
            for col in ["std_interval", "trend", "recent3_mean"]:
                mask = rng.random(len(fdf)) < rate
                fdf.loc[mask, col] = fdf[col].median()  # simple imputation of "missing"
            res = forecasting.run_forecasting(fdf, seeds=seeds)
            for model in ["last_interval", "random_forest"]:
                sub = res[res.model == model]
                rob_rows.append({"missing_rate": rate, "model": model,
                                 "mae": float(sub["mae"].mean())})
        rob = pd.DataFrame(rob_rows)
        rob.to_csv(C.RESULTS_DIRS["robustness"] / "missingness.csv", index=False)
        hi = rob[(rob.missing_rate == 0.3)]
        ml30 = float(hi[hi.model == "random_forest"]["mae"].iloc[0])
        base30 = float(hi[hi.model == "last_interval"]["mae"].iloc[0])
        summary["H6_robustness"] = {"ml_mae_30pct_missing": ml30,
                                    "baseline_mae_30pct_missing": base30,
                                    "supported": bool(ml30 < base30)}
    except Exception:
        traceback.print_exc(); summary["H6_robustness"] = {"error": True}

    save_json(summary, C.EXPERIMENTS_DIR / "summary.json")
    _write_summary_md(summary)
    print("\nDone. Results in experiments/*/ ; summary in experiments/summary.json")


def _write_summary_md(s):
    L = ["# HemaLinkAI - Experiment Summary", "",
         "> Synthetic simulation + REAL UCI donor benchmark. No fabricated results.", "",
         "## Hypothesis outcomes", "",
         "| Hypothesis | Result | Supported |", "|---|---|---|"]
    def row(h, desc, key):
        d = s.get(key, {})
        sup = d.get("supported", "n/a")
        return f"| {h} | {desc} | {sup} |"
    L.append(row("H1", "ML forecast MAE vs best baseline", "H1_forecasting"))
    L.append(row("H2", "Willingness-aware vs nearest-donor success", "H2_willingness"))
    L.append(row("H3 (non-graph)", "temporal graph PR-AUC > non-graph", "H3_graph"))
    L.append(row("H4", "fair allocation improves Jain index", "H4_fairness"))
    L.append(row("H5", "selective prediction lowers risk", "H5_uncertainty"))
    L.append(row("H6", "ML robust vs baseline @30% missing", "H6_robustness"))
    (C.EXPERIMENTS_DIR / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
