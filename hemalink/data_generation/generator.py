"""Synthetic longitudinal patient-donor simulation for HemaLinkAI.

EVERYTHING produced here is SYNTHETIC and labelled as such. It supplements (never
silently replaces) the real UCI donor dataset. The generator is event-driven and
seed-controlled, and it deliberately injects missingness, noise, donor fatigue,
seasonality, non-response, and rare-blood-group scarcity so the task is not trivially
easy (Part 4). Clinical assumptions live in hemalink/config.py and are plausibility
assumptions, not treatment guidance.

Outputs (written to data/synthetic/ by `generate(..., save=True)`):
  patients.csv, donors.csv, blood_banks.csv, events.csv,
  forecasting_dataset.csv, donor_response_dataset.csv,
  graph_nodes.csv, graph_edges.csv, generation_config.json
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, timedelta
from math import radians, sin, cos, asin, sqrt

import numpy as np
import pandas as pd

from .. import config as C
from ..compat import (BLOOD_GROUPS, normalized_group_freq, split_group,
                      rbc_compatible, compatible_donor_groups)


@dataclass
class SynthConfig:
    n_patients: int = 300
    n_donors: int = 900
    n_blood_banks: int = 12
    horizon_days: int = 730          # ~2 years of history
    start: str = "2023-01-01"
    seed: int = 0
    missing_hb_rate: float = 0.25    # fraction of transfusions with missing Hb
    max_candidates_per_request: int = 12
    # willingness model coefficients (logit space) -- latent ground truth to be learned
    w_bias: float = 1.3
    w_recency: float = 0.8           # more rested donor -> more likely
    w_frequency: float = 0.4         # historically frequent -> more likely
    w_distance_km: float = -0.008    # farther -> less likely (per km)
    w_fatigue: float = -0.45         # many requests in last 30 days -> less likely
    w_season: float = 0.35           # seasonal swing amplitude
    w_prev_accept: float = 0.8       # previously accepted -> more likely
    fatigue_window_days: int = 30
    # Latent collaborative structure (NOT exposed as an edge feature): each patient and
    # donor has a latent factor; response probability rises with their affinity. This is
    # the network/homophily signal that graph models may recover and tabular models cannot.
    latent_dim: int = 3
    w_affinity: float = 0.9
    latent_drift: float = 0.15       # slow donor-preference drift -> rewards RECENT history


# ----------------------------------------------------------------- geo helpers
# Synthetic region centres (approx India macro-regions) -- SYNTHETIC coordinates only.
_REGION_CENTRE = {
    "North": (28.6, 77.2), "South": (12.97, 77.6), "East": (22.57, 88.36),
    "West": (19.07, 72.88), "Central": (23.26, 77.41),
}


def _rand_coord(rng, region):
    lat0, lon0 = _REGION_CENTRE[region]
    return (lat0 + rng.normal(0, 1.1), lon0 + rng.normal(0, 1.1))


def haversine_km(a, b):
    (lat1, lon1), (lat2, lon2) = a, b
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(h))


def _season_factor(d: date, amp: float) -> float:
    # peak donations in winter; trough in summer (northern-hemisphere-ish). Synthetic.
    doy = d.timetuple().tm_yday
    return amp * np.cos(2 * np.pi * (doy - 15) / 365.0)


# ----------------------------------------------------------------- generation
def generate(cfg: SynthConfig | None = None, save: bool = False):
    cfg = cfg or SynthConfig()
    rng = np.random.default_rng(cfg.seed)
    start = date.fromisoformat(cfg.start)
    gfreq = normalized_group_freq()
    groups = list(gfreq.keys())
    probs = np.array([gfreq[g] for g in groups])

    # ---- blood banks ----
    banks = []
    for i in range(cfg.n_blood_banks):
        region = rng.choice(C.REGIONS)
        lat, lon = _rand_coord(rng, region)
        banks.append({"bank_id": f"BB{i:03d}", "region": region,
                      "lat": round(lat, 4), "lon": round(lon, 4)})
    banks_df = pd.DataFrame(banks)

    # ---- latent factors (collaborative structure; not observable as features) ----
    patient_latent: dict = {}
    donor_latent: dict = {}

    # ---- patients ----
    patients, transfusions = [], []
    age_groups = ["0-12", "13-18", "19-30", "31-45"]
    for i in range(cfg.n_patients):
        bg = rng.choice(groups, p=probs)
        abo, rh = split_group(bg)
        region = rng.choice(C.REGIONS)
        lat, lon = _rand_coord(rng, region)
        bank = banks_df[banks_df.region == region]["bank_id"]
        pref_bank = (rng.choice(bank.tolist()) if len(bank)
                     else rng.choice(banks_df["bank_id"].tolist()))
        # patient-specific interval mean/sd (heterogeneous)
        pmean = np.clip(rng.normal(C.TRANSFUSION_INTERVAL_DAYS["mean"], 4),
                        C.TRANSFUSION_INTERVAL_DAYS["min"], C.TRANSFUSION_INTERVAL_DAYS["max"])
        psd = abs(rng.normal(C.TRANSFUSION_INTERVAL_DAYS["sd"], 1.2)) + 1.0
        pid = f"P{i:04d}"
        patient_latent[pid] = rng.normal(0, 1, cfg.latent_dim)
        patients.append({"patient_id": pid, "age_group": rng.choice(age_groups),
                         "blood_group": bg, "abo": abo, "rh": rh, "region": region,
                         "lat": round(lat, 4), "lon": round(lon, 4),
                         "preferred_bank": pref_bank,
                         "interval_mean_days": round(float(pmean), 2),
                         "interval_sd_days": round(float(psd), 2), "synthetic": True})
        # transfusion event series
        t = start + timedelta(days=int(rng.integers(0, 20)))
        trend = rng.normal(0, 0.02)  # slow drift in interval
        k = 0
        while t < start + timedelta(days=cfg.horizon_days):
            hb_pre = rng.normal(C.HB_PRE_TRANSFUSION["mean"], C.HB_PRE_TRANSFUSION["sd"])
            hb_pre = None if rng.random() < cfg.missing_hb_rate else round(float(hb_pre), 1)
            transfusions.append({"patient_id": pid, "date": t.isoformat(),
                                 "seq": k, "hb_pre": hb_pre, "synthetic": True})
            interval = rng.normal(pmean * (1 + trend * k), psd)
            # occasional abrupt interval change (clinical event) -- scenario 10
            if rng.random() < 0.05:
                interval *= rng.uniform(0.5, 1.6)
            interval = float(np.clip(interval, 7, 70))
            t = t + timedelta(days=int(round(interval)))
            k += 1
    patients_df = pd.DataFrame(patients)
    trans_df = pd.DataFrame(transfusions)

    # ---- donors ----
    donors = []
    donation_events = []
    for i in range(cfg.n_donors):
        bg = rng.choice(groups, p=probs)
        abo, rh = split_group(bg)
        region = rng.choice(C.REGIONS)
        lat, lon = _rand_coord(rng, region)
        opt_in = rng.random() < 0.8
        consent = opt_in and (rng.random() < 0.95)
        base_freq = rng.gamma(2.0, 1.0)        # latent willingness/frequency trait
        did = f"D{i:05d}"
        donor_latent[did] = rng.normal(0, 1, cfg.latent_dim)
        # donation history over horizon (respecting ~90-day spacing)
        last = start - timedelta(days=int(rng.integers(0, 180)))
        hist = []
        tt = start + timedelta(days=int(rng.integers(0, 120)))
        while tt < start + timedelta(days=cfg.horizon_days) and rng.random() < 0.9:
            if (tt - last).days >= C.DONOR_MIN_DAYS_BETWEEN_DONATIONS:
                donation_events.append({"donor_id": did, "date": tt.isoformat(),
                                        "synthetic": True})
                hist.append(tt); last = tt
            gap = int(abs(rng.normal(120 + 40 / (base_freq + 0.5), 40))) + C.DONOR_MIN_DAYS_BETWEEN_DONATIONS
            tt = tt + timedelta(days=gap)
        donors.append({"donor_id": did, "blood_group": bg, "abo": abo, "rh": rh,
                       "region": region, "lat": round(lat, 4), "lon": round(lon, 4),
                       "opt_in": opt_in, "consent": consent,
                       "latent_willingness": round(float(base_freq), 3),
                       "n_prior_donations": len(hist),
                       "last_donation": (hist[-1].isoformat() if hist else None),
                       "lang": rng.choice(["en", "hi", "ta", "bn", "mr"]),
                       "contact_pref": rng.choice(["sms", "whatsapp", "email"]),
                       "synthetic": True})
    donors_df = pd.DataFrame(donors)
    donation_df = pd.DataFrame(donation_events)

    # ---- requests + donor responses (the temporal bipartite interactions) ----
    donor_coord = {r.donor_id: (r.lat, r.lon) for r in donors_df.itertuples()}
    # Causal baseline: a plausible donation shortly BEFORE the study window, so that
    # recency at any request date is non-negative and uses no future information.
    donor_last_donation = {r.donor_id: start - timedelta(days=int(rng.integers(20, 160)))
                           for r in donors_df.itertuples()}
    donor_request_dates: dict = {}   # donor -> list of recent request dates (for fatigue window)
    donor_prev_accept: dict = {}
    donor_region = {r.donor_id: r.region for r in donors_df.itertuples()}
    # (group, region) -> list of opted-in donor ids
    by_group_region: dict = {}
    for r in donors_df[donors_df.opt_in].itertuples():
        by_group_region.setdefault((r.blood_group, r.region), []).append(r.donor_id)
    by_group = {g: donors_df[(donors_df.blood_group == g) & (donors_df.opt_in)]["donor_id"].tolist()
                for g in BLOOD_GROUPS}

    responses = []  # per (request, donor) contact row -> label responded
    requests = []
    req_counter = 0
    # Sort transfusions chronologically -> each becomes a blood request.
    trans_sorted = trans_df.sort_values("date").reset_index(drop=True)
    pinfo = patients_df.set_index("patient_id")
    for row in trans_sorted.itertuples():
        pid = row.patient_id
        d = date.fromisoformat(row.date)
        p = pinfo.loc[pid]
        rid = f"R{req_counter:05d}"; req_counter += 1
        requests.append({"request_id": rid, "patient_id": pid, "date": d.isoformat(),
                         "blood_group": p.blood_group, "region": p.region,
                         "synthetic": True})
        # candidate donors: ABO/Rh-compatible, opted-in, PREFER same region (local
        # mobilisation), nearest first. Rare groups / remote regions -> fewer candidates.
        comp_groups = compatible_donor_groups(p.blood_group)
        local = [did for g in comp_groups for did in by_group_region.get((g, p.region), [])]
        if len(local) < cfg.max_candidates_per_request:
            extra = [did for g in comp_groups for did in by_group.get(g, [])
                     if donor_region[did] != p.region]
            rng.shuffle(extra)
            local = local + extra[: cfg.max_candidates_per_request - len(local)]
        # rank by distance, keep nearest K
        local = sorted(set(local), key=lambda x: haversine_km((p.lat, p.lon), donor_coord[x]))
        pool = local[: cfg.max_candidates_per_request]
        wmap = dict(zip(donors_df.donor_id, donors_df.latent_willingness))
        nprior = dict(zip(donors_df.donor_id, donors_df.n_prior_donations))
        for did in pool:
            dloc = donor_coord[did]
            dist = haversine_km((p.lat, p.lon), dloc)
            last_don = donor_last_donation.get(did)
            recency = max(0, (d - last_don).days if last_don else 365)
            rested = float(np.clip(recency / C.DONOR_MIN_DAYS_BETWEEN_DONATIONS, 0.0, 3.0))
            eligible_spacing = (last_don is None) or ((d - last_don).days >= C.DONOR_MIN_DAYS_BETWEEN_DONATIONS)
            freq = float(wmap[did])
            rq = donor_request_dates.get(did, [])
            recent_reqs = sum(1 for x in rq if (d - x).days <= cfg.fatigue_window_days)
            prev_acc = donor_prev_accept.get(did, 0)
            # latent collaborative affinity with slow donor-preference drift over time
            day_frac = (d - start).days / max(1, cfg.horizon_days)
            drift = cfg.latent_drift * np.sin(2 * np.pi * day_frac
                                               + hash(did) % 7)  # donor-specific phase
            d_vec = donor_latent[did] + drift
            affinity = float(np.dot(patient_latent[pid], d_vec)) / np.sqrt(cfg.latent_dim)
            logit = (cfg.w_bias + cfg.w_recency * (rested - 1.0)
                     + cfg.w_frequency * (freq - 1.5)
                     + cfg.w_distance_km * dist
                     + cfg.w_fatigue * recent_reqs
                     + cfg.w_prev_accept * prev_acc
                     + cfg.w_affinity * affinity
                     + _season_factor(d, cfg.w_season))
            p_resp = 1.0 / (1.0 + np.exp(-logit))
            # temporary unavailability shock (scenario 2)
            if rng.random() < 0.05:
                p_resp *= 0.1
            responded = int(rng.random() < p_resp)
            responses.append({
                "request_id": rid, "donor_id": did, "patient_id": pid,
                "date": d.isoformat(), "distance_km": round(dist, 2),
                "days_since_last_donation": recency, "donor_rested_ratio": round(rested, 3),
                "donor_prior_donations": int(nprior[did]),
                "donor_recent_requests": recent_reqs, "donor_prev_accept": prev_acc,
                "season": round(_season_factor(d, 1.0), 3),
                "eligible_spacing": int(eligible_spacing),
                "responded": responded, "synthetic": True,
            })
            donor_request_dates.setdefault(did, []).append(d)
            if responded:
                donor_prev_accept[did] = 1
                if eligible_spacing:
                    donor_last_donation[did] = d  # a response that leads to donation resets clock
    requests_df = pd.DataFrame(requests)
    responses_df = pd.DataFrame(responses)

    # ---- derived: forecasting dataset (leakage-safe, chronological) ----
    forecasting_df = _build_forecasting(trans_df)

    # ---- unified event log ----
    events = []
    for r in trans_df.itertuples():
        events.append({"ts": r.date, "type": "transfusion", "entity": r.patient_id})
    for r in donation_df.itertuples():
        events.append({"ts": r.date, "type": "donation", "entity": r.donor_id})
    for r in responses_df.itertuples():
        events.append({"ts": r.date, "type": "response" if r.responded else "no_response",
                       "entity": r.donor_id, "patient": r.patient_id})
    events_df = pd.DataFrame(events).sort_values("ts").reset_index(drop=True)

    # ---- graph nodes/edges (temporal) ----
    nodes, edges = _build_graph(patients_df, donors_df, banks_df, responses_df)

    bundle = {
        "patients": patients_df, "donors": donors_df, "blood_banks": banks_df,
        "transfusions": trans_df, "donations": donation_df, "requests": requests_df,
        "responses": responses_df, "forecasting": forecasting_df, "events": events_df,
        "graph_nodes": nodes, "graph_edges": edges, "config": cfg,
    }
    if save:
        _save(bundle)
    return bundle


def _build_forecasting(trans_df: pd.DataFrame) -> pd.DataFrame:
    """One row per transfusion event (from the 2nd onward): features use ONLY past
    events; target = days until the NEXT transfusion. Chronological, leakage-safe."""
    rows = []
    for pid, sub in trans_df.groupby("patient_id"):
        sub = sub.sort_values("date").reset_index(drop=True)
        dates = [date.fromisoformat(d) for d in sub["date"]]
        intervals = [(dates[i] - dates[i - 1]).days for i in range(1, len(dates))]
        for i in range(1, len(dates) - 1):  # need a next event for the target
            past = intervals[:i]  # intervals observed strictly before current point
            if len(past) < 1:
                continue
            target = (dates[i + 1] - dates[i]).days
            arr = np.array(past, dtype=float)
            rows.append({
                "patient_id": pid, "event_date": dates[i].isoformat(),
                "n_past_intervals": len(past),
                "last_interval": past[-1],
                "mean_interval": float(arr.mean()),
                "median_interval": float(np.median(arr)),
                "std_interval": float(arr.std()) if len(arr) > 1 else 0.0,
                "min_interval": float(arr.min()), "max_interval": float(arr.max()),
                "recent3_mean": float(arr[-3:].mean()),
                "trend": float(arr[-1] - arr[0]) if len(arr) > 1 else 0.0,
                "target_days_to_next": target, "synthetic": True,
            })
    return pd.DataFrame(rows).sort_values("event_date").reset_index(drop=True)


def _build_graph(patients_df, donors_df, banks_df, responses_df):
    nodes = []
    for r in patients_df.itertuples():
        nodes.append({"node_id": r.patient_id, "type": "patient", "region": r.region})
    for r in donors_df.itertuples():
        nodes.append({"node_id": r.donor_id, "type": "donor", "region": r.region})
    for r in banks_df.itertuples():
        nodes.append({"node_id": r.bank_id, "type": "bank", "region": r.region})
    nodes_df = pd.DataFrame(nodes)
    edges = []
    for r in responses_df.itertuples():
        edges.append({"src": r.patient_id, "dst": r.donor_id, "ts": r.date,
                      "etype": "contacted", "responded": r.responded,
                      "distance_km": r.distance_km})
    edges_df = pd.DataFrame(edges)
    return nodes_df, edges_df


def _save(bundle):
    C.ensure_dirs()
    out = C.SYNTHETIC_DIR
    for name in ["patients", "donors", "blood_banks", "transfusions", "donations",
                 "requests", "responses", "forecasting", "events",
                 "graph_nodes", "graph_edges"]:
        bundle[name].to_csv(out / f"{name}.csv", index=False)
    from ..utils import save_json
    cfg = bundle["config"]
    save_json({"config": asdict(cfg), "counts": {k: len(bundle[k]) for k in
               ["patients", "donors", "responses", "forecasting", "graph_edges"]},
               "note": "SYNTHETIC data -- not real patient/donor records."},
              out / "generation_config.json")
