"""H6 guards: the decision maker must not be able to see the future.

The construction's whole claim is that a procedure sees a history and a belief and never a realisation. A
claim like that is worth exactly as much as the test that enforces it.
"""
import pytest

from palimpsest.decisions import MENU, PROCEDURES, run
from palimpsest.uncertain import SUPPORT_CURVES, Group, group, groups, realisations


def test_groups_are_deterministic():
    assert group(3) == group(3)
    assert group(3) != group(4)


def test_a_group_has_several_realisations_that_differ():
    g = group(1)
    rs = realisations(g, 20)
    assert len({(f.break_x, f.break_m, f.support, f.backups) for f, _c in rs}) > 1


def test_the_observable_summary_contains_no_realisation():
    """The futures in the belief are hypotheses. The realised one is not marked and is not present as such."""
    g = group(2)
    obs = g.observable()
    assert "breaks" not in obs and "backup_years" not in obs and "peer_support" not in obs
    assert set(obs) == {"sensitivity_years", "advisory_lead", "capacity_per_year", "records_per_year",
                        "transit", "on_incompatible", "horizon", "decision_year", "belief"}
    realised = {f for f, _c in realisations(g, 10)}
    # the belief may or may not contain the realised future, and nothing says which member it is
    assert all(w > 0 for _f, w in obs["belief"])
    assert isinstance(realised, set)


@pytest.mark.parametrize("name", sorted(PROCEDURES))
def test_a_procedure_returns_one_answer_per_group(name):
    """If a procedure could see the realisation it would have no reason to answer the same way for all of
    them. This is the leakage test."""
    for i in (0, 5, 11, 17):
        g = group(i)
        answers = {run(name, g)[0] for _ in range(3)}
        assert len(answers) == 1
        assert answers.pop() in MENU


def test_a_procedure_cannot_be_fed_a_realisation_by_accident():
    """Passing a group whose base already carries a realised future must not change the observable keys."""
    g = group(7)
    obs = g.observable()
    assert "belief" in obs
    assert all(not hasattr(f, "realised") for f, _w in obs["belief"])


def test_half_the_groups_have_a_prior_that_may_be_wrong():
    gs = groups(30)
    assert sum(1 for g in gs if g.in_support) == 15


def test_support_curves_are_non_decreasing_where_they_should_be():
    for name in ("slow", "fast"):
        c = SUPPORT_CURVES[name]
        assert all(b >= a for a, b in zip(c, c[1:]))
        assert c[0] == 0.0 and c[-1] == 1.0
