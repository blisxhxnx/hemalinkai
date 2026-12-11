"""SQLAlchemy ORM models. All identities are SYNTHETIC in development."""
from __future__ import annotations

from datetime import datetime
from sqlalchemy import (String, Integer, Float, Boolean, DateTime, ForeignKey, Text)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(32))  # patient | donor | bank | admin
    linked_id: Mapped[str] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Patient(Base):
    __tablename__ = "patients"
    patient_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    age_group: Mapped[str] = mapped_column(String(16))
    blood_group: Mapped[str] = mapped_column(String(4), index=True)
    region: Mapped[str] = mapped_column(String(16), index=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    preferred_bank: Mapped[str] = mapped_column(String(16), nullable=True)
    synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class Donor(Base):
    __tablename__ = "donors"
    donor_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    blood_group: Mapped[str] = mapped_column(String(4), index=True)
    region: Mapped[str] = mapped_column(String(16), index=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    opt_in: Mapped[bool] = mapped_column(Boolean, default=False)
    consent: Mapped[bool] = mapped_column(Boolean, default=False)
    n_prior_donations: Mapped[int] = mapped_column(Integer, default=0)
    last_donation: Mapped[str] = mapped_column(String(16), nullable=True)
    lang: Mapped[str] = mapped_column(String(8), default="en")
    contact_pref: Mapped[str] = mapped_column(String(16), default="sms")
    synthetic: Mapped[bool] = mapped_column(Boolean, default=True)


class BloodBank(Base):
    __tablename__ = "blood_banks"
    bank_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    region: Mapped[str] = mapped_column(String(16))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)


class TransfusionEvent(Base):
    __tablename__ = "transfusion_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.patient_id"), index=True)
    date: Mapped[str] = mapped_column(String(16))
    seq: Mapped[int] = mapped_column(Integer)
    hb_pre: Mapped[float] = mapped_column(Float, nullable=True)


class DonationEvent(Base):
    __tablename__ = "donation_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.donor_id"), index=True)
    date: Mapped[str] = mapped_column(String(16))


class PatientRequest(Base):
    __tablename__ = "patient_requests"
    request_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.patient_id"), index=True)
    date: Mapped[str] = mapped_column(String(16))
    blood_group: Mapped[str] = mapped_column(String(4))
    status: Mapped[str] = mapped_column(String(16), default="open")  # open|matched|closed
    priority: Mapped[str] = mapped_column(String(16), default="routine")  # set by clinician
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MatchingResult(Base):
    __tablename__ = "matching_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[str] = mapped_column(ForeignKey("patient_requests.request_id"), index=True)
    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.donor_id"))
    rank: Mapped[int] = mapped_column(Integer)
    predicted_response: Mapped[float] = mapped_column(Float)
    uncertainty_tier: Mapped[str] = mapped_column(String(16))
    distance_km: Mapped[float] = mapped_column(Float)
    compat_ok: Mapped[bool] = mapped_column(Boolean)
    human_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.donor_id"), index=True)
    opt_in: Mapped[bool] = mapped_column(Boolean)
    notifications: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    donor_id: Mapped[str] = mapped_column(ForeignKey("donors.donor_id"))
    request_id: Mapped[str] = mapped_column(String(32))
    channel: Mapped[str] = mapped_column(String(16))
    message: Mapped[str] = mapped_column(Text)
    sent: Mapped[bool] = mapped_column(Boolean, default=False)  # never auto-sent in demo
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ModelPrediction(Base):
    __tablename__ = "model_predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    entity_id: Mapped[str] = mapped_column(String(32), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    payload: Mapped[str] = mapped_column(Text)
    model_version: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str] = mapped_column(String(64), nullable=True)
    detail: Mapped[str] = mapped_column(Text, nullable=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
