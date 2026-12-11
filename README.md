# HemaLinkAI

**An Uncertainty-Aware, Temporal Graph and Fair-Allocation Framework for Donor Mobilization
in Transfusion-Dependent Thalassemia Care.**

> ⚠️ **Research prototype.** Decision support only. HemaLinkAI **never** authorises
> transfusion, approves a blood unit, or determines medical eligibility. Results are from a
> **synthetic simulation** plus the **real UCI** donor-return benchmark — **not** clinically
> validated. See [`research/ethics.md`](research/ethics.md) and
> [`research/limitations.md`](research/limitations.md).

## What it does
1. **Forecasts** a patient's next transfusion window with calibrated uncertainty + confidence tiers.
2. **Predicts donor willingness** (calibrated), benchmarked on real UCI data.
3. Models the evolving **patient–donor temporal graph** (link prediction / ranking).
4. **Allocates** compatible, consenting, eligible donors with a **fairness** objective.
5. Quantifies **uncertainty** and **abstains** on low-confidence cases.
6. **Explains** recommendations (permutation + occlusion).
7. Drafts **consent-gated, non-coercive** donor messages — never auto-sent.

Safety (compatibility, consent, 90-day spacing, no future leakage, no false certainty) is
enforced in code and covered by tests in [`tests/`](tests/).

## Results (executed — see [`research/evaluation_results.md`](research/evaluation_results.md))
| Hypothesis | Outcome |
|---|---|
| H1 forecasting > baselines | ✅ MAE 3.48 vs 3.76 (modest) |
| H2 willingness > nearest | ✅ success 0.205 vs 0.100 |
| H3 temporal graph > non-graph | ➖ marginal (0.526 vs 0.523) — reported honestly |
| H4 fair allocation | ✅ Jain 0.76 vs 0.59 |
| H5 selective prediction | ✅ 0.97 vs 0.91 acc @80% coverage |
| H6 robust @30% missing | ✅ MAE 3.57 vs baseline 4.01 |

## Quick start
```bash
pip install -r requirements.txt
python scripts/download_data.py      # REAL UCI dataset
python scripts/generate_data.py      # seeded synthetic simulation
python scripts/run_experiments.py    # M1–M5 + ablations + robustness
python scripts/generate_figures.py   # figures -> paper/figures/
python -m pytest tests/ -q           # safety + leakage tests

# Backend + frontend
pip install -r backend/requirements.txt
python -m backend.app.seed           # demo SQLite DB
uvicorn backend.app.main:app         # API :8000
cd frontend && npm install && npm run dev   # UI :5173
```
Demo logins (synthetic): `admin/admin123`, `clinician/clinic123`.

Docker: `cd deployment && cp .env.example .env && docker compose up --build`
(frontend :8080, backend :8000).

## Repository layout
```
hemalink/     research library (compat, generator, forecasting, donor, graph, matching,
              uncertainty, explainability)
backend/      FastAPI + SQLAlchemy service (auth, endpoints, services, safe communication)
frontend/     React + TS + Vite + Tailwind + Recharts dashboard
scripts/      download_data / generate_data / run_experiments / generate_figures
experiments/  executed results (CSV + summary.json/md)
research/      literature review, gap, novelty, dataset audit, protocol, results,
              ablation, robustness, explainability, ethics, limitations, reproducibility
paper/         LaTeX manuscript + references.bib + figures
tests/         safety-critical tests
deployment/    Dockerfiles, docker-compose, nginx
```

## Data integrity
Real (UCI) and synthetic data are **never merged**; every synthetic row is labelled.
Only [`data/raw/transfusion.data`](data/raw) is real. See
[`research/dataset_audit.md`](research/dataset_audit.md). Reproduce:
[`research/reproducibility.md`](research/reproducibility.md).

## License
Research/educational use. Real dataset under UCI ML Repository terms.
