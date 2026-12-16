"""The PAL-46 recommendation rule is mechanical. These tests use constructed inputs only; no workload is evaluated."""
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import pal46_rule as Q  # noqa: E402

SIZES = np.arange(1., 101.)
ALL = set(Q.ACTIONS)
DEV = (0., 1.)


def table(**gains):
    g = {"reorder": 0., "bandwidth x2": 0., "overhead x1/2": 0., "start 25% earlier": 0., **gains}
    return [{"structure": s, "phi": .5, "lambda": 2., "gain_points": g} for s in Q.STRUCTURES]


def call(t, available=ALL, sizes=SIZES, a=1., b=1., w=10., structure="G1", dev=DEV):
    return Q.recommend(sizes, a, b, w, structure, available, dev, t)


def test_picks_the_largest_available_gain():
    assert call(table(reorder=10., **{"bandwidth x2": 20.}))[0] == "bandwidth x2"
    assert call(table(reorder=10., **{"bandwidth x2": 20.}), available={"reorder"})[0] == "reorder"


def test_ties_follow_the_fixed_order():
    assert call(table(reorder=10., **{"bandwidth x2": 10.}))[0] == "reorder"


def test_below_one_point_means_no_change():
    assert call(table(reorder=.99))[0] == "no change"


@pytest.mark.parametrize("kw", [dict(structure="unknown"), dict(a=None), dict(w=0.), dict(a=float("nan")),
                                dict(sizes=np.r_[SIZES, [np.nan] * 5]), dict(sizes=np.array([])), dict(dev=(.9, 1.))])
def test_fallbacks(kw):
    action, reason = call(table(reorder=50.), **kw)
    assert action == "no change" and reason.startswith("fallback")


def test_maximin_over_the_three_lambda_scenarios():
    t = []
    for lam, reorder, bandwidth in ((1., 40., 12.), (2., 40., 12.), (4., 2., 12.)):
        t += [{"structure": "G1", "phi": .5, "lambda": lam,
               "gain_points": {"reorder": reorder, "bandwidth x2": bandwidth, "overhead x1/2": 0., "start 25% earlier": 0.}}]
    w = (100 * 1. + SIZES.sum()) / 2          # estimated lambda = 2, so the scenarios are 1, 2 and 4
    assert call(t, w=w)[0] == "bandwidth x2"


def test_estimators():
    assert Q.estimate_phi(np.array([1., 3.]), 2., 1.) == .5
    assert Q.estimate_lambda(np.array([1., 3.]), 2., 1., 4.) == 2.
    assert Q.gini(np.ones(10)) == pytest.approx(0)
    assert Q.gini(np.array([0., 0., 0., 1.])) == pytest.approx(.75)


def test_the_development_table_loads_with_every_structure():
    t = Q.load_table()
    assert {c["structure"] for c in t} == set(Q.STRUCTURES)
    assert all(set(c["gain_points"]) == set(Q.ACTIONS) - {"no change"} for c in t)
