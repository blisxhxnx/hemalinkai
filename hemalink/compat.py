"""Blood-group compatibility rules for RED BLOOD CELL (packed RBC) transfusion.

Thalassemia transfusions use packed red cells, so these are RBC-recipient rules:
which donor ABO/Rh a given recipient may receive.

SAFETY (non-negotiable, Part 9/12): these ABO/Rh rules are NECESSARY but NOT
SUFFICIENT for transfusion. Real compatibility additionally requires antibody
screening and crossmatching, performed by qualified transfusion-medicine staff.
This module is used only to *exclude* ABO/Rh-incompatible candidates before human
review. It never "approves" a unit. `rbc_compatible` returning True means
"not ABO/Rh-excluded", not "approved for transfusion".
"""
from __future__ import annotations

from itertools import product

ABO = ["O", "A", "B", "AB"]
RH = ["-", "+"]
BLOOD_GROUPS = [a + r for a, r in product(ABO, RH)]  # e.g. "O-", "A+", ...

# Recipient ABO -> set of donor ABO allowed for packed red cells.
_ABO_RBC = {
    "O": {"O"},
    "A": {"A", "O"},
    "B": {"B", "O"},
    "AB": {"A", "B", "AB", "O"},
}


def split_group(g: str):
    g = g.strip().upper().replace(" ", "")
    if g.endswith("+") or g.endswith("-"):
        return g[:-1], g[-1]
    raise ValueError(f"Invalid blood group: {g!r}")


def rbc_compatible(recipient: str, donor: str) -> bool:
    """True iff donor RBC is NOT ABO/Rh-excluded for this recipient.

    Rh rule for RBC: Rh-negative recipients must receive Rh-negative blood;
    Rh-positive recipients may receive either. ABO per `_ABO_RBC`.
    """
    r_abo, r_rh = split_group(recipient)
    d_abo, d_rh = split_group(donor)
    if d_abo not in _ABO_RBC[r_abo]:
        return False
    if r_rh == "-" and d_rh == "+":
        return False
    return True


def compatible_donor_groups(recipient: str):
    """All donor groups that are not ABO/Rh-excluded for the recipient."""
    return [g for g in BLOOD_GROUPS if rbc_compatible(recipient, g)]


# India RBC blood-group distribution (approximate, for synthetic sampling only).
# Source note: broadly consistent with published Indian donor surveys; used ONLY to
# make synthetic data plausible, NOT as a validated epidemiological claim.
INDIA_GROUP_FREQ = {
    "O+": 0.277, "B+": 0.235, "A+": 0.207, "AB+": 0.084,
    "O-": 0.021, "B-": 0.018, "A-": 0.016, "AB-": 0.006,
    # remainder distributed to keep sum ~1
}


def normalized_group_freq():
    s = sum(INDIA_GROUP_FREQ.values())
    base = {g: INDIA_GROUP_FREQ.get(g, 0.0) / s for g in BLOOD_GROUPS}
    # ensure every group has a tiny mass
    for g in BLOOD_GROUPS:
        base[g] = max(base[g], 1e-4)
    s2 = sum(base.values())
    return {g: v / s2 for g, v in base.items()}
