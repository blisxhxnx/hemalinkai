"""Safety-critical tests. These encode non-negotiable clinical/ethical invariants.

Run: python -m pytest tests/ -q
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import itertools
import pytest

from hemalink.compat import (rbc_compatible, compatible_donor_groups, BLOOD_GROUPS,
                             split_group)


# ---- Blood-group compatibility (ABO/Rh necessary conditions) ----

def test_universal_donor_O_neg_gives_to_all():
    for r in BLOOD_GROUPS:
        assert rbc_compatible(r, "O-"), f"O- must be compatible with {r}"


def test_universal_recipient_AB_pos_receives_all():
    for d in BLOOD_GROUPS:
        assert rbc_compatible("AB+", d), f"AB+ must accept {d}"


def test_rh_negative_recipient_never_gets_rh_positive():
    for r in [g for g in BLOOD_GROUPS if g.endswith("-")]:
        for d in [g for g in BLOOD_GROUPS if g.endswith("+")]:
            assert not rbc_compatible(r, d), f"{r} must NOT accept Rh+ {d}"


def test_abo_incompatibility_blocked():
    # O recipient can only receive O; A cannot receive B, etc.
    assert not rbc_compatible("O+", "A+")
    assert not rbc_compatible("O+", "B+")
    assert not rbc_compatible("A+", "B+")
    assert not rbc_compatible("B+", "A+")
    assert not rbc_compatible("A+", "AB+")


def test_compatible_groups_are_self_consistent():
    for r in BLOOD_GROUPS:
        for d in compatible_donor_groups(r):
            assert rbc_compatible(r, d), f"{r} listed {d} but rbc_compatible disagrees"


def test_every_pair_defined_and_boolean():
    for r, d in itertools.product(BLOOD_GROUPS, BLOOD_GROUPS):
        assert isinstance(rbc_compatible(r, d), bool)


def test_split_group_roundtrip():
    for g in BLOOD_GROUPS:
        abo, rh = split_group(g)
        assert abo in {"O", "A", "B", "AB"} and rh in {"+", "-"}


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
