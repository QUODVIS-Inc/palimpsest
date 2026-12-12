import random

import pytest

from palimpsest import ers
from palimpsest.api import check_scheme
from palimpsest.model import H1, Scenario
from palimpsest.runner import make_records, run_one
from palimpsest.scenarios import commit, generate
from palimpsest.schemes import S0, SCHEMES, Ctx

N, K = 60, 5
E = "ecdsa-p256"


def cell(scheme, lead, attack_year, **kw):
    sc = Scenario("t", advisory_lead=lead, **kw)
    r = run_one(sc, scheme, attack_year, n=N, k=K)
    return {x["year"]: x for x in r["rows"]}, r["metrics"]


def test_reduced_hash_trees():
    rng = random.Random(0)
    for n in (1, 2, 3, 7, 8, 33):
        leaves = [ers.hh("sha256", bytes([rng.randrange(256), i])) for i in range(n)]
        lv = ers.build(leaves, "sha256")
        for i in range(n):
            assert ers.check(leaves[i], ers.reduce(lv, i), ers.root(lv), "sha256")
            assert not ers.check(b"x" * 32, ers.reduce(lv, i), ers.root(lv), "sha256")


@pytest.mark.parametrize("scheme", list(SCHEMES))
@pytest.mark.parametrize("kw", [dict(break_years={E: 30}), dict(break_years={}, hash_breaks={H1: 30})])
def test_honest_claims_accepted_and_nothing_fails_before_any_break(scheme, kw):
    rows, m = cell(scheme, 5, 30, **kw)
    for y in range(3, 25):
        assert rows[y]["frr"] == 0 and rows[y]["far_rewrite"] == 0 and rows[y]["far_present"] == 0, (scheme, y)
    assert m["pre_far"] == 0 and m["pre_frr"] == 0


@pytest.mark.parametrize("scheme", list(SCHEMES))
def test_modified_content_with_genuine_evidence_is_rejected(scheme):
    sc = Scenario("t", {E: 15}, advisory_lead=5)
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


def test_s0_lenient_unsafe_and_strict_unavailable_after_break():
    r, _ = cell("s0_lenient", 5, 15, break_years={E: 15})
    assert r[14]["far_present"] == 0 and r[15]["far_present"] == 1
    r, _ = cell("s0_strict", 5, 15, break_years={E: 15})
    assert r[14]["frr"] == 0 and r[15]["frr"] == 1 and r[15]["far_present"] == 0


def test_naive_resign_defeated_by_rewrite_but_time_bound_schemes_hold():
    for lead in (2, 10):
        assert cell("s3_naive_resign", lead, 15, break_years={E: 15})[0][20]["far_rewrite"] == 1
        for s in ("s3t_resign_timed", "lta_per_record", "ers_rfc4998"):
            assert cell(s, lead, 15, break_years={E: 15})[0][20]["far_rewrite"] == 0, s


def test_late_renewal_costs_availability_not_safety():
    for s in ("s3t_resign_timed", "lta_per_record", "ers_rfc4998"):
        r, _ = cell(s, 0, 15, break_years={E: 15})
        assert all(r[y]["far_rewrite"] == 0 and r[y]["far_present"] == 0 for y in r), s
        assert r[20]["frr"] == 1, s


def test_hash_break_swaps_content_under_old_evidence_unless_hash_was_renewed():
    kw = dict(break_years={}, hash_breaks={H1: 10})
    assert cell("s0_lenient", 5, 10, **kw)[0][20]["far_rewrite"] == 1
    # renewed before the collision becomes possible: swapped content no longer matches the new layer
    for s in ("s3_naive_resign", "s3t_resign_timed", "lta_per_record", "ers_rfc4998"):
        assert cell(s, 5, 10, **kw)[0][20]["far_rewrite"] == 0, s
        assert cell(s, 5, 10, **kw)[0][20]["frr"] == 0, s
    # renewed after: naive re-hashing certifies the swapped content, time-bound schemes refuse
    assert cell("s3_naive_resign", 0, 10, **kw)[0][20]["far_rewrite"] == 1
    for s in ("s3t_resign_timed", "lta_per_record", "ers_rfc4998"):
        assert cell(s, 0, 10, **kw)[0][20]["far_rewrite"] == 0, s


def test_ers_hash_renewal_creates_a_second_chain():
    sc = Scenario("t", {}, hash_breaks={H1: 12}, advisory_lead=5)
    ctx = Ctx(sc)
    s = SCHEMES["ers_rfc4998"](ctx)
    recs = make_records(30, sc.create_years, 1)
    for y in range(0, 20):
        if y in recs:
            s.ingest(y, recs[y])
        s.step(y)
    rid, c, yr = recs[1][0]
    ev = s.evidence(rid)
    assert [ch["hid"] for ch in ev["chains"]] == ["sha256", "sha3-512"]
    assert s.verify(c, yr, ev, 19) is True


def test_slow_tsa_hurts_tsa_based_schemes_only():
    kw = dict(break_years={E: 15}, tsa_lag=4)
    assert cell("s3t_resign_timed", 2, 15, **kw)[0][20]["frr"] == 0
    for s in ("lta_per_record", "ers_rfc4998"):
        assert cell(s, 2, 15, **kw)[0][20]["frr"] == 1, s


def test_boolean_outcomes_are_deterministic():
    a = cell("ers_rfc4998", 2, 15, break_years={E: 15})[1]
    b = cell("ers_rfc4998", 2, 15, break_years={E: 15})[1]
    keys = ("unsafe_w10", "unsafe_w30", "frr_w10", "frr_w30", "ttf", "ttu", "pre_far", "pre_frr")
    assert {k: a[k] for k in keys} == {k: b[k] for k in keys}


def test_period_independent_metrics():
    _, m = cell("s0_lenient", 5, 15, break_years={E: 15})
    assert m["first_break"] == 15 and m["unsafe_w10"] == 1 and m["unsafe_w30"] == 1 and m["ttf"] == 0
    _, m = cell("s0_strict", 5, 15, break_years={E: 15})
    assert m["frr_w10"] == 1 and m["ttu"] == 0 and m["unsafe_w30"] == 0


def test_scenario_generator_is_deterministic_and_windows_fit():
    a, b = generate(2026, 40), generate(2026, 40)
    assert [(s.break_years, s.hash_breaks, s.advisory_lead, s.tsa_lag) for s in a] == \
           [(s.break_years, s.hash_breaks, s.advisory_lead, s.tsa_lag) for s in b]
    assert all(6 <= s.first_break() <= 20 and s.first_break() + 30 <= s.horizon for s in a)
    assert any(s.hash_breaks for s in a) and any(not s.hash_breaks for s in a)
    assert commit("x") == commit("x") and len(commit("x")) == 64


def test_external_scheme_contract_check():
    m = check_scheme(S0)
    assert m["pre_far"] == 0


def test_reduced_tree_upper_lists_hold_only_siblings():
    leaves = [ers.hh("sha256", bytes([i])) for i in range(6)]
    lv = ers.build(leaves, "sha256")
    for i, leaf in enumerate(leaves):
        lists = ers.reduce(lv, i)
        assert leaf in lists[0]
        for n, grp in enumerate(lists[1:], 1):
            assert len(grp) <= 1
        assert ers.check(leaf, lists, ers.root(lv), "sha256")


def test_reduced_tree_rejects_changed_sibling():
    leaves = [ers.hh("sha256", bytes([i])) for i in range(5)]
    lv = ers.build(leaves, "sha256")
    lists = ers.reduce(lv, 2)
    lists[1] = [ers.hh("sha256", b"x")]
    assert not ers.check(leaves[2], lists, ers.root(lv), "sha256")
