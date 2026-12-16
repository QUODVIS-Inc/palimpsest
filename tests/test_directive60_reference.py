"""PAL-49: the reference-order estimator and the committed audit."""
import itertools
import json
import math
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import pal49 as P  # noqa: E402
import regime as R  # noqa: E402

OUT = json.loads((ROOT / "results" / "pal49.json").read_text())
OLD = json.loads((ROOT / "results" / "pal42.json").read_text())


def test_sampling_orders_estimates_the_exact_expectation():
    t = np.array([1., 2., 3., 5., 8., 13.])
    one, w = np.ones(6), float(t.sum() / 2)
    exact = np.mean([R.utility(R.commit_times(np.array(p), t), one, w) for p in itertools.permutations(range(6))])
    draws = np.array([R.utility(R.commit_times(np.random.default_rng([7, k]).permutation(6), t), one, w) for k in range(20000)])
    assert abs(draws.mean() - exact) < 4 * draws.std() / math.sqrt(len(draws))


@pytest.mark.parametrize("lam", P.LAMBDAS)
def test_fluid_limit_matches_numerical_integration(lam):
    z = .5 + (np.arange(2_000_000) + .5) / 2_000_000
    assert P.fluid(lam) == pytest.approx(np.minimum(1, z / lam).mean(), abs=1e-9)


@pytest.mark.parametrize("cell", OUT["per_object_and_batch"], ids=lambda c: f"{c['profile']}-{c['structure']}-{c['lambda']}")
def test_seed_53_reproduces_the_committed_pal42_gain(cell):
    old = next(c for c in OLD["cells"] if (c["profile"], c["lambda"], c["structure"]) == (cell["profile"], cell["lambda"], cell["structure"]))
    assert cell["seed53"]["gain_points"] == pytest.approx(old["gain_points"], abs=1e-9)


def test_the_historical_unit_order_reproduces_the_committed_25_percent():
    old = next(c for c in OLD["cells"] if c["structure"] == "G2" and c["profile"] == "host" and c["lambda"] == 2)
    new = next(c for c in OUT["fixed_units"] if c["profile"] == "host" and c["lambda"] == 2)
    assert new["historical_single_draw_utility"] == pytest.approx(old["u1"]["between random, within random"], abs=1e-12)
    assert new["rule_utility"]["time per file first"] == pytest.approx(old["u1"]["between time-per-file, within random"], abs=1e-12)


def test_the_order_of_members_inside_a_fixed_unit_does_not_matter():
    group = np.array([0, 0, 0, 1, 1])
    t = np.array([3., 1., 2., 4., 6.])
    key = np.array([0., 1.])
    a = R.commit_times(R.contiguous(group, key, np.arange(5)), t, "G2", 0., group)
    b = R.commit_times(R.contiguous(group, key, -np.arange(5)), t, "G2", 0., group)
    assert np.allclose(a, b)


def test_every_cell_reports_the_required_summaries_over_2000_orders():
    assert OUT["orders"] == 2000
    for c in OUT["per_object_and_batch"] + OUT["fixed_units"]:
        assert {"mean", "sd", "median", "p025", "p975"} <= c["gain_points"].keys()


def test_best_size_free_is_the_maximum_of_the_listed_orders():
    for c in OUT["per_object_and_batch"]:
        d = c["size_free_deterministic_utility"]
        assert len(d) == 5 and c["best_size_free"]["utility"] == max(d.values())
