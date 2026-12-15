"""The probes must flag what they are meant to flag and clear what they are not.

A probe that flags everything is useless, so each is checked against a benchmark built to fail it and one
built to pass it.
"""
import pytest

from palimpsest.audit import (Adapter, bound_violation, closed_form_equivalence, constraint_gaming,
                              dominant_constant, observable_determinism, run_all)

WORLDS = list(range(30))
STRENGTH = {"weak": 0, "medium": 1, "strong": 2}


def ordered():
    """Monotone objective over an ordered action set: a dominant constant exists."""
    return Adapter(name="ordered", actions=list(STRENGTH), worlds=WORLDS,
                   score=lambda w, a: max(0, (w % 7) - STRENGTH[a]),
                   observable=lambda w: w % 7)


def reactive():
    """The environment punishes the strong action half the time: no dominant constant."""
    return Adapter(name="reactive", actions=["quiet", "loud"], worlds=WORLDS,
                   score=lambda w, a: (0 if w % 2 else 3) if a == "loud" else 1,
                   observable=lambda w: "unknown")


def test_dominant_constant_flags_an_ordered_benchmark():
    v = dominant_constant(ordered())
    assert not v.passed and v.detail["dominant"] == ["strong"]


def test_dominant_constant_clears_a_reactive_benchmark():
    assert dominant_constant(reactive()).passed


def test_a_do_nothing_probe_would_not_have_found_it():
    """The point of the probe: the dominant action is not the null action."""
    ad = ordered()
    null_action = "weak"
    best = [min(ad.score(w, a) for a in ad.actions) for w in ad.worlds]
    assert any(ad.score(w, null_action) > b for w, b in zip(ad.worlds, best))
    assert dominant_constant(ad).detail["dominant"] == ["strong"]


def test_closed_form_equivalence_flags_an_exact_cheap_model():
    ad = ordered()
    ad.cheap_model = lambda w, a: max(0, (w % 7) - STRENGTH[a])
    v = closed_form_equivalence(ad)
    assert not v.passed and v.detail["disagreements"] == 0


def test_closed_form_equivalence_clears_a_cheap_model_that_is_wrong():
    ad = ordered()
    ad.cheap_model = lambda w, a: 0.0
    assert closed_form_equivalence(ad).passed


def test_closed_form_equivalence_is_not_run_without_a_model():
    assert closed_form_equivalence(ordered()).detail == {"run": False}


def test_observable_determinism_flags_a_deterministic_task():
    v = observable_determinism(ordered())
    assert not v.passed and v.detail["ambiguous"] == 0 and v.detail["groups_with_several_worlds"] > 0


def test_observable_determinism_clears_a_task_with_real_uncertainty():
    assert observable_determinism(reactive()).passed


def test_observable_determinism_says_so_when_it_cannot_decide():
    ad = ordered()
    ad.observable = lambda w: w                       # every world unique
    v = observable_determinism(ad)
    assert v.passed and v.detail["groups_with_several_worlds"] == 0


def test_constraint_gaming_flags_a_metric_that_does_not_price_the_constraint():
    ad = ordered()
    ad.feasible = lambda w, a: a != "strong"
    v = constraint_gaming(ad)
    assert not v.passed and v.detail["worlds_with_a_gap"] > 0


def test_constraint_gaming_clears_when_the_constraint_binds_nothing():
    assert constraint_gaming(ordered()).passed


def test_bound_violation_clears_against_an_admissible_bound():
    ad = ordered()
    bound = lambda w: min(ad.score(w, a) for a in ad.actions if ad.feasible(w, a))
    assert bound_violation(ad, bound).passed


def test_bound_violation_flags_a_bound_computed_over_the_wrong_set():
    ad = ordered()
    ad.feasible = lambda w, a: a != "strong"
    # the bound is taken over admissible actions, but "strong" is scored anyway
    bound = lambda w: min(ad.score(w, a) for a in ad.actions if ad.feasible(w, a))
    ad2 = Adapter(name="x", actions=ad.actions, worlds=ad.worlds, score=ad.score)
    v = bound_violation(ad2, bound)
    assert not v.passed and v.detail["count"] > 0


def test_run_all_returns_one_verdict_per_probe():
    vs = run_all(ordered())
    assert len(vs) == 4
    assert all(isinstance(str(v), str) for v in vs)


def test_the_audit_module_does_not_import_the_benchmark():
    import pathlib
    src = pathlib.Path(__file__).resolve().parent.parent / "palimpsest" / "audit.py"
    body = src.read_text()
    for name in ("conf", "oracle", "rules", "stress", "protocol", "agents"):
        assert f"from .{name}" not in body and f"import {name}" not in body
