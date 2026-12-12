import random

import pytest

from palimpsest import merkle
from palimpsest.model import Scenario
from palimpsest.runner import make_records, run_one
from palimpsest.schemes import SCHEMES, Ctx

N, K = 60, 5


def cell(breaks, lead, scheme, attack_year):
    sc = Scenario("t", breaks, advisory_lead=lead)
    return {r["year"]: r for r in run_one(sc, scheme, attack_year, n=N, k=K)["rows"]}


def test_merkle_paths():
    rng = random.Random(0)
    for n in (1, 2, 3, 7, 8, 33):
        leaves = [bytes([rng.randrange(256)]) * 5 + bytes([i]) for i in range(n)]
        rt = merkle.root(leaves)
        for i in range(n):
            assert merkle.verify_path(leaves[i], i, merkle.path(leaves, i), rt)
            assert not merkle.verify_path(leaves[i] + b"x", i, merkle.path(leaves, i), rt)


@pytest.mark.parametrize("scheme", list(SCHEMES))
def test_honest_claims_accepted_and_no_forgery_before_any_break(scheme):
    rows = cell({"ecdsa-p256": 30}, 5, scheme, 30)
    for y in range(3, 25):
        assert rows[y]["frr"] == 0, (scheme, y)
        assert rows[y]["far_rewrite"] == 0 and rows[y]["far_present"] == 0, (scheme, y)


@pytest.mark.parametrize("scheme", list(SCHEMES))
def test_modified_content_with_genuine_evidence_is_rejected(scheme):
    sc = Scenario("t", {"ecdsa-p256": 15}, advisory_lead=5)
    ctx = Ctx(sc)
    s = SCHEMES[scheme](ctx)
    recs = make_records(30, sc.create_years, 1)
    for y in sc.create_years:
        s.ingest(y, recs[y])
        s.step(y)
    for y in (3, 10, 20, 40):
        s.step(y)
        rid, c, yr = recs[1][0]
        ev = s.evidence(rid)
        assert s.verify(c, yr, ev, 5) is True
        assert s.verify(c + b"!", yr, ev, 5) is False


def test_s0_lenient_accepts_forgery_after_break_and_strict_loses_availability():
    r = cell({"ecdsa-p256": 15}, 5, "s0_lenient", 15)
    assert r[14]["far_present"] == 0 and r[15]["far_present"] == 1
    r = cell({"ecdsa-p256": 15}, 5, "s0_strict", 15)
    assert r[14]["frr"] == 0 and r[15]["frr"] == 1 and r[15]["far_present"] == 0


def test_naive_resign_is_defeated_by_storage_rewrite_but_timed_variants_hold():
    for lead in (2, 10):
        assert cell({"ecdsa-p256": 15}, lead, "s3_naive_resign", 15)[20]["far_rewrite"] == 1
        assert cell({"ecdsa-p256": 15}, lead, "s3t_resign_timed", 15)[20]["far_rewrite"] == 0
        assert cell({"ecdsa-p256": 15}, lead, "s1_ers_agg", 15)[20]["far_rewrite"] == 0


def test_late_renewal_costs_availability_not_safety():
    r = cell({"ecdsa-p256": 15}, 0, "s1_ers_agg", 15)
    assert all(r[y]["far_rewrite"] == 0 and r[y]["far_present"] == 0 for y in r)
    assert r[20]["frr"] == 1


def test_boolean_outcomes_are_deterministic():
    a = cell({"ecdsa-p256": 15}, 2, "s1_ers_agg", 15)
    b = cell({"ecdsa-p256": 15}, 2, "s1_ers_agg", 15)
    key = lambda r: {y: (v["frr"], v["far_rewrite"], v["far_present"]) for y, v in r.items()}
    assert key(a) == key(b)
