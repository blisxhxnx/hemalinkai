"""Create tables and seed the DB from the SYNTHETIC CSVs + demo users.

Usage: python -m backend.app.seed   (run from repo root, after generate_data.py)
"""
from __future__ import annotations

import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pandas as pd
from hemalink import datasets  # noqa: E402

from .db import Base, engine, SessionLocal  # noqa: E402
from . import models as M                    # noqa: E402
from .core import hash_password              # noqa: E402


def seed():
    (ROOT / "data").mkdir(exist_ok=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        pat = datasets.load_synthetic("patients")
        don = datasets.load_synthetic("donors")
        banks = datasets.load_synthetic("blood_banks")
        trans = datasets.load_synthetic("transfusions")
        don_ev = datasets.load_synthetic("donations")

        db.bulk_save_objects([M.Patient(
            patient_id=r.patient_id, age_group=r.age_group, blood_group=r.blood_group,
            region=r.region, lat=r.lat, lon=r.lon, preferred_bank=r.preferred_bank,
            synthetic=True) for r in pat.itertuples()])
        db.bulk_save_objects([M.Donor(
            donor_id=r.donor_id, blood_group=r.blood_group, region=r.region, lat=r.lat,
            lon=r.lon, opt_in=bool(r.opt_in), consent=bool(r.consent),
            n_prior_donations=int(r.n_prior_donations),
            last_donation=(r.last_donation if isinstance(r.last_donation, str) else None),
            lang=r.lang, contact_pref=r.contact_pref, synthetic=True)
            for r in don.itertuples()])
        db.bulk_save_objects([M.BloodBank(bank_id=r.bank_id, region=r.region,
                                          lat=r.lat, lon=r.lon) for r in banks.itertuples()])
        db.bulk_save_objects([M.TransfusionEvent(
            patient_id=r.patient_id, date=r.date, seq=int(r.seq),
            hb_pre=(float(r.hb_pre) if pd.notna(r.hb_pre) else None))
            for r in trans.itertuples()])
        db.bulk_save_objects([M.DonationEvent(donor_id=r.donor_id, date=r.date)
                              for r in don_ev.itertuples()])
        # demo users (SYNTHETIC)
        demo = [("admin", "admin123", "admin", None),
                ("clinician", "clinic123", "bank", banks.iloc[0]["bank_id"]),
                (f"patient_{pat.iloc[0].patient_id}", "patient123", "patient", pat.iloc[0]["patient_id"]),
                (f"donor_{don.iloc[0].donor_id}", "donor123", "donor", don.iloc[0]["donor_id"])]
        for u, p, role, lid in demo:
            db.add(M.User(username=u, password_hash=hash_password(p), role=role, linked_id=lid))
        db.commit()
        print(f"Seeded: {len(pat)} patients, {len(don)} donors, {len(banks)} banks, "
              f"{len(trans)} transfusions. Demo users: admin/clinician/patient/donor.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
