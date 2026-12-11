# HemaLinkAI — Limitations

## Data
- **Synthetic patient/donor network.** Patients, donors, requests, responses, and the
  temporal graph are simulated. Results demonstrate method behaviour on a realistic
  simulation, **not** clinical validity.
- **Only UCI is real**, and it is donor-return RFM from one Taiwanese centre (~2007), not
  thalassemia and not a donor-availability signal. External validity is limited.
- The simulation's injected structure (fatigue, latent affinity, drift) reflects design
  assumptions; the willingness model partly recovers signal we inserted.

## Methods / results
- **H1 margin is modest** (~7.5% MAE over the best baseline); gains may shrink on real data.
- **H3 is marginal**: the temporal graph barely beats strong tabular features at this scale,
  and temporal ≈ static. We do not claim a graph advantage in general.
- **No formal significance testing** across seeds yet (synthetic-data caveat makes p-values
  of limited meaning); we report mean ± std.
- Conformal coverage is validated on synthetic exchangeable data; real temporal shift could
  break the exchangeability assumption.

## System
- SQLite + stdlib auth are **development-grade**; production needs Postgres, hardened auth,
  TLS, audit, rate-limiting.
- e-RaktKosh and SMS/notification channels are **mocks**; no live external integration.
- Explainability is association-based (permutation/occlusion), not causal.

## Compute
- CPU-only, small models; no large GNNs, no deep ensembles at scale, no hyperparameter sweep.

## Scope not claimed
Not clinically validated; not deployed; not a medical device; not a replacement for clinical
judgment or blood-bank protocols. See `ethics.md` and `novelty_statement.md`.
