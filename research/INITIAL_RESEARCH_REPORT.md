# HemaLinkAI — Initial Research Report

**Title.** An Uncertainty-Aware, Temporal Graph Intelligence and Predictive Donor
Mobilization Platform for Transfusion-Dependent Thalassemia Care.

**One-line.** A reproducible, decision-support framework that forecasts patient transfusion
windows with calibrated uncertainty, predicts donor willingness, and allocates compatible
donors fairly — with hard clinical/consent constraints and a human always in the loop.

## 1. Problem
Transfusion-dependent thalassemia requires lifelong, regular RBC transfusions. Coordinating
the right compatible donor at the right time is hard: demand is patient-specific, donor
availability is uncertain, rare groups are scarce, and ad-hoc appeals over-burden a few
willing donors. Prior work forecasts demand at population level (statistical) or predicts
donor return in isolation — not an integrated, uncertainty-aware, fair coordination system.

## 2. Approach (7 modules)
1. Patient transfusion-window forecasting (RF/XGB + conformal intervals + tiers).
2. Donor-return/response prediction (calibrated; real UCI + synthetic).
3. Temporal bipartite patient–donor graph (link prediction / ranking).
4. Compatibility- and consent-constrained, fairness-aware allocation (Hungarian + Jain).
5. Uncertainty & selective prediction (risk–coverage, abstention).
6. Explainability (permutation + occlusion).
7. Responsible, consent-gated, non-coercive communication (never auto-sent).

## 3. Data
Real: UCI Blood Transfusion (748 donors) — donor-return benchmark only. Synthetic: seeded
longitudinal simulation (300 patients / 900 donors / 12 banks) with injected realism. Real
and synthetic never merged. Full audit in `dataset_audit.md`.

## 4. Key results (executed)
- H1 ✓ forecasting MAE 3.48 < 3.76 baseline (modest).
- H2 ✓ willingness ranking success 0.205 vs 0.100 nearest.
- H3 ➖ temporal graph only marginally > non-graph (0.526 vs 0.523 PR-AUC).
- H4 ✓ fair allocation Jain 0.76 vs 0.59 (small success cost).
- H5 ✓ selective accuracy 0.97 @80% coverage vs 0.91 full.
- H6 ✓ robust to 30% missing (MAE 3.57 vs baseline 4.01).
Details: `evaluation_results.md`, figures in `paper/figures/`.

## 5. Contribution
The **integration** (UTPDRA framework) + reproducible testbed + real donor benchmark, with
safety as hard constraints. We explicitly do **not** claim a graph advantage or clinical
validation. See `novelty_statement.md`.

## 6. Ethics & limits
Decision support only; AI never approves medical decisions; consent-gated, non-coercive;
synthetic data ≠ clinical evidence. See `ethics.md`, `limitations.md`.

## 7. Reproduce
See `reproducibility.md` (4 commands regenerate data, experiments, and figures).
