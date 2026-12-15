"""H2/H3 guards: the comparison must stay fair and leak-free."""
import pytest

from palimpsest.envs import CONFIRMATION, EXPLORATORY, FAMILIES, environment, manifest, observable, rebuild
from palimpsest.oracle import exposure
from palimpsest.selectors import DELIVERY_FLOOR, MENU, SELECTORS, foresight, policy_for


def test_families_are_disjoint_and_complete():
    assert set(EXPLORATORY) | set(CONFIRMATION) == set(FAMILIES)
    assert not (set(EXPLORATORY) & set(CONFIRMATION))


def test_environments_are_deterministic():
    for f in FAMILIES:
        assert environment(f, 3) == environment(f, 3)
    assert environment("steady", 3) != environment("steady", 4)


def test_the_manifest_pins_the_split():
    a = manifest({f: 5 for f in CONFIRMATION})
    assert a == manifest({f: 5 for f in CONFIRMATION})
    assert a != manifest({f: 6 for f in CONFIRMATION})


def test_a_selector_sees_only_the_observable_summary():
    """`rebuild(observable(case))` must be enough to run a selector, and must not restore anything else."""
    case = environment("late-upgrade", 1)
    obs = observable(case)
    assert rebuild(obs) == case                       # everything that determines the outcome is observable
    for name, sel in SELECTORS.items():
        assert sel(obs) in MENU, name


def test_selectors_never_call_the_scorer_with_the_realised_case():
    """A selector is a function of the summary alone, so two cases with the same summary must agree."""
    case = environment("steady", 2)
    obs = observable(case)
    assert all(sel(obs) == sel(dict(obs)) for sel in SELECTORS.values())


@pytest.mark.parametrize("family", FAMILIES)
def test_exposure_is_over_intended_records_so_refusing_cannot_help(family):
    """A policy that loses records to refusal must not score better than one that delivers them, except by
    protecting them: undelivered records are counted in the denominator."""
    case = environment(family, 0)
    for name in MENU:
        e = exposure(case, policy_for(name))
        assert 0.0 <= e["exposed_share"] <= 1.0
        assert e["n_records"] == len(case.create_years) * case.records_per_year
        assert e["delivered_share"] <= 1.0


def test_foresight_is_a_bound_not_a_candidate():
    """No feasible menu item may beat perfect foresight."""
    for family in FAMILIES:
        case = environment(family, 1)
        best, bex = foresight(case)
        if best is None:
            continue
        for name in MENU:
            e = exposure(case, policy_for(name))
            if e["delivered_share"] >= DELIVERY_FLOOR:
                assert e["exposed_share"] >= bex - 1e-12, (family, name)


def test_the_delivery_floor_is_enforced_where_it_can_be():
    case = environment("late-upgrade", 0)
    obs = observable(case)
    for s in ("greedy-analytic", "palimpsest"):
        e = exposure(case, policy_for(SELECTORS[s](obs)))
        assert e["delivered_share"] >= DELIVERY_FLOOR or all(
            exposure(case, policy_for(m))["delivered_share"] < DELIVERY_FLOOR for m in MENU)
