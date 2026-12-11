# HemaLinkAI — Reproducibility

## Environment
- Python 3.11, CPU-only. Install research deps: `pip install -r requirements.txt`
  (backend extras: `pip install -r backend/requirements.txt`).
- Node ≥ 18 for the frontend (`frontend/`).

## One-command reproduction
```bash
python scripts/download_data.py      # fetch REAL UCI dataset (SSL verification ON)
python scripts/generate_data.py      # seeded synthetic simulation
python scripts/run_experiments.py    # M1–M5 + ablations + robustness + hypotheses
python scripts/generate_figures.py   # figures from results -> paper/figures/
```
Outputs: `experiments/<module>/*.csv`, `experiments/summary.json`, `experiments/summary.md`.

## Determinism
- Global seed via `hemalink.utils.set_seed`; `SynthConfig.seed` fixes the simulation.
- Chronological / grouped splits are deterministic; baselines are deterministic.
- Stochastic models (RF/XGB/torch) are averaged over ≥3 seeds (5 for UCI); std reported.
- Exact package versions pinned in `requirements.txt`; hardware recorded in `summary.json`.

## What is real vs synthetic (reproducible provenance)
- Real: `data/raw/transfusion.data` (UCI; `download_data.py` logs source + checksum).
- Synthetic: `data/synthetic/*.csv` + `generation_config.json` (full config + counts).

## Backend / frontend
```bash
python -m backend.app.seed          # build + seed SQLite demo DB
uvicorn backend.app.main:app        # API at :8000
cd frontend && npm install && npm run dev   # UI at :5173 (proxies /api -> :8000)
```

## Tests
```bash
python -m pytest tests/ -q          # safety + leakage + metric sanity checks
```

## Known nondeterminism
Torch CPU kernels and XGBoost threading can introduce tiny float differences; aggregate
metrics are stable to the reported precision.
