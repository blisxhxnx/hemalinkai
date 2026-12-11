# HemaLinkAI — Progress

## Status: research core complete, runnable, tested. Not clinically validated.

### Done ✅
- **Research library** (`hemalink/`): compatibility, seeded synthetic generator (latent
  collaborative structure + realism), datasets (real UCI + synthetic), evaluation metrics,
  forecasting (+conformal), donor prediction (+calibration), bipartite temporal GraphSAGE,
  fair constrained matching, uncertainty/selective prediction, explainability.
- **Real data**: UCI Blood Transfusion downloaded (748 rows, prevalence 0.238).
- **Experiments executed** on full-scale data (300 patients / 900 donors): M1–M5, ablations,
  robustness, hypothesis summary → `experiments/summary.json` + `summary.md`.
  **5/6 hypotheses supported; H3 marginal (reported honestly).**
- **Figures** generated from real results → `paper/figures/` (6 figures).
- **Backend** (FastAPI + SQLAlchemy + SQLite): auth, patients/donors/requests,
  forecast/recommendations/analytics/communication/integrations. Verified end-to-end
  (ml_ready, 430 compatible candidates, 0 incompatible, fairness, safe messages).
- **Frontend** (React/TS/Vite/Tailwind/Recharts): Login, Overview, Patients, Patient detail,
  Matching, Analytics, Donors. **`npm run build` passes** (dist/ produced).
- **Tests**: 13 passing — blood-group compatibility, consent, non-coercion, chronological
  no-leakage, end-to-end recommendation safety.
- **Research docs**: literature review (verified anchors), gap, novelty, dataset audit,
  protocol, evaluation results, ablation, robustness, explainability, ethics, limitations,
  reproducibility, initial report.
- **Manuscript**: `paper/manuscript.tex` + `references.bib` (no fabricated DOIs).
- **Deployment**: Dockerfiles (backend/frontend), docker-compose, nginx, .env.example.

### Honest limitations (see research/limitations.md)
- Patient/donor network is **synthetic**; only donor-return (UCI) is real.
- H1 margin modest; **H3 graph gain marginal** at this scale (temporal ≈ static ≈ tabular).
- Dev-grade auth/DB; e-RaktKosh + messaging are **mocks**; no live integrations.
- No formal significance testing; no clinical validation or deployment.

### Not done / future work
- Real clinical dataset partnership + ethics-board approval (prerequisite for any validation).
- Live e-RaktKosh API + consented messaging channel (currently mock).
- Larger GNNs / hyperparameter sweeps (CPU-limited here); significance testing.
- Production hardening (Postgres, TLS, RBAC, audit, rate-limiting).
