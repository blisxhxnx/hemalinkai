# HemaLinkAI — Research Gap Matrix

Only gaps supported by the literature review are retained.

| Research area | Existing methods | Documented limitation | HemaLinkAI contribution |
|---|---|---|---|
| Transfusion/blood demand | Population-level statistical forecasts (GEE); inventory models (refs 2–3) | Not patient-level; no prediction intervals / abstention | **Patient-level** next-window forecast with **conformal intervals + confidence tiers** |
| Donor return/availability | Cross-sectional classifiers on donor RFM (refs 1,4–6) | No temporal network context; often accuracy-only, uncalibrated | Time-aware response prediction with **calibration + PR-AUC** on imbalance; real UCI benchmark |
| Donor matching | Rule-based (blood group + nearest) | Network-unaware; ignores predicted willingness | **Willingness-aware, constrained** allocation (compatibility/consent/spacing as hard constraints) |
| Resource allocation | Static one-shot optimisation | No fairness; over-uses a few donors | **Fairness-aware** assignment (Jain index), explicit efficiency–equity trade-off |
| Network modelling | Donor- or patient-only models | No joint patient–donor temporal graph | **Temporal bipartite graph** link prediction (tested honestly vs tabular) |
| Uncertainty | Point predictions | Poor abstention; over-confident under missing data | **Selective prediction / abstention**; risk–coverage; validated tiers |
| Communication | Generic reminders | Can be coercive; privacy risks | **Consent-gated, non-coercive, safety-validated** templates; never auto-sent |

## What the evidence in THIS project supports
From executed experiments (`experiments/summary.json`):
- **Patient-level forecasting with intervals** beats interval baselines (H1: MAE 3.48 vs 3.76) — modest but real.
- **Willingness-aware ranking** doubles first-choice success vs nearest-donor (H2: 0.205 vs 0.100).
- **Fair allocation** raises Jain's index 0.59→0.76 at small success cost (H4).
- **Selective prediction** cuts error (H5: selective accuracy 0.97 @80% coverage vs 0.91 full).
- **Temporal graph** gives only a **marginal** link-prediction gain over strong tabular features
  at this data scale (H3: PR-AUC 0.526 vs 0.523; temporal≈static). Reported honestly, not inflated.

## Honest boundary
No real thalassemia longitudinal patient–donor network dataset was available; the network,
patients, requests and responses are **synthetic** (clearly labelled). Only donor-return
(UCI) uses real data. Therefore the integration is demonstrated on a **realistic simulation**,
not validated on real clinical operations.
