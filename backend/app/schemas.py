"""Pydantic schemas for request/response bodies."""
from __future__ import annotations

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    role: str
    linked_id: str | None = None


class RequestIn(BaseModel):
    patient_id: str
    priority: str = Field("routine", description="Set by clinical team, not by the model")


class NotifyDraftIn(BaseModel):
    donor_id: str
    request_id: str
    patient_region: str | None = None
