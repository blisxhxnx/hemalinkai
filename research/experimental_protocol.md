# HemaLinkAI — Experimental Protocol

## Hypotheses
- **H1** Longitudinal forecasting beats interval baselines.
- **H2** Willingness-aware ranking beats nearest-donor matching.
- **H3** Temporal graph beats non-graph (and static) for link prediction.
- **H4** Fair allocation reduces donor over-concentration without unacceptable efficiency loss.
- **H5** Selective prediction improves reliability via abstention.
- **H6** The system is robust to missing records relative to a rule-based baseline.

## Splitting (leakage control)
- **Forecasting:** chronological split by event date (60/20/20). Features use only past
  intervals; target is the *next* interval.
- **Donor (UCI):** stratified split, 5 seeds (cross-sectional dataset, no time).
- **Donor (synthetic) / graph:** chronological split by contact date; graph aggregation uses
  **only training-period responded edges** (val/test edges never enter the graph).
- **Matching:** simulated over the last 20% of time as weekly rounds.

## Models & baselines
Forecasting: last-interval, moving-average, exponential-smoothing (baselines) vs RF, XGBoost.
Donor: base-rate vs logistic, RF, XGBoost (class-weighted; isotonic calibration).
Graph: non-graph (tabular) vs static vs temporal bipartite GraphSAGE (same edge features).
Matching: greedy-nearest, prob-greedy, Hungarian (fairness off/on).

## Metrics
Regression: MAE/RMSE/MedAE + conformal PICP/MPIW. Classification: ROC-AUC, PR-AUC,
precision/recall/F1, Brier, calibration/ECE. Ranking: MRR, P@K, R@K, NDCG@K. Allocation:
match/success rate, Jain index, unique donors, top-5% load share, distance. Uncertainty:
risk–coverage/AURC, selective accuracy.

## Statistics
Mean ± std over ≥3 seeds (5 for UCI). Baselines deterministic. Reproducible via fixed seeds
and saved configs. (Formal significance tests are future work given synthetic-data caveats —
`limitations.md`.)

## Hardware / software
CPU-only (Intel i3, 4 logical cores); Python 3.11; scikit-learn, XGBoost, PyTorch 2.6 (CPU).
Recorded in `experiments/summary.json` (`hardware`).
