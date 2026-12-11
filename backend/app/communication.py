"""Module 7 - responsible, consent-based donor communication.

Template-first (no paid API required). An optional local LLM hook can be added, but the
DEFAULT is deterministic templates that pass a safety validator. Messages are OPTIONAL
and non-coercive, offer accept/decline/unavailable, and never expose patient identity,
fabricate urgency, shame, threaten, or guilt the donor (Part 5 Module 7 safety rules).
"""
from __future__ import annotations

import re

BANNED_PATTERNS = [
    r"\bwill die\b", r"\bresponsible for\b", r"\byour fault\b", r"\bmust\b",
    r"\burgent(ly)?\b", r"\bemergency\b", r"\bguilt", r"\bshame", r"\bobligat",
    r"\bbeg\b", r"\bdesperate\b", r"\blast chance\b",
]
LANG_GREETING = {"en": "Hello", "hi": "Namaste", "ta": "Vanakkam",
                 "bn": "Nomoshkar", "mr": "Namaskar"}


def draft_message(donor_lang: str, patient_region: str, channel: str,
                  distance_km: float | None = None) -> dict:
    greet = LANG_GREETING.get(donor_lang, "Hello")
    loc = f" near {patient_region}" if patient_region else ""
    dist = f" (about {round(distance_km)} km away)" if distance_km is not None else ""
    msg = (f"{greet}. A patient in your area{loc}{dist} may need a blood donation soon. "
           f"If you are willing and available, your help would be appreciated. "
           f"This is completely optional. Please reply: ACCEPT, DECLINE, or UNAVAILABLE. "
           f"You can opt out of these messages at any time.")
    ok, issues = validate_message(msg)
    return {"channel": channel, "language": donor_lang, "message": msg,
            "safe": ok, "issues": issues, "sent": False,
            "note": "Draft only; never auto-sent. Requires donor opt-in and human review."}


def validate_message(msg: str) -> tuple[bool, list[str]]:
    issues = [p for p in BANNED_PATTERNS if re.search(p, msg, re.IGNORECASE)]
    # must offer a decline path
    if not re.search(r"\bDECLINE\b", msg):
        issues.append("missing_decline_option")
    return (len(issues) == 0), issues
