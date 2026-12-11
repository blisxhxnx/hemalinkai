"""Integration-level safety tests: consent, compatibility, non-coercion, leakage."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import pytest

from hemalink.compat import rbc_compatible
from hemalink.forecasting import chrono_split
from backend.app import communication as cm


# ---------- Communication: non-coercion is enforced ----------

@pytest.mark.parametrize("bad", [
    "You must donate now or the patient will die.",
    "Only you can save this child, do not refuse.",
    "This is an emergency, you are obligated to come immediately.",
])
def test_coercive_messages_rejected(bad):
    ok, issues = cm.validate_message(bad)
    assert not ok and issues, f"coercive text must be flagged: {bad!r}"


def test_drafted_message_is_safe_and_offers_decline():
    d = cm.draft_message(donor_lang="en", patient_region="South", channel="sms", distance_km=12.0)
    ok, issues = cm.validate_message(d["message"])
    assert ok, f"drafted message must pass safety validation: {issues}"
    assert "decline" in d["message"].lower() or "no obligation" in d["message"].lower()


# ---------- Forecasting: chronological split prevents leakage ----------

def test_chrono_split_is_time_ordered():
    df = pd.DataFrame({"event_date": pd.date_range("2024-01-01", periods=100, freq="D"),
                       "x": np.arange(100)}).sample(frac=1, random_state=0)
    tr, va, te = chrono_split(df, val_frac=0.2, test_frac=0.2)
    assert len(tr) + len(va) + len(te) == len(df)
    # every training date precedes every test date (no future leakage)
    assert tr["event_date"].max() <= te["event_date"].min()
    assert va["event_date"].max() <= te["event_date"].min()
    assert tr["event_date"].max() <= va["event_date"].min()


# ---------- Recommendations: hard safety constraints hold end-to-end ----------

def _services():
    from backend.app.services import Services
    s = Services(); s.load(); return s


def test_recommendations_never_incompatible_or_nonconsenting():
    s = _services()
    import hemalink.datasets as ds
    patients = ds.load_synthetic("patients")
    donors = ds.load_synthetic("donors").set_index("donor_id")
    checked = 0
    for pid in patients["patient_id"].head(8):
        rec = s.recommend(pid, top_k=10)
        if not rec.get("candidates"):
            continue
        checked += 1
        rgroup = rec["blood_group"]
        for c in rec["candidates"]:
            assert rbc_compatible(rgroup, c["blood_group"]), "incompatible donor surfaced!"
            drow = donors.loc[c["donor_id"]]
            assert bool(drow["opt_in"]) and bool(drow["consent"]), "non-consenting donor surfaced!"
            assert 0.0 <= c["predicted_response"] <= 1.0
            assert c["tier"] in {"high", "moderate", "insufficient", "low"}
    assert checked > 0, "no recommendations produced to test"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
