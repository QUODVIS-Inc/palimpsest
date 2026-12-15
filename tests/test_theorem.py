"""PAL-11: the dominance theorem's assumptions, and the counterexamples to dropping each one.

`docs/THEOREM.md` states and proves the result. These tests pin the numbers in it, and keep the distinction
the document insists on: the enumeration checks the implementation against the theorem, and the
counterexamples show that each assumption is load-bearing.
"""
import itertools

import pytest

from palimpsest.oracle import COMPONENTS, Case, POLICIES, exposure

ALL = ("always-x25519", "always-ml-kem", "always-hybrid", "react-on-warning")
BASE = dict(create_years=(0, 1, 2), records_per_year=1, sensitivity_years=10, horizon=40,
            advisory_lead=0, capacity_per_year=10, transit=True, backup_years=())


def test_the_lattice_is_what_the_lemma_assumes():
    """rho(w) = max over components, and the hybrid's components are a superset of each single one."""
    assert set(COMPONENTS["x25519"]) <= set(COMPONENTS["x-wing-combiner"])
    assert set(COMPONENTS["ml-kem-768"]) <= set(COMPONENTS["x-wing-combiner"])


def test_dominance_holds_under_the_assumptions():
    """The enumeration from DOMINANCE.md, in miniature. This checks the implementation, not the theorem."""
    viol = 0
    for zx, zm in itertools.product([None, 0, 1, 2, 3], repeat=2):
        for sens in (1, 2, 4):
            for bk in [(), (1,), (0, 2)]:
                for tr in (True, False):
                    c = Case(**dict(BASE, breaks={"x25519": zx, "ml-kem-768": zm},
                                    sensitivity_years=sens, backup_years=bk, transit=tr, horizon=8))
                    e = {p: exposure(c, POLICIES[p])["exposed_share"] for p in ALL}
                    viol += sum(1 for p in ALL if e["always-hybrid"] > e[p] + 1e-12)
    assert viol == 0


def test_a2_dropped_reverses_dominance():
    """An adversary that keeps a transfer only when it carries post-quantum key establishment."""
    kw = dict(BASE, breaks={"x25519": 3, "ml-kem-768": 6})
    held = Case(**kw)
    dropped = Case(**dict(kw, capture_rule="pq-only"))
    assert exposure(held, POLICIES["always-x25519"])["exposed_share"] == 1.0
    assert exposure(held, POLICIES["always-hybrid"])["exposed_share"] == 1.0
    assert exposure(dropped, POLICIES["always-x25519"])["exposed_share"] == 0.0
    assert exposure(dropped, POLICIES["always-hybrid"])["exposed_share"] == 1.0


def test_a4_dropped_reverses_dominance():
    """A combiner that leaks when any component falls."""
    kw = dict(BASE, breaks={"x25519": 30, "ml-kem-768": 2})
    sound = Case(**kw)
    unsound = Case(**dict(kw, combiner="unsound"))
    assert exposure(sound, POLICIES["always-hybrid"])["exposed_share"] == 0.0
    assert exposure(unsound, POLICIES["always-hybrid"])["exposed_share"] == 1.0
    assert exposure(unsound, POLICIES["always-x25519"])["exposed_share"] == 0.0


def test_a3_dropped_reverses_dominance():
    """Two policies evaluated against different break schedules. Weakening one component is not enough —
    rho(w*) is a maximum — so the flaw has to reach *every* component the hybrid depends on. A shared faulty
    random number generator in the new code path does exactly that."""
    classical = Case(**dict(BASE, breaks={"x25519": 30, "ml-kem-768": None}))
    one_component = Case(**dict(BASE, breaks={"x25519": 0, "ml-kem-768": None}))
    both_components = Case(**dict(BASE, breaks={"x25519": 0, "ml-kem-768": 1}))
    assert exposure(classical, POLICIES["always-x25519"])["exposed_share"] == 0.0
    # weakening only the classical half leaves the hybrid intact: this is NOT a counterexample
    assert exposure(one_component, POLICIES["always-hybrid"])["exposed_share"] == 0.0
    # weakening both halves is, and it is the realistic shape of the risk
    assert exposure(both_components, POLICIES["always-hybrid"])["exposed_share"] == 1.0


def test_a3_alone_cannot_hurt_the_hybrid_when_the_schedule_is_shared():
    """rho(w*) is a maximum, so lowering one component's break year cannot lower it below any subset's."""
    for zm in (None, 20, 2, 0):
        c = Case(**dict(BASE, breaks={"x25519": 30, "ml-kem-768": zm}))
        e = {p: exposure(c, POLICIES[p])["exposed_share"] for p in ALL}
        assert e["always-hybrid"] <= min(e.values()) + 1e-12


@pytest.mark.parametrize("action", ["downgrade", "refuse"])
def test_a1_dropped_does_not_reverse_dominance_on_exposure(action):
    """Availability constraints cost delivery, not confidentiality."""
    c = Case(**dict(BASE, breaks={"x25519": 3, "ml-kem-768": None},
                    peer_support=tuple([0.0] * 40), on_incompatible=action))
    e = {p: exposure(c, POLICIES[p])["exposed_share"] for p in ALL}
    assert e["always-hybrid"] <= min(e.values()) + 1e-12
