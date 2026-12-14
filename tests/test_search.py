"""Worst-case search: bounded, deterministic, honest about regret."""
import random

import pytest

from palimpsest import search
from palimpsest.conf import MLKEM, X25519


def test_samples_stay_inside_the_threat_model():
    rng = random.Random(1)
    for _ in range(300):
        p = search._conf_sample(rng)
        assert not (p["x25519_break"] is None and p["mlkem_break"] is None)   # something must break
        assert 1 <= p["capacity"] <= 300 and 0 <= p["transit"] <= 1
        assert 0 <= p["adaptive_backups"] <= 5 and 0 <= p["downgrade"] <= 0.5
        assert -5 <= p["lead"] <= 10
        q = search._conf_neighbour(p, rng)
        assert not (q["x25519_break"] is None and q["mlkem_break"] is None)
        assert 1 <= q["capacity"] <= 300 and 0 <= q["downgrade"] <= 0.5


def test_integrity_samples_stay_inside_the_threat_model():
    rng = random.Random(2)
    for _ in range(300):
        p = search._int_sample(rng)
        q = search._int_neighbour(p, rng)
        for d in (p, q):
            assert 0 <= d["ecdsa_break"] <= 30 and 10 <= d["capacity"] <= 300
            assert -5 <= d["lead"] <= 10 and -3 <= d["verifier_margin"] <= 3 and 0 <= d["tsa_lag"] <= 8


def test_search_is_deterministic_and_reports_the_condition_it_found():
    a = search.search("confidentiality", "c0_x25519", "ledger-jp", budget=12, seed=3)
    b = search.search("confidentiality", "c0_x25519", "ledger-jp", budget=12, seed=3)
    assert a == b and a["evaluations"] == 12 and "c0_x25519" not in a["references"]
    assert a["regret"] == pytest.approx(a["entry"] - a["reference_value"])
    assert "exposed" in search.describe(a)


def test_regret_is_measured_against_the_best_reference_in_the_same_condition():
    p = {"x25519_break": 2, "mlkem_break": None, "lead": 0, "capacity": 100, "transit": 1.0,
         "adaptive_backups": 0, "downgrade": 0.0}
    r = search._conf_eval("c0_x25519", ["c3_xwing_combiner"], "ledger-jp", p, 0)
    assert r["entry"] > 0 and r["reference_value"] == 0 and r["regret"] == r["entry"]
    # the same brutal condition applied to the hybrid is no evidence against it
    r2 = search._conf_eval("c3_xwing_combiner", ["c0_x25519"], "ledger-jp", p, 0)
    assert r2["regret"] < 0
