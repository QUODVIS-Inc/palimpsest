"""Model checks for Directive 5.3 (PAL-39 to PAL-42)."""
import itertools
import pathlib
import sys

import pytest

np = pytest.importorskip("numpy")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

import pal31_calibrated as C  # noqa: E402
import pal39  # noqa: E402
import pal40  # noqa: E402
import pal42  # noqa: E402
import regime as R  # noqa: E402

INF = np.inf


def run(p, available, start, order=None):
    p = np.asarray(p, float)
    order = np.arange(len(p)) if order is None else np.asarray(order)
    return pal40.commits_available(order, p, np.full(len(p), INF), np.asarray(available, float), start)


# ------------------------------------------------------------------ PAL-40: the seven required cases
@pytest.mark.parametrize("seed", range(20))
def test_nothing_is_processed_before_it_is_created(seed):
    rng = np.random.default_rng(seed)
    p, created = rng.uniform(.01, .3, 60), rng.uniform(-5, 0, 60)
    c = run(p, created, -4., rng.permutation(60))
    assert np.all(c - p >= created - 1e-12)


def test_nothing_is_processed_before_the_resource_is_ready():
    created, ready = np.array([-9., -9., -9.]), -1.5
    c = run([1., 1., 1.], np.maximum(created, ready), -4.)
    assert c.tolist() == [-.5, .5, 1.5]


def test_an_empty_queue_idles_until_the_first_arrival():
    assert run([1., 1.], [3., 3.], 0.).tolist() == [4., 5.]


def test_an_arrival_during_processing_is_taken_next_and_does_not_preempt():
    c = run([5., 1., 1.], [0., 0., 2.], 0., order=[2, 0, 1])     # object 2 is best ranked but appears at t = 2
    assert c.tolist() == [5., 7., 6.]


def test_early_start_on_a_static_backlog_is_a_pure_shift():
    p = np.array([1., 2., 3.])
    assert np.allclose(run(p, [-99.] * 3, -2.), C.commits(np.arange(3), p, np.full(3, INF), start=-2.))


def test_early_start_on_a_growing_archive_gains_less_than_the_shift():
    p, created = np.array([1., 1., 1.]), np.array([-.5, -.5, -.5])
    old = C.commits(np.arange(3), p, np.full(3, INF), start=-4.)
    new = run(p, created, -4.)
    assert old.tolist() == [-3., -2., -1.] and new.tolist() == [.5, 1.5, 2.5]


def test_a_zero_window_protects_nothing():
    c = run([1., 1.], [0., 0.], 0.)
    assert R.utility(c, np.ones(2), 0.) == 0.


def test_without_creation_constraints_the_scheduler_equals_the_old_one_including_skips():
    rng = np.random.default_rng(1)
    for _ in range(50):
        p, e, o = rng.uniform(.1, 1, 30), rng.uniform(0, 8, 30), rng.permutation(30)
        assert np.allclose(pal40.commits_available(o, p, e, np.full(30, -99.), 0.), C.commits(o, p, e))


def test_tie_free_ranks_fix_the_deadlines_whatever_the_sort_does_with_equal_sizes():
    size = np.repeat([10., 20., 30.], 200)
    r = R.tie_free(size)
    assert r.tolist() == list(range(600))
    a = C.deadlines(np.random.default_rng(0), "B", r, None)
    b = C.deadlines(np.random.default_rng(0), "B", r.astype(float) * 7 + 3, None)
    assert np.array_equal(a, b)


# ------------------------------------------------------------------ PAL-42: commitment structures
def test_commit_times_by_structure():
    t, o = np.array([1., 2., 3., 4.]), np.arange(4)
    assert R.commit_times(o, t).tolist() == [1., 3., 6., 10.]
    assert R.commit_times(o, t, "G3:3").tolist() == [6., 6., 6., 10.]
    assert R.commit_times(o, t, "G3:2", tau=.5).tolist() == [3.5, 3.5, 11., 11.]
    assert R.commit_times(o, t, "G4").tolist() == [10.] * 4
    assert R.commit_times(o, t, "G2", group=np.array([7, 7, 7, 2])).tolist() == [6., 6., 6., 10.]


def test_g2_refuses_an_order_that_splits_a_group():
    with pytest.raises(ValueError):
        R.commit_times(np.array([0, 2, 1]), np.ones(3), "G2", group=np.array([0, 0, 1]))


def test_g4_without_skipping_is_order_invariant_exhaustively():
    t = np.array([.1, .7, 1.3, 2.9, 5.3, .31])
    values = {R.utility(R.commit_times(np.array(o), t, "G4"), np.ones(6), t.sum()) for o in itertools.permutations(range(6))}
    assert len(values) == 1


def test_g4_with_skipping_is_not_order_invariant():
    runs = pal42.skip_counterexample()["runs"]
    assert [r["long_retained_object_protected"] for r in runs] == [True, False]


def test_g2_is_invariant_to_the_order_inside_a_group():
    rng = np.random.default_rng(2)
    t, group = rng.uniform(.1, 2, 200), rng.integers(0, 17, 200)
    key = rng.permutation(17).astype(float)
    a = R.commit_times(R.contiguous(group, key, rng.random(200)), t, "G2", group=group)
    b = R.commit_times(R.contiguous(group, key, rng.random(200)), t, "G2", group=group)
    assert np.allclose(a, b)


@pytest.mark.parametrize("structure", ["G1", "G3:4", "G4"])
def test_no_object_commits_before_it_has_been_processed(structure):
    rng = np.random.default_rng(3)
    t, o = rng.uniform(.1, 2, 50), rng.permutation(50)
    own = np.empty(50)
    own[o] = np.cumsum(t[o])
    assert np.all(R.commit_times(o, t, structure) >= own - 1e-9)


def test_utility_is_strict_at_the_break():
    w = 2.
    z = R.GRID[0] * w
    assert R.utility(np.array([z]), np.ones(1), w) == pytest.approx(1 - 1 / R.QUANTILES)


# ------------------------------------------------------------------ PAL-39: no renormalisation
def test_experiment_c_scales_the_full_pass_with_the_object_count():
    sets = [np.array([1e3, 1e6])]
    a, b = 1e-4, 1e-9
    small, big = pal39.cell(sets, 1e6, a, b, 3600.), pal39.cell(sets, 1e8, a, b, 3600.)
    assert big["full_pass_s"] == pytest.approx(100 * small["full_pass_s"])
    assert big["lambda"] == pytest.approx(100 * small["lambda"])


def test_experiment_c_reports_no_gain_when_everything_finishes():
    c = pal39.cell([np.array([1e3, 1e6])], 2, 1e-4, 1e-9, 3600.)
    assert c["gain_points"] == 0 and c["whole_archive_done_before_earliest_break"]
