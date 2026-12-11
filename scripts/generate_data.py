"""Generate the synthetic simulation and verify the real UCI dataset is present.

Usage:
    python scripts/generate_data.py --patients 300 --donors 900 --seed 0
"""
import sys, pathlib, argparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from hemalink import config as C
from hemalink.data_generation import generate, SynthConfig
from hemalink.datasets import load_uci_donor


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--patients", type=int, default=300)
    ap.add_argument("--donors", type=int, default=900)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    C.ensure_dirs()

    # Real data check (do not fabricate; just report).
    try:
        uci = load_uci_donor()
        print(f"REAL UCI donor dataset: {uci.shape[0]} rows, target rate "
              f"{uci['donated'].mean():.3f}")
    except FileNotFoundError:
        print("WARNING: UCI dataset missing at data/raw/transfusion.data "
              "(run scripts/download_data.py).")

    cfg = SynthConfig(n_patients=args.patients, n_donors=args.donors, seed=args.seed)
    bundle = generate(cfg, save=True)
    print("SYNTHETIC data written to data/synthetic/:")
    for k in ["patients", "donors", "transfusions", "requests", "responses",
              "forecasting", "graph_edges"]:
        print(f"  {k:14s} {len(bundle[k]):>8d} rows")
    print(f"  response rate  {bundle['responses']['responded'].mean():.3f}")


if __name__ == "__main__":
    main()
