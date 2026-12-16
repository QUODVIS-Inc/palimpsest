"""PAL-51, PAL-52: the order-invariance proposition and one small instance per assumption that can be dropped.

Proposition and discussion: docs/COMMITMENT_PROPOSITION.md, docs/EVIDENCE_SCOPE.md.
"""
import heapq
import itertools
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import regime as R  # noqa: E402


def protected(commit, z):
    return sum(c < z for c in commit)


@pytest.mark.parametrize("tau", [0., 2.5])
@pytest.mark.parametrize("z", [5., 14.999, 15., 15.001, 17.6, 30.])
def test_under_all_assumptions_every_order_protects_the_same_number(tau, z):
    t = np.array([1., 2., 4., 8.])
    counts = {protected(R.commit_times(np.array(p), t, "G4", tau), z) for p in itertools.permutations(range(4))}
    assert len(counts) == 1 and counts <= {0, 4}


def test_without_a_common_commitment_event_order_matters():
    t = np.array([1., 10.])
    assert protected(R.commit_times(np.array([0, 1]), t), 5.) == 1
    assert protected(R.commit_times(np.array([1, 0]), t), 5.) == 0


def test_with_order_dependent_setup_time_order_matters():
    medium = {"a1": "a", "a2": "a", "b": "b"}

    def finish(order):
        return len(order) + 5 * sum(medium[x] != medium[y] for x, y in zip(order, order[1:]))

    assert finish(["a1", "a2", "b"]) == 8 and finish(["a1", "b", "a2"]) == 13


def test_with_cache_dependent_cost_order_matters():
    block = {"x": 1, "x-copy": 1, "y": 2}

    def finish(order):              # one-block cache: 4 on a miss, 1 on a hit
        total, held = 0, None
        for o in order:
            total += 1 if block[o] == held else 4
            held = block[o]
        return total

    assert finish(["x", "x-copy", "y"]) == 9 and finish(["x", "y", "x-copy"]) == 12


def test_with_arrivals_admitted_by_a_moving_scan_order_matters():
    size = {"A": 2., "B": 10., "X": 5.}

    def finish(order, arrives=3.):
        """X appears at time 3. The queue stays open for new objects until its last object has been started."""
        last_start = size[order[0]]
        jobs = [*order, "X"] if arrives < last_start else list(order)
        return sum(size[j] for j in jobs)

    assert finish(["A", "B"]) == 12 and finish(["B", "A"]) == 17


def test_with_expiry_based_skipping_order_matters():
    t, expiry = np.array([10., 1.]), np.array([100., 5.])
    a = R.gantt_skip(np.array([0, 1]), t, expiry)
    b = R.gantt_skip(np.array([1, 0]), t, expiry)
    assert a[np.isfinite(a)].max() == 10 and b[np.isfinite(b)].max() == 11


def test_with_order_dependent_failures_order_matters():
    def finish(order, outage=5.):
        clock = 0.
        for p in order:
            if clock < outage < clock + p:      # a job interrupted by the outage starts again after it
                clock = outage
            clock += p
        return clock

    assert finish([4., 2.]) == 7 and finish([2., 4.]) == 9


def test_with_parallel_workers_order_matters_through_the_makespan():
    def makespan(order, workers=2):
        free = [0.] * workers
        for p in order:
            heapq.heappush(free, heapq.heappop(free) + p)
        return max(free)

    assert makespan([3, 2, 2, 3, 2]) == 6 and makespan([3, 3, 2, 2, 2]) == 7


def test_if_the_objective_looks_at_partial_work_order_matters_although_completion_does_not():
    t = np.array([1., 10.])
    z = 5.

    def objects_hashed_before_break(order):
        return int((np.cumsum(t[list(order)]) < z).sum())

    assert protected(R.commit_times(np.array([0, 1]), t, "G4"), z) == protected(R.commit_times(np.array([1, 0]), t, "G4"), z) == 0
    assert objects_hashed_before_break([0, 1]) == 1 and objects_hashed_before_break([1, 0]) == 0


def test_an_independent_surviving_path_breaks_the_step_from_unfinished_renewal_to_lost_continuity():
    def continuity(paths, z):
        """paths: (time the underlying hash fails, time the renewal of this path commits)."""
        return any(fails > z or commits < z for fails, commits in paths)

    z, unfinished = 10., 15.
    assert not continuity([(z, unfinished)], z)
    assert continuity([(z, unfinished), (40., float("inf"))], z)
