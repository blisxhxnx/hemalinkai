"""Core utilities: password hashing, signed tokens, settings. Stdlib-only (no paid deps).

NOTE: this is a research prototype auth suitable for a demo with SYNTHETIC identities.
A production deployment must use a vetted auth stack, HTTPS, secret rotation, and the
privacy controls described in research/ethics.md.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time

SECRET = os.environ.get("HEMALINK_SECRET", "dev-secret-change-me").encode()
TOKEN_TTL = 60 * 60 * 8  # 8 hours


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or base64.b16encode(os.urandom(8)).decode()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${base64.b16encode(dk).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def make_token(username: str, role: str, linked_id: str | None) -> str:
    payload = {"u": username, "r": role, "lid": linked_id, "exp": int(time.time()) + TOKEN_TTL}
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{body}.{sig}"


def verify_token(token: str):
    try:
        body, sig = token.split(".", 1)
        expect = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()[:32]
        if not hmac.compare_digest(sig, expect):
            return None
        pad = "=" * (-len(body) % 4)
        payload = json.loads(base64.urlsafe_b64decode(body + pad))
        if payload["exp"] < time.time():
            return None
        return payload
    except Exception:
        return None
