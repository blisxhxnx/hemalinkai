"""Dataset loaders: REAL UCI donor data and the SYNTHETIC simulation bundle."""
from __future__ import annotations

from pathlib import Path
import pandas as pd

from . import config as C


UCI_COLUMNS = {
    "Recency (months)": "recency_months",
    "Frequency (times)": "frequency",
    "Monetary (c.c. blood)": "monetary_cc",
    "Time (months)": "time_months",
    "whether he/she donated blood in March 2007": "donated",
}


def load_uci_donor(path: Path | None = None) -> pd.DataFrame:
    """REAL UCI Blood Transfusion Service Center dataset (donor return in a window).

    NOT thalassemia and NOT a donor-availability system; used strictly as a real
    benchmark for donor-return prediction (Module 2). 748 donors, 4 features + label.
    """
    path = Path(path or C.RAW_DIR / "transfusion.data")
    df = pd.read_csv(path).rename(columns=UCI_COLUMNS)
    # Engineered, leakage-free features used in the literature for this dataset.
    df["avg_months_between"] = df["time_months"] / df["frequency"].clip(lower=1)
    df["source"] = "real_uci"
    return df


def load_synthetic(name: str) -> pd.DataFrame:
    p = C.SYNTHETIC_DIR / f"{name}.csv"
    if not p.exists():
        raise FileNotFoundError(f"{p} missing. Run scripts/generate_data.py first.")
    return pd.read_csv(p)


def synthetic_available() -> bool:
    return (C.SYNTHETIC_DIR / "responses.csv").exists()
