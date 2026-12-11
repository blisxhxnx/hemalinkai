"""ML services wrapping the hemalink library. Models are fit once at startup from the
SYNTHETIC data. All predictions are decision-support; none authorise medical actions.
"""
from __future__ import annotations

import sys
import pathlib
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from hemalink import datasets, forecasting, matching          # noqa: E402
from hemalink.compat import rbc_compatible                    # noqa: E402
from hemalink.config import DONOR_MIN_DAYS_BETWEEN_DONATIONS   # noqa: E402
from hemalink.data_generation.generator import haversine_km    # noqa: E402
from hemalink.donor_prediction import SYN_FEATURES            # noqa: E402
from hemalink.uncertainty import ConformalRegressor           # noqa: E402

MODEL_VERSION = "0.1.0"


class Services:
    """Holds cached data + fitted models for the API."""

    def __init__(self):
        self.ready = False
        self.err = None

    def load(self):
        try:
            self.patients = datasets.load_synthetic("patients").set_index("patient_id")
            self.donors = datasets.load_synthetic("donors").set_index("donor_id")
            self.transfusions = datasets.load_synthetic("transfusions")
            self.responses = datasets.load_synthetic("responses")
            self.forecast_df = datasets.load_synthetic("forecasting")
            # forecasting model + conformal half-width
            self.fc_model, self.fc_hw = forecasting.fit_best(self.forecast_df, seed=0)
            # conformal tiers from validation residuals
            tr, va, te = forecasting.chrono_split(self.forecast_df)
            vp = self.fc_model.predict(va[forecasting.FEATURES])
            self.conf = ConformalRegressor(alpha=0.1).calibrate(
                va[forecasting.TARGET].to_numpy(float), vp)
            # donor willingness model (calibrated logistic)
            from sklearn.linear_model import LogisticRegression
            from sklearn.preprocessing import StandardScaler
            from sklearn.pipeline import Pipeline
            self.will = Pipeline([("sc", StandardScaler()),
                                  ("lr", LogisticRegression(max_iter=1000, class_weight="balanced"))])
            self.will.fit(tr_X := self.responses.iloc[:int(0.6 * len(self.responses))][SYN_FEATURES]
                          .to_numpy(float),
                          self.responses.iloc[:int(0.6 * len(self.responses))]["responded"].to_numpy(int))
            self.ready = True
        except Exception as e:  # noqa: BLE001
            self.err = f"{type(e).__name__}: {e}"
            self.ready = False
        return self

    # ---------------------------------------------------------------- forecast
    def forecast_patient(self, patient_id: str) -> dict:
        sub = (self.transfusions[self.transfusions.patient_id == patient_id]
               .sort_values("date"))
        dates = [date.fromisoformat(d) for d in sub["date"]]
        if len(dates) < 2:
            return {"available": False, "reason": "insufficient_history",
                    "tier": "insufficient", "n_events": len(dates)}
        intervals = np.array([(dates[i] - dates[i - 1]).days for i in range(1, len(dates))], float)
        feat = {"n_past_intervals": len(intervals), "last_interval": intervals[-1],
                "mean_interval": intervals.mean(), "median_interval": float(np.median(intervals)),
                "std_interval": float(intervals.std()) if len(intervals) > 1 else 0.0,
                "min_interval": intervals.min(), "max_interval": intervals.max(),
                "recent3_mean": intervals[-3:].mean(),
                "trend": float(intervals[-1] - intervals[0]) if len(intervals) > 1 else 0.0}
        X = pd.DataFrame([feat])[forecasting.FEATURES]
        pred = float(self.fc_model.predict(X)[0])
        lo, hi = pred - self.fc_hw, pred + self.fc_hw
        # per-point uncertainty = tree spread -> tier
        spread = float(np.std([t.predict(X.to_numpy())[0] for t in self.fc_model.estimators_]))
        tier = self.conf.tier(scale=None)  # global tier; refine with spread quantiles
        tier = ("high" if spread < np.quantile(intervals, 0.3) else
                "moderate" if spread < np.quantile(intervals, 0.7) else "insufficient")
        last = dates[-1]
        return {"available": True, "n_events": len(dates),
                "predicted_days_to_next": round(pred, 1),
                "window_low_days": round(max(0, lo), 1), "window_high_days": round(hi, 1),
                "expected_date": (last + timedelta(days=int(round(pred)))).isoformat(),
                "uncertainty_days": round(spread, 2), "tier": tier,
                "model_version": MODEL_VERSION,
                "disclaimer": "Decision support only; clinical team determines transfusion timing."}

    # --------------------------------------------------------------- recommend
    def recommend(self, patient_id: str, as_of: str | None = None, top_k: int = 10) -> dict:
        if patient_id not in self.patients.index:
            return {"error": "unknown_patient"}
        p = self.patients.loc[patient_id]
        today = date.fromisoformat(as_of) if as_of else date.today()
        cands = []
        for did, d in self.donors.iterrows():
            # HARD constraints first (safety): ABO/Rh, opt-in, consent, spacing.
            if not rbc_compatible(p.blood_group, d.blood_group):
                continue
            if not bool(d.opt_in) or not bool(d.consent):
                continue
            last_don = d.last_donation
            recency = 365
            eligible = True
            if isinstance(last_don, str):
                ld = date.fromisoformat(last_don)
                recency = max(0, (today - ld).days)
                eligible = recency >= DONOR_MIN_DAYS_BETWEEN_DONATIONS
            if not eligible:
                continue  # spacing is a HARD constraint, never overridden
            dist = haversine_km((p.lat, p.lon), (d.lat, d.lon))
            feat = np.array([[dist, recency, min(recency / DONOR_MIN_DAYS_BETWEEN_DONATIONS, 3.0),
                              d.n_prior_donations, 0, 0, 0.0, 1]], float)
            pr = float(self.will.predict_proba(feat)[0, 1])
            cands.append({"donor_id": did, "blood_group": d.blood_group,
                          "distance_km": round(dist, 1), "days_since_last_donation": recency,
                          "predicted_response": round(pr, 3),
                          "compat_ok": True, "region": d.region})
        cands.sort(key=lambda c: (-c["predicted_response"], c["distance_km"]))
        # uncertainty tier per candidate (distance from 0.5 as confidence proxy)
        for c in cands:
            conf = abs(c["predicted_response"] - 0.5)
            c["tier"] = "high" if conf > 0.3 else "moderate" if conf > 0.15 else "insufficient"
        for rank, c in enumerate(cands[:top_k], 1):
            c["rank"] = rank
            c["explanation"] = _explain(c)
        return {"patient_id": patient_id, "blood_group": p.blood_group,
                "n_feasible": len(cands), "candidates": cands[:top_k],
                "note": "ABO/Rh + consent + spacing are HARD filters. Final compatibility "
                        "(antibody screen/crossmatch) and approval require transfusion-medicine staff."}

    # ---------------------------------------------------------------- allocate
    def fair_allocation_summary(self) -> dict:
        bundle = {"responses": self.responses,
                  "patients": self.patients.reset_index(),
                  "donors": self.donors.reset_index()}
        probs = matching.probs_from_responses(bundle)
        out = {}
        for s in ["greedy_nearest", "hungarian_eff", "hungarian_fair"]:
            out[s] = matching.simulate(bundle, probs, strategy=s)
        return out


def _explain(c: dict) -> list[str]:
    bits = [f"ABO/Rh compatible ({c['blood_group']})",
            f"{c['distance_km']} km away",
            f"{c['days_since_last_donation']} days since last donation (eligible spacing)",
            f"predicted response probability {c['predicted_response']:.2f} ({c['tier']} confidence)"]
    return bits


SERVICES = Services()
