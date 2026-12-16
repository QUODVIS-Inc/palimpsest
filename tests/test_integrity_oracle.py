"""Phase D: the independent integrity model, and the claim that the headline result is an artefact."""
import itertools
import json
import pathlib

import pytest

from palimpsest.core import factor_importance
from palimpsest.integrity_oracle import (Archive, Break, ORDERS, POLICIES, analytic_exact, continuity,
                                         evaluate, run)

ROOT = pathlib.Path(__file__).resolve().parent.parent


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
def _pal16():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_pal16", ROOT / "scripts" / "pal16.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_closed_form_equals_the_replay_on_the_published_sample():
    """PAL-16: the 6,000 draws on which 9 disagreements were reported."""
    bad = [k for k, ar, pol in _pal16().original_sample()
           if abs(evaluate(ar, pol)["evidence_continuity"] - analytic_exact(ar, pol)) > 1e-12]
    assert bad == []


def test_the_closed_form_equals_the_replay_on_a_wider_space():
    bad = [k for k, ar, pol in _pal16().wide_sample(6000)
           if abs(evaluate(ar, pol)["evidence_continuity"] - analytic_exact(ar, pol)) > 1e-12]
    assert bad == []


@pytest.mark.parametrize("row", json.loads((ROOT / "tests" / "data" / "pal16_disagreements.json").read_text()),
                         ids=lambda r: f"draw{r['draw']}")
def test_each_published_disagreement_is_resolved(row):
    ar = Archive(n_records=row["n_records"], create_years=tuple(row["create_years"]),
                 breaks=Break(signature={"ecdsa-p256": row["break_year"]}), advisory_lead=row["advisory_lead"],
                 capacity_per_year=row["capacity"], tsa_lag=row["tsa_lag"],
                 retention_years=row["retention_years"], order=row["order"])
    assert row["closed_form_as_published"] != row["replay"]
    assert evaluate(ar, row["policy"])["evidence_continuity"] == row["replay"]
    assert analytic_exact(ar, row["policy"]) == pytest.approx(row["replay"], abs=1e-12)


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


def _z_where_capacity_matters(lead, lag):
    out = []
    for z in ZS:
        kw = dict(advisory_lead=lead, tsa_lag=lag, breaks=Break(signature={"ecdsa-p256": z}))
        a = evaluate(arch(capacity_per_year=30, **kw), "on-warning")["evidence_continuity"]
        b = evaluate(arch(capacity_per_year=300, **kw), "on-warning")["evidence_continuity"]
        if abs(a - b) > 1e-12:
            out.append(z)
    return out


def test_at_break_year_12_capacity_matters_in_one_of_six_cells():
    """Scoped to z = 12. It does not extend to the grid: see the next test (PAL-14)."""
    cells = [(lead, lag) for lead, lag in itertools.product((5, 0, -3), (0, 4))
             if 12 in _z_where_capacity_matters(lead, lag)]
    assert cells == [(5, 4)]


@pytest.mark.parametrize("lead,lag,expected", [
    (5, 0, [2, 4]), (5, 4, list(ZS)), (0, 0, []), (0, 4, []), (-3, 0, []), (-3, 4, []),
])
def test_where_capacity_matters_over_all_fifteen_break_years(lead, lag, expected):
    """PAL-14: two of the six (lead, lag) cells, not one. In (5, 0) it is the archive's start that
    truncates the warning: a break in year 2 or 4 cannot be prepared for five years."""
    assert _z_where_capacity_matters(lead, lag) == expected


def test_pal16_sample_still_draws_the_recorded_disagreements():
    """PAL-20: a zero-disagreement check means nothing if the sampler has drifted to other conditions."""
    mod = _pal16()
    want = {r["draw"]: r for r in json.loads((ROOT / "tests" / "data" / "pal16_disagreements.json").read_text())}
    seen = 0
    for k, ar, pol in mod.original_sample():
        if k in want:
            d = mod.describe(k, ar, pol)
            assert d == {key: want[k][key] for key in d}
            seen += 1
    assert seen == 9
