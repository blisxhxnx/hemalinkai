"""Download the REAL UCI Blood Transfusion Service Center dataset (donor return).

Only this small, openly-licensed real dataset is fetched. Everything else is the
clearly-labelled synthetic simulation (scripts/generate_data.py).

Usage: python scripts/download_data.py
"""
import sys, pathlib, urllib.request, hashlib, json, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from hemalink import config as C

URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/blood-transfusion/transfusion.data"


def main():
    C.ensure_dirs()
    out = C.RAW_DIR / "transfusion.data"
    # SSL verification stays ON (default). No certificate checks are disabled.
    req = urllib.request.Request(URL, headers={"User-Agent": "research-client"})
    data = urllib.request.urlopen(req, timeout=60).read()
    out.write_bytes(data)
    import pandas as pd
    shape = pd.read_csv(out).shape
    sha256 = hashlib.sha256(data).hexdigest()
    provenance = {
        "dataset": "UCI Blood Transfusion Service Center",
        "source_url": URL,
        "downloaded_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "bytes": len(data), "shape": list(shape), "sha256": sha256,
        "origin": "Yeh et al., Expert Systems with Applications 2009; DOI 10.1016/j.eswa.2008.07.018",
        "is_real_data": True, "note": "Donor-return RFM benchmark only; not thalassemia.",
    }
    (C.RAW_DIR / "provenance.json").write_text(json.dumps(provenance, indent=2))
    print(f"Downloaded {len(data)} bytes -> {out}")
    print("shape:", shape, "sha256:", sha256[:16] + "...")
    print("provenance ->", C.RAW_DIR / "provenance.json")


if __name__ == "__main__":
    main()
