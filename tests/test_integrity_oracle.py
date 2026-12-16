"""Phase D: the independent integrity model, and the claim that the headline result is an artefact."""
import itertools
import random

import pytest

from palimpsest.core import factor_importance
from palimpsest.integrity_oracle import (Archive, Break, ORDERS, POLICIES, analytic_exact, continuity,
                                         evaluate, run)


def arch(**kw):
    base = dict(n_records=150, create_years=(0, 1, 2),
                breaks=Break(signature={"ecdsa-p256": 12}), advisory_lead=5, capacity_per_year=30)
    base.update(kw)
    return Archive(**base)


def test_the_oracle_does_not_import_the_benchmark():
    import pathlib
    src = pathlib.Path(__file__).resolve().parent.parent / "palimpsest" / "integrity_oracle.py"
    body = src.read_text()
    for name in ("schemes", "runner", "model", "algs", "conf"):
        assert f"from .{name}" not in body and f"import {name}" not in body


# ------------------------------------------------------------------ worked by hand
def test_no_renewal_loses_everything_that_has_not_expired():
    e = evaluate(arch(policy := None) if False else arch(), "no-renewal")
    assert e["evidence_continuity"] == 0.0
    assert e["false_rejection_strict"] == 1.0
    assert e["false_acceptance_lenient"] == 1.0


def test_renewing_in_time_keeps_everything():
    e = evaluate(arch(), "on-warning")          # lead 5, capacity 30, 150 records: exactly enough
    assert e["evidence_continuity"] == 1.0
    assert e["false_rejection_strict"] == 0.0 and e["false_acceptance_lenient"] == 0.0


def test_renewal_in_the_break_year_is_too_late():
    """A link laid down the year an algorithm becomes forgeable proves nothing."""
    assert evaluate(arch(advisory_lead=0), "on-warning")["evidence_continuity"] == 0.0


def test_half_the_capacity_keeps_half():
    assert evaluate(arch(capacity_per_year=15), "on-warning")["evidence_continuity"] == pytest.approx(0.5)


def test_retention_expiry_is_not_a_loss():
    """A record whose retention ends before the break never needed renewing."""
    e = evaluate(arch(retention_years=5, breaks=Break(signature={"ecdsa-p256": 12})), "no-renewal")
    assert e["evidence_continuity"] == 1.0


def test_no_break_means_nothing_to_do():
    assert evaluate(arch(breaks=Break()), "no-renewal")["evidence_continuity"] == 1.0


def test_a_timestamp_authority_that_adopts_late_eats_the_warning():
    """lead 5, lag 4 leaves one year of renewal, so capacity 30 covers 30 of 150."""
    e = evaluate(arch(tsa_lag=4), "on-warning")
    assert e["evidence_continuity"] == pytest.approx(0.2)


def test_an_outage_costs_availability_not_continuity_alone():
    e = evaluate(arch(tsa_outage=(7, 11)), "on-warning")
    assert e["verification_availability"] < 1.0
    assert e["authenticity_preserved"] <= e["evidence_continuity"]


def test_the_two_verifiers_see_the_same_gap_differently():
    e = evaluate(arch(capacity_per_year=15), "on-warning")
    assert e["false_rejection_strict"] > 0 and e["false_acceptance_strict"] == 0.0
    assert e["false_rejection_lenient"] == 0.0 and e["false_acceptance_lenient"] > 0


def test_risk_first_is_never_worse_than_oldest_first():
    for cap, ret, z in itertools.product((5, 15, 40), (10, 20, 30), (8, 12, 20)):
        a = evaluate(arch(capacity_per_year=cap, retention_years=ret,
                          breaks=Break(signature={"ecdsa-p256": z}), order="oldest-first"), "on-warning")
        b = evaluate(arch(capacity_per_year=cap, retention_years=ret,
                          breaks=Break(signature={"ecdsa-p256": z}), order="risk-first"), "on-warning")
        assert b["evidence_continuity"] >= a["evidence_continuity"] - 1e-12


# ------------------------------------------------------------------ the closed form
def test_the_closed_form_reproduces_the_replay_almost_everywhere():
    rng = random.Random(4)
    bad = n = 0
    for _ in range(2000):
        z = rng.choice([None] + list(range(2, 41)))
        ar = Archive(n_records=rng.choice([30, 150, 300]), create_years=(0, 1, 2),
                     breaks=Break(signature={"ecdsa-p256": z}),
                     advisory_lead=rng.choice([-3, 0, 2, 5, 8, 12]),
                     capacity_per_year=rng.choice([1, 5, 10, 30, 75, 150, 300]),
                     tsa_lag=rng.choice([0, 2, 4]), retention_years=rng.choice([10, 20, 30, 40]),
                     order=rng.choice(ORDERS))
        pol = rng.choice(list(POLICIES))
        n += 1
        if abs(evaluate(ar, pol)["evidence_continuity"] - analytic_exact(ar, pol)) > 1e-9:
            bad += 1
    assert bad / n < 0.01, f"{bad} of {n}"


# ------------------------------------------------------------------ the artefact
def _sweep(leads, caps, lags, zs):
    rows = []
    for lead, cap, lag, z in itertools.product(leads, caps, lags, zs):
        ar = Archive(n_records=150, create_years=(0, 1, 2),
                     breaks=Break(signature={"ecdsa-p256": z}),
                     advisory_lead=lead, capacity_per_year=cap, tsa_lag=lag)
        rows.append({"lead": lead, "capacity": cap, "tsa_lag": lag, "z": z,
                     "y": evaluate(ar, "on-warning")["evidence_continuity"]})
    return rows


ZS = tuple(range(2, 31, 2))
FACTORS = ("lead", "capacity", "tsa_lag", "z")


def test_the_published_levels_make_warning_lead_dominate():
    shares = factor_importance(_sweep((5, 0, -3), (30, 300), (0, 4), ZS), FACTORS)
    assert shares["lead"] > 0.7
    assert shares["capacity"] < 0.1


def test_levels_that_let_capacity_bind_reverse_the_ranking():
    """The same model, factor levels that can actually separate: capacity overtakes lead."""
    shares = factor_importance(_sweep((1, 2, 3, 5, 8, 12), (1, 3, 10, 30, 100, 300), (0, 1, 2, 4), ZS),
                               FACTORS)
    assert shares["capacity"] > shares["lead"]
    assert shares["capacity"] > 0.3


def test_the_published_levels_cannot_separate_capacity():
    """Mechanically: capacity changes the outcome in one of six (lead, lag) cells."""
    differing = 0
    for lead, lag in itertools.product((5, 0, -3), (0, 4)):
        a = evaluate(arch(advisory_lead=lead, tsa_lag=lag, capacity_per_year=30), "on-warning")
        b = evaluate(arch(advisory_lead=lead, tsa_lag=lag, capacity_per_year=300), "on-warning")
        differing += abs(a["evidence_continuity"] - b["evidence_continuity"]) > 1e-12
    assert differing == 1
