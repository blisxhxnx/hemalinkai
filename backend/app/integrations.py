"""External-integration adapters. Status is explicit (Part 6.4): everything here is a
MOCK until authorised access is established. No real external system is contacted.
"""
from __future__ import annotations

INTEGRATION_STATUS = {
    "eraktkosh": "mock",          # awaiting authorised API access
    "blood_bank_his": "mock",
    "sms_whatsapp": "mock",       # drafts only; no messages are actually sent
    "geo": "implemented_local",   # local haversine; no external geocoding calls
}


def eraktkosh_availability(region: str, blood_group: str) -> dict:
    """MOCK e-RaktKosh blood-availability lookup. Returns clearly-labelled mock data."""
    import random
    rng = random.Random(f"{region}:{blood_group}")
    return {
        "source": "eraktkosh",
        "status": "MOCK — not a live e-RaktKosh response",
        "region": region, "blood_group": blood_group,
        "banks": [{"bank_id": f"BB{rng.randint(0, 11):03d}",
                   "units_available": rng.randint(0, 20)} for _ in range(3)],
        "disclaimer": "Illustrative mock. Real integration requires authorised access.",
    }
