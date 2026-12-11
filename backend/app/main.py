"""HemaLinkAI FastAPI backend.

Decision-support + coordination API. Wires the hemalink ML library to a SQLite DB of
SYNTHETIC identities. Hard clinical/consent constraints are enforced server-side; the
API never authorises medical eligibility or approves a unit (Part 9).

Run (from repo root):
    python -m backend.app.seed          # once, after scripts/generate_data.py
    uvicorn backend.app.main:app --reload
Docs at /docs.
"""
from __future__ import annotations

import json
import pathlib

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select

from .db import get_db, engine, Base
from . import models as M
from .schemas import LoginIn, TokenOut, RequestIn, NotifyDraftIn
from .core import verify_password, make_token, verify_token
from .services import SERVICES, MODEL_VERSION
from .communication import draft_message
from .integrations import eraktkosh_availability, INTEGRATION_STATUS

ROOT = pathlib.Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"

app = FastAPI(title="HemaLinkAI API", version="0.1.0",
              description="Uncertainty-aware temporal graph intelligence and fair donor "
                          "allocation for thalassemia transfusion coordination. "
                          "Decision-support only; SYNTHETIC demo data.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"],
                   allow_headers=["*"])


@app.on_event("startup")
def _startup():
    Base.metadata.create_all(engine)
    SERVICES.load()


def current_user(authorization: str = Header(default="")):
    token = authorization.replace("Bearer ", "").strip()
    payload = verify_token(token)
    if not payload:
        raise HTTPException(401, "Invalid or expired token")
    return payload


def require_role(*roles):
    def dep(user=Depends(current_user)):
        if user["r"] not in roles and "admin" not in roles:
            if user["r"] != "admin" and user["r"] not in roles:
                raise HTTPException(403, "Insufficient role")
        return user
    return dep


# ----------------------------------------------------------------- meta
@app.get("/health")
def health():
    return {"status": "ok", "ml_ready": SERVICES.ready, "ml_error": SERVICES.err,
            "model_version": MODEL_VERSION, "integrations": INTEGRATION_STATUS,
            "notice": "SYNTHETIC demo data; decision-support only."}


# ----------------------------------------------------------------- auth
@app.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(M.User).where(M.User.username == body.username))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Bad credentials")
    db.add(M.AuditLog(actor=user.username, action="login"))
    db.commit()
    return TokenOut(access_token=make_token(user.username, user.role, user.linked_id),
                    role=user.role, linked_id=user.linked_id)


# ----------------------------------------------------------------- patients
@app.get("/patients")
def list_patients(limit: int = 50, db: Session = Depends(get_db), user=Depends(current_user)):
    rows = db.scalars(select(M.Patient).limit(limit)).all()
    return [{"patient_id": r.patient_id, "blood_group": r.blood_group,
             "region": r.region, "age_group": r.age_group} for r in rows]


@app.get("/patients/{pid}")
def get_patient(pid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    p = db.get(M.Patient, pid)
    if not p:
        raise HTTPException(404, "Patient not found")
    hist = db.scalars(select(M.TransfusionEvent).where(M.TransfusionEvent.patient_id == pid)
                      .order_by(M.TransfusionEvent.date)).all()
    return {"patient_id": p.patient_id, "blood_group": p.blood_group, "region": p.region,
            "age_group": p.age_group, "preferred_bank": p.preferred_bank,
            "transfusions": [{"date": h.date, "hb_pre": h.hb_pre} for h in hist]}


@app.get("/patients/{pid}/forecast")
def patient_forecast(pid: str, user=Depends(current_user)):
    if not SERVICES.ready:
        raise HTTPException(503, f"ML not ready: {SERVICES.err}")
    return SERVICES.forecast_patient(pid)


# ----------------------------------------------------------------- donors
@app.get("/donors")
def list_donors(limit: int = 50, db: Session = Depends(get_db),
                user=Depends(require_role("bank", "admin"))):
    rows = db.scalars(select(M.Donor).limit(limit)).all()
    return [{"donor_id": r.donor_id, "blood_group": r.blood_group, "region": r.region,
             "opt_in": r.opt_in, "consent": r.consent,
             "n_prior_donations": r.n_prior_donations} for r in rows]


@app.get("/donors/{did}")
def get_donor(did: str, db: Session = Depends(get_db),
              user=Depends(require_role("bank", "admin", "donor"))):
    d = db.get(M.Donor, did)
    if not d:
        raise HTTPException(404, "Donor not found")
    return {"donor_id": d.donor_id, "blood_group": d.blood_group, "region": d.region,
            "opt_in": d.opt_in, "consent": d.consent,
            "n_prior_donations": d.n_prior_donations, "last_donation": d.last_donation,
            "contact_pref": d.contact_pref, "lang": d.lang}


# ----------------------------------------------------------------- requests + matching
@app.post("/requests")
def create_request(body: RequestIn, db: Session = Depends(get_db),
                   user=Depends(require_role("bank", "admin"))):
    p = db.get(M.Patient, body.patient_id)
    if not p:
        raise HTTPException(404, "Patient not found")
    import uuid
    rid = f"R{uuid.uuid4().hex[:8]}"
    from datetime import date
    req = M.PatientRequest(request_id=rid, patient_id=body.patient_id,
                           date=date.today().isoformat(), blood_group=p.blood_group,
                           priority=body.priority, status="open")
    db.add(req); db.add(M.AuditLog(actor=user["u"], action="create_request", target=rid))
    db.commit()
    return {"request_id": rid, "patient_id": body.patient_id, "blood_group": p.blood_group,
            "status": "open", "priority": body.priority}


@app.get("/requests/{rid}/recommendations")
def recommendations(rid: str, top_k: int = 10, db: Session = Depends(get_db),
                    user=Depends(require_role("bank", "admin"))):
    req = db.get(M.PatientRequest, rid)
    if not req:
        raise HTTPException(404, "Request not found")
    if not SERVICES.ready:
        raise HTTPException(503, f"ML not ready: {SERVICES.err}")
    rec = SERVICES.recommend(req.patient_id, top_k=top_k)
    db.add(M.AuditLog(actor=user["u"], action="view_recommendations", target=rid))
    db.commit()
    return rec


@app.get("/analytics/matching")
def analytics_matching(user=Depends(require_role("bank", "admin"))):
    if not SERVICES.ready:
        raise HTTPException(503, f"ML not ready: {SERVICES.err}")
    return SERVICES.fair_allocation_summary()


# ----------------------------------------------------------------- analytics from experiments
@app.get("/analytics/experiments")
def analytics_experiments(user=Depends(current_user)):
    out = {}
    summary = EXP / "summary.json"
    if summary.exists():
        out["summary"] = json.loads(summary.read_text())
    for name, path in {"forecasting": EXP / "forecasting" / "results_agg.csv",
                       "donor_uci": EXP / "donor_prediction" / "uci_agg.csv",
                       "graph_ranking": EXP / "graph_learning" / "ranking_agg.csv",
                       "matching": EXP / "matching" / "results.csv"}.items():
        if path.exists():
            import csv
            with open(path) as fh:
                out[name] = list(csv.DictReader(fh))
    if not out:
        out["note"] = "No experiment results yet. Run scripts/run_experiments.py."
    return out


# ----------------------------------------------------------------- communication
@app.post("/communication/draft")
def communication_draft(body: NotifyDraftIn, db: Session = Depends(get_db),
                        user=Depends(require_role("bank", "admin"))):
    d = db.get(M.Donor, body.donor_id)
    if not d:
        raise HTTPException(404, "Donor not found")
    if not d.opt_in or not d.consent:
        raise HTTPException(403, "Donor has not opted in / consented to notifications")
    msg = draft_message(d.lang, body.patient_region or d.region, d.contact_pref)
    db.add(M.Notification(donor_id=d.donor_id, request_id=body.request_id,
                          channel=d.contact_pref, message=msg["message"], sent=False))
    db.add(M.AuditLog(actor=user["u"], action="draft_message", target=d.donor_id))
    db.commit()
    return msg


# ----------------------------------------------------------------- integrations (mock)
@app.get("/integrations/eraktkosh")
def eraktkosh(region: str, blood_group: str, user=Depends(current_user)):
    return eraktkosh_availability(region, blood_group)
