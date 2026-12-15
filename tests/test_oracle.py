"""H1: the independent oracle, checked by hand and against the simulator.

The oracle exists to score the baseline rules without using the thing they are compared with, so it is only
worth as much as its own verification. It is checked three ways: cases small enough to work out by eye,
boundary cases around the expiry of sensitivity, and agreement with the simulator on conditions where capture
is certain or impossible so that no random draw can differ between them.
"""
import pytest

from palimpsest.oracle import COMPONENTS, Case, POLICIES, exposure, ledger, policy_migrate

ONE = dict(create_years=(0,), records_per_year=1, horizon=40)


def case(**kw):
    base = dict(ONE, sensitivity_years=10, breaks={"x25519": None, "ml-kem-768": None})
    base.update(kw)
    return Case(**base)


# ------------------------------------------------------------------ worked by hand
def test_one_record_one_copy_broken_inside_its_sensitive_period():
    """Created year 0, sensitive 10 years, x25519 broken year 5: the transit copy is read in year 5 < 10."""
    e = exposure(case(breaks={"x25519": 5, "ml-kem-768": None}), POLICIES["always-x25519"])
    assert e["n_records"] == 1 and e["n_copies"] == 1
    assert e["exposed_share"] == 1.0 and e["exposed"]["0-0000"] == (5, "transit")


def test_the_same_break_after_the_content_stops_being_sensitive_is_not_exposure():
    e = exposure(case(breaks={"x25519": 11, "ml-kem-768": None}), POLICIES["always-x25519"])
    assert e["exposed_share"] == 0.0
    assert e["decrypted"]["0-0000"] == (11, "transit")        # read, but too late to matter


def test_expiry_equality_is_not_exposure_and_one_year_earlier_is():
    """created 0 + sensitivity 10 = 10. Read at 10: not exposed. Read at 9: exposed."""
    assert exposure(case(breaks={"x25519": 10, "ml-kem-768": None}),
                    POLICIES["always-x25519"])["exposed_share"] == 0.0
    assert exposure(case(breaks={"x25519": 9, "ml-kem-768": None}),
                    POLICIES["always-x25519"])["exposed_share"] == 1.0


def test_no_retained_copies_means_no_exposure_however_broken_the_algorithm():
    e = exposure(case(breaks={"x25519": 1, "ml-kem-768": 1}, transit=False, backup_years=()),
                 POLICIES["always-x25519"])
    assert e["n_copies"] == 0 and e["exposed_share"] == 0.0


def test_full_retention_every_year_cannot_exceed_one():
    e = exposure(case(breaks={"x25519": 2, "ml-kem-768": None}, backup_years=tuple(range(40))),
                 POLICIES["always-x25519"])
    assert e["n_copies"] == 1 + 40                            # one transit, one backup a year
    assert e["exposed_share"] == 1.0


def test_a_single_family_failure_does_not_open_the_hybrid():
    """Only x25519 breaks. A hybrid copy needs both components."""
    c = case(breaks={"x25519": 1, "ml-kem-768": None})
    assert COMPONENTS["x-wing-combiner"] == ("x25519", "ml-kem-768")
    assert exposure(c, POLICIES["always-hybrid"])["exposed_share"] == 0.0
    assert exposure(c, POLICIES["always-x25519"])["exposed_share"] == 1.0


def test_both_families_failing_opens_the_hybrid_at_the_later_year():
    c = case(breaks={"x25519": 1, "ml-kem-768": 7}, sensitivity_years=10)
    assert exposure(c, POLICIES["always-hybrid"])["exposed"]["0-0000"] == (7, "transit")


def test_rewrapping_does_not_reach_a_copy_already_taken():
    """The central mechanism. The record is created and transferred under x25519 in year 0; the archive learns
    of the break in year 5 and re-wraps what it holds, but the copy taken in year 0 keeps its old wrap."""
    c = case(breaks={"x25519": 5, "ml-kem-768": None}, advisory_lead=0)
    e = exposure(c, POLICIES["react-on-warning"])
    assert e["exposed_share"] == 1.0 and e["exposed"]["0-0000"] == (5, "transit")


def test_capacity_limits_how_much_is_rewrapped_in_a_year():
    c = Case(create_years=(0,), records_per_year=10, sensitivity_years=30, horizon=20,
             breaks={"x25519": 6, "ml-kem-768": None}, advisory_lead=0, capacity_per_year=3,
             transit=False, backup_years=(7,))
    # the warning arrives in year 6; 3 records a year are re-wrapped, so by the year-7 backup 6 of 10 are
    _created, copies, _und = ledger(c, POLICIES["react-on-warning"])
    wraps = sorted(w for (_y, ch, _r, w) in copies if ch == "backup")
    assert wraps.count("x-wing-combiner") == 6 and wraps.count("x25519") == 4


def test_a_declared_migration_date_is_honoured():
    c = case(breaks={"x25519": 20, "ml-kem-768": None}, create_years=(0, 1, 2), records_per_year=1)
    _created, copies, _und = ledger(c, policy_migrate(2))
    transit = {y: w for (y, ch, _r, w) in copies if ch == "transit"}
    assert transit == {0: "x25519", 1: "x25519", 2: "x-wing-combiner"}


def test_a_downgraded_transfer_is_weaker_than_what_is_stored():
    c = case(breaks={"x25519": 3, "ml-kem-768": None}, downgrade_years=(0,))
    assert exposure(c, POLICIES["always-hybrid"])["exposed_share"] == 1.0      # the transfer was x25519
    assert exposure(case(breaks={"x25519": 3, "ml-kem-768": None}),
                    POLICIES["always-hybrid"])["exposed_share"] == 0.0


# ------------------------------------------------------------------ against the simulator
SIM_POLICIES = {"c0_x25519": "always-x25519", "c2_mlkem": "always-ml-kem",
                "c3_xwing_combiner": "always-hybrid", "c1_x25519_rewrap": "react-on-warning"}


def sim_case(pack, breaks, lead, backups, capture):
    """The same world, described for each side in its own terms."""
    from palimpsest.conf import PACKS
    p = PACKS[pack]
    c = Case(create_years=p.create_years, records_per_year=p.records_per_year,
             sensitivity_years=p.sensitivity_years, breaks=breaks, advisory_lead=lead,
             capacity_per_year=100, transit=bool(capture), backup_years=backups, horizon=60)
    return p, c


@pytest.mark.parametrize("scheme,oracle_name", sorted(SIM_POLICIES.items()))
@pytest.mark.parametrize("zx,zm", [(6, None), (10, 20), (None, 8), (4, 4), (None, None)])
@pytest.mark.parametrize("capture", [0.0, 1.0])
def test_oracle_agrees_with_the_simulator(scheme, oracle_name, zx, zm, capture):
    """Capture is certain or impossible, so neither side draws a random number that the other does not."""
    from dataclasses import replace
    from palimpsest.conf import ConfScenario, run_one
    breaks = {"x25519": zx, "ml-kem-768": zm}
    backups = (3, 11)
    pack, c = sim_case("ledger-jp", breaks, 3, backups, capture)
    sc = ConfScenario(name="agree", pack="ledger-jp", kem_breaks=breaks, advisory_lead=3,
                      capacity_per_year=100, backup_years=backups, seed=0, horizon=60,
                      transit_capture=capture)
    got = run_one(sc, scheme)["metrics"]["exposed_share"]
    want = exposure(c, POLICIES[oracle_name])["exposed_share"]
    assert got == pytest.approx(want, abs=1e-12), f"{scheme}: simulator {got}, oracle {want}"
