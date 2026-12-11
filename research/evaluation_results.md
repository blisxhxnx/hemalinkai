# HemaLinkAI — Evaluation Results

All numbers are mean over seeds from `experiments/` (run `scripts/run_experiments.py`).
Data: synthetic simulation (300 patients / 900 donors) + **real UCI** donor benchmark.
Chronological / grouped splits; no test leakage.

## M1 · Transfusion-window forecasting (days-to-next)
| Model | MAE | RMSE | PICP(90%) | MPIW |
|---|---|---|---|---|
| **xgboost** | **3.48** | 5.22 | 0.928 | 19.8 |
| random_forest | 3.49 | 5.29 | 0.927 | 20.2 |
| exp_smoothing (baseline) | 3.76 | 5.51 | 0.934 | 21.5 |
| last_interval (baseline) | 4.01 | 6.46 | 0.938 | 26.0 |
| moving_average (baseline) | 5.37 | 6.57 | 0.912 | 21.5 |

**H1 supported** (ML < best baseline), margin modest (~7.5%). Conformal coverage ≈ nominal.

## M2 · Donor-return prediction
**Real UCI** (prevalence 0.238):
| Model | ROC-AUC | PR-AUC | Brier |
|---|---|---|---|
| logreg | 0.735 | 0.490 | 0.156 |
| random_forest | 0.716 | 0.454 | 0.161 |
| xgboost | 0.698 | 0.433 | 0.163 |

**Synthetic response** (prevalence ≈0.10): best PR-AUC 0.533 (xgboost) vs base-rate 0.105;
ROC-AUC ≈0.91. Calibrated probabilities (isotonic).

## M3 · Temporal graph link prediction (ranking)
| Model | MRR | NDCG@5 | P@1 | R@5 |
|---|---|---|---|---|
| non_graph (GBDT-style) | 0.734 | 0.734 | 0.574 | 0.882 |
| static_graph | 0.740 | 0.737 | 0.582 | 0.884 |
| temporal_graph | 0.738 | 0.736 | 0.580 | 0.883 |

**H3 marginal.** Graph ≈ tabular at this scale; collaborative signal is small once rich
edge features exist. (In data-scarcer settings the graph gained more — see limitations.)

## M4 · Fair, constrained allocation (weekly rounds, test period)
| Strategy | Match rate | Success | Jain fairness | Unique donors | Avg dist (km) |
|---|---|---|---|---|---|
| greedy_nearest | 1.00 | 0.100 | 0.556 | 393 | 48.5 |
| prob_greedy | 1.00 | 0.205 | 0.597 | 533 | 84.6 |
| hungarian_eff | 1.00 | 0.207 | 0.593 | 550 | 60.0 |
| **hungarian_fair** | 1.00 | 0.197 | **0.758** | 603 | 63.9 |

**H2 supported** (willingness ≫ nearest: 0.205 vs 0.100). **H4 supported** (fairness
0.59→0.76 for a 0.01 success cost; more unique donors used).

## M5 · Uncertainty / selective prediction
- Forecast risk–coverage AURC = 1.54; selective MAE at 50% coverage = 1.81 vs 3.50 full.
- Donor selective classification: **accuracy 0.969 @ 80% coverage** vs 0.908 full. **H5 supported.**

## Robustness (missingness)
| % missing | RF MAE | last_interval MAE |
|---|---|---|
| 0 | 3.49 | 4.01 |
| 10 | 3.51 | 4.01 |
| 20 | 3.53 | 4.01 |
| 30 | 3.57 | 4.01 |

**H6 supported:** ML degrades gracefully and stays below the baseline at 30% missing.

## Summary
5/6 hypotheses supported; H3 only marginal. See `ablation_study.md`, `robustness_study.md`,
and `limitations.md`. Figures in `paper/figures/`.
