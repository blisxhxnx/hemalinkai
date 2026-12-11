"""Module 4 - compatibility-aware, fair, constrained donor allocation.

Simulates weekly allocation rounds over the held-out test period. Multiple patient
requests compete for a shared donor pool. We solve each round as an assignment problem
(scipy linear_sum_assignment) maximising a utility that trades off predicted response,
distance, and (optionally) a fairness penalty on over-used donors.

HARD CONSTRAINTS (never traded off, Part 9/10):
  - ABO/Rh compatibility (hemalink.compat.rbc_compatible).
  - Donor eligibility spacing (>= DONOR_MIN_DAYS_BETWEEN_DONATIONS since last donation).
  - Donor consent / opt-in.
  - One donor assigned to at most one request per round.
These are feasibility masks, not objective weights. The optimiser only ranks FEASIBLE
pairs; final approval remains with transfusion-medicine staff.

Strategies compared:
  greedy_nearest   - ignore willingness; pick nearest feasible donor (rule-based baseline).
  prob_greedy      - pick highest predicted response probability (no joint allocation).
  hungarian_eff    - joint assignment maximising utility, NO fairness penalty.
  hungarian_fair   - joint assignment WITH fairness penalty on donor over-use.
"""
from __future__ import annotations

from datetime import date, timedelta
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

from . import config as C
from .compat import rbc_compatible
from .utils import jains_fairness_index

BIG = 1e6


def _weekly_rounds(responses):
    r = responses.copy()
    r["d"] = pd.to_datetime(r["date"])
    r["week"] = r["d"].dt.to_period("W").astype(str)
    return r


def simulate(bundle, probs_by_edge, strategy="hungarian_fair",
             w_prob=1.0, w_dist=0.004, w_fair=0.5, test_period=True):
    """Run the allocation simulation. `probs_by_edge` maps (request_id,donor_id)->p_response.

    Returns a metrics dict. Uses ground-truth `responded` to score realised success.
    """
    responses = bundle["responses"]
    patients = bundle["patients"].set_index("patient_id")
    donors = bundle["donors"].set_index("donor_id")
    r = _weekly_rounds(responses)
    if test_period:  # evaluate on the last 20% of time (same spirit as other modules)
        cutoff = r["d"].quantile(0.8)
        r = r[r["d"] >= cutoff]

    donor_last_used: dict = {}      # donor_id -> date of last realised donation
    donor_usage: dict = {}          # donor_id -> times used
    assignments = []

    for week, rg in r.groupby("week"):
        req_ids = rg["request_id"].unique().tolist()
        donor_ids = rg["donor_id"].unique().tolist()
        if not req_ids or not donor_ids:
            continue
        ri = {q: i for i, q in enumerate(req_ids)}
        di = {d: j for j, d in enumerate(donor_ids)}
        day = rg["d"].min().date()
        cost = np.full((len(req_ids), len(donor_ids)), BIG, dtype=float)
        gt = {}  # (i,j)->responded, dist
        for row in rg.itertuples():
            pid = row.patient_id; did = row.donor_id; qid = row.request_id
            pg = patients.loc[pid, "blood_group"]; dg = donors.loc[did, "blood_group"]
            consent = bool(donors.loc[did, "consent"])
            last_used = donor_last_used.get(did)
            eligible = (last_used is None) or ((day - last_used).days >= C.DONOR_MIN_DAYS_BETWEEN_DONATIONS)
            feasible = rbc_compatible(pg, dg) and consent and eligible
            i, j = ri[qid], di[did]
            if not feasible:
                continue
            p = float(probs_by_edge.get((qid, did), 0.0))
            dist = float(row.distance_km)
            usage = donor_usage.get(did, 0)
            if strategy == "greedy_nearest":
                util = -w_dist * dist
            elif strategy == "prob_greedy":
                util = w_prob * p
            elif strategy == "hungarian_eff":
                util = w_prob * p - w_dist * dist
            elif strategy == "hungarian_fair":
                util = w_prob * p - w_dist * dist - w_fair * np.log1p(usage)
            else:
                raise ValueError(strategy)
            cost[i, j] = -util  # minimise negative utility
            gt[(i, j)] = (int(row.responded), dist, did, p)

        if strategy in ("greedy_nearest", "prob_greedy"):
            # independent greedy per request, but still respect one-donor-per-round
            used = set()
            for i, qid in enumerate(req_ids):
                feas = [(j, cost[i, j]) for j in range(len(donor_ids))
                        if cost[i, j] < BIG and j not in used]
                if not feas:
                    continue
                j = min(feas, key=lambda x: x[1])[0]
                used.add(j); _record(assignments, gt, i, j, day, donor_last_used,
                                     donor_usage, donor_ids)
        else:
            rows_i, cols_j = linear_sum_assignment(cost)
            for i, j in zip(rows_i, cols_j):
                if cost[i, j] >= BIG:
                    continue
                _record(assignments, gt, i, j, day, donor_last_used, donor_usage, donor_ids)

    return _metrics(assignments, r, strategy)


def _record(assignments, gt, i, j, day, donor_last_used, donor_usage, donor_ids):
    if (i, j) not in gt:
        return
    responded, dist, did, p = gt[(i, j)]
    assignments.append({"did": did, "responded": responded, "dist": dist, "p": p})
    donor_usage[did] = donor_usage.get(did, 0) + 1
    if responded:  # realised donation resets the spacing clock
        donor_last_used[did] = day


def _metrics(assignments, r, strategy):
    n_requests = r["request_id"].nunique()
    if not assignments:
        return {"strategy": strategy, "n_requests": int(n_requests), "n_assigned": 0,
                "match_rate": 0.0, "success_rate": 0.0}
    a = pd.DataFrame(assignments)
    usage = a["did"].value_counts().to_numpy()
    return {
        "strategy": strategy,
        "n_requests": int(n_requests),
        "n_assigned": int(len(a)),
        "match_rate": float(len(a) / max(1, n_requests)),
        "success_rate": float(a["responded"].mean()),      # chosen donor actually responded
        "unique_donors": int(a["did"].nunique()),
        "donor_reuse_ratio": float(len(a) / a["did"].nunique()),
        "jain_fairness": jains_fairness_index(usage),
        "top5pct_load_share": float(np.sort(usage)[::-1][:max(1, len(usage) // 20)].sum() / usage.sum()),
        "avg_distance_km": float(a["dist"].mean()),
        "mean_pred_p": float(a["p"].mean()),
    }


def probs_from_responses(bundle, model=None, features=None):
    """Produce (request_id,donor_id)->p. If a model is given, predict; else use a
    simple logistic fit on training-period edges (so matching has a real willingness
    estimate rather than ground truth)."""
    from .donor_prediction import SYN_FEATURES, _chrono_split, _fit_predict
    responses = bundle["responses"]
    tr, va, te = _chrono_split(responses)
    _, _ = (None, None)
    # fit calibrated model on train period
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline
    clf = Pipeline([("sc", StandardScaler()),
                    ("lr", LogisticRegression(max_iter=1000, class_weight="balanced"))])
    clf.fit(tr[SYN_FEATURES].to_numpy(float), tr["responded"].to_numpy(int))
    prob = clf.predict_proba(responses[SYN_FEATURES].to_numpy(float))[:, 1]
    return {(row.request_id, row.donor_id): float(prob[i])
            for i, row in enumerate(responses.itertuples())}
