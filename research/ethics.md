# HemaLinkAI — Ethics, Privacy & Safety

## Role of AI (hard boundary)
HemaLinkAI is **decision support**. It never authorises transfusion, never approves a blood
unit, and never determines medical donor eligibility. Blood-group compatibility is a
**necessary-not-sufficient filter**; final cross-match and approval are performed by
transfusion-medicine staff. Every UI surface and API response carries this disclaimer.

## Safety constraints enforced in code (and tested)
- **Never recommend ABO/Rh-incompatible donors** (`hemalink/compat.py`; hard mask).
- **Never contact non-consenting / opted-out donors** (filtered before ranking & messaging).
- **Never violate donation spacing** (≥90-day eligibility enforced as a hard constraint).
- **Never use unavailable donors** (availability flag respected).
- **Never present low-confidence output as certain** (confidence tiers; abstention).
- **No future leakage** (chronological splits; graph built from past edges only).
See `tests/` for executable checks of each.

## Privacy
- No real patient/donor PII anywhere; patients/donors/network are synthetic.
- The only real data (UCI) is anonymous aggregate RFM counts — no identities.
- Synthetic coordinates are random points in macro-region boxes — no real addresses.
- Auth uses salted PBKDF2 hashes + HMAC tokens (demo); production guidance: TLS, secrets
  manager, role-based access, audit logging (an `AuditLog` table exists).
- Data minimisation: messaging templates expose no clinical details to donors.

## Consent & autonomy
- Donors are contacted only if `opt_in` **and** `consent` are true.
- Every message offers a clear, pressure-free way to **decline**; declining has no penalty.
- No auto-send: a human reviews and sends; the system drafts only.

## Non-coercion (enforced)
`backend/app/communication.py` rejects messages containing urgency/guilt/obligation patterns
(e.g. "you must", "only you can", "someone will die") via `BANNED_PATTERNS`; a message that
fails validation is not returned as sendable.

## Equity
Fairness-aware allocation avoids over-relying on a small set of donors (Jain index),
reducing donor burnout and distributing contribution more evenly across regions/groups.

## Known ethical limitations
- Synthetic data can bake in the designer's assumptions; results are not clinical evidence.
- Fairness is measured only as donor-utilisation equity (Jain), not full health equity.
- Deployment would require ethics-board approval, DPDP Act (India) compliance review, clinical
  validation, and ongoing bias monitoring — none of which this prototype claims to have.
