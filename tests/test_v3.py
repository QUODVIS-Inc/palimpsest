"""Tests for the 0.3 conditions: TSA outage, verifier policy offset, renewal load, new scenario sets."""
from palimpsest import scenarios as sg
from palimpsest.model import Scenario, standard_scenarios_v3
from palimpsest.runner import named_scenarios_v3, run_one

ECDSA = "ecdsa-p256"


def test_tsa_down_window_is_inclusive():
    sc = Scenario("t", {ECDSA: 15}, tsa_outage=(10, 12))
    assert [sc.tsa_down(y) for y in (9, 10, 11, 12, 13)] == [False, True, True, True, False]
    assert not Scenario("t", {ECDSA: 15}).tsa_down(10)


def test_outage_hurts_tsa_schemes_but_not_operator_signed_ones():
    base = dict(break_years={ECDSA: 15}, advisory_lead=2)
    ok = Scenario("a", **base)
    out = Scenario("b", tsa_outage=(10, 19), **base)
    for scheme in ("lta_per_record", "ers_rfc4998"):
        assert run_one(ok, scheme, 15, n=30, k=3)["metrics"]["frr_w30"] == 0.0
        assert run_one(out, scheme, 15, n=30, k=3)["metrics"]["frr_w30"] > 0.5
    assert run_one(out, "s3t_resign_timed", 15, n=30, k=3)["metrics"]["frr_w30"] == 0.0


def test_late_verifier_policy_lets_timed_scheme_accept_a_forgery_early_policy_does_not():
    late = Scenario("l", {ECDSA: 15}, advisory_lead=10, verifier_margin=-5)
    early = Scenario("e", {ECDSA: 15}, advisory_lead=10, verifier_margin=5)
    assert run_one(late, "s3t_resign_timed", 15, n=30, k=3)["metrics"]["unsafe_w30"] > 0
    assert run_one(early, "s3t_resign_timed", 15, n=30, k=3)["metrics"]["unsafe_w30"] == 0


def test_generate_v3_is_deterministic_and_outages_start_after_ingest():
    a, b = sg.generate_v3(5, 40), sg.generate_v3(5, 40)
    assert a == b
    for s in a:
        if s.tsa_outage:
            assert s.tsa_outage[0] >= 3 and s.tsa_outage[1] >= s.tsa_outage[0]
    assert any(s.tsa_outage for s in a) and any(s.verifier_margin < 0 for s in a)


def test_named_v3_has_every_scenario_at_every_lead():
    scs = named_scenarios_v3([-3, 0, 2, 10], 100)
    assert len(scs) == 4 * len(standard_scenarios_v3())


def test_heldout3_commitment_is_a_sha256_hex_string():
    assert len(sg.HELDOUT3_COMMITMENT) == 64 and sg.HELDOUT3_COMMITMENT != sg.HELDOUT_COMMITMENT
    int(sg.HELDOUT3_COMMITMENT, 16)
