"""Paths, constants, and clinical simulation assumptions (all documented)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
EXPERIMENTS_DIR = ROOT / "experiments"
FIGURES_DIR = ROOT / "paper" / "figures"
TABLES_DIR = ROOT / "paper" / "tables"
RESULTS_DIRS = {
    "forecasting": EXPERIMENTS_DIR / "forecasting",
    "donor_prediction": EXPERIMENTS_DIR / "donor_prediction",
    "graph_learning": EXPERIMENTS_DIR / "graph_learning",
    "matching": EXPERIMENTS_DIR / "matching",
    "uncertainty": EXPERIMENTS_DIR / "uncertainty",
    "ablations": EXPERIMENTS_DIR / "ablations",
    "robustness": EXPERIMENTS_DIR / "robustness",
}

# -----------------------------------------------------------------------------
# CLINICAL SIMULATION ASSUMPTIONS (synthetic data ONLY).
# These are plausibility assumptions for simulation, grounded in the general
# clinical picture of transfusion-dependent thalassemia (regular RBC transfusions,
# typically every ~2-5 weeks, individualised by the clinical team). They are NOT
# treatment guidance and the system NEVER prescribes transfusion timing.
# -----------------------------------------------------------------------------
TRANSFUSION_INTERVAL_DAYS = {"mean": 24.0, "sd": 5.0, "min": 14, "max": 42}
HB_PRE_TRANSFUSION = {"mean": 9.0, "sd": 0.8}   # g/dL, plausible pre-transfusion range
HB_POST_TRANSFUSION = {"mean": 12.5, "sd": 0.7}

# Donor eligibility spacing (whole-blood): commonly ~90 days (3 months) between
# donations. Used as a HARD constraint in matching (never overridden by ML).
DONOR_MIN_DAYS_BETWEEN_DONATIONS = 90

REGIONS = ["North", "South", "East", "West", "Central"]

SEED_DEFAULT = 0


def ensure_dirs():
    for d in [RAW_DIR, PROCESSED_DIR, SYNTHETIC_DIR, FIGURES_DIR, TABLES_DIR,
              *RESULTS_DIRS.values()]:
        d.mkdir(parents=True, exist_ok=True)
