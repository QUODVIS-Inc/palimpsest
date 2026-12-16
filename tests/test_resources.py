"""PAL-24: resource-sensitive renewal executor and the statements made about it."""
import itertools
import math
import pathlib
import random
import sys

import pytest

from palimpsest.resources import (Batching, Item, commit_times, document_items, finish_times, hash_tree_items,
                                  protected, timestamp_items, workload_ratio)

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal24  # noqa: E402


def test_nothing_is_protected_before_its_batch_commits():
    items = [Item(str(i), (1.0,)) for i in range(10)]
    c = commit_times(items, Batching(size=None, latency=2.0))
    assert c == [12.0] * 10
    assert protected(items, c, 12.0) == 0        # strictly before
    assert protected(items, c, 12.01) == 10


def test_a_partial_batch_protects_nothing():
    r = pal24.partial_batch()
    assert r["protected_single_batch_token_latency_1"] == 0
    assert r["protected_batches_of_10_token_latency_1"] == 90


def test_pipeline_against_an_independent_recurrence():
    rng = random.Random(1)
    for _ in range(500):
        jobs = [(rng.random(), rng.random()) for _ in range(rng.randint(1, 12))]
        # two-machine flow shop makespan as the longest monotone path
        want = max(sum(a for a, _ in jobs[:k + 1]) + sum(b for _, b in jobs[k:]) for k in range(len(jobs)))
        got = finish_times([Item(str(i), j) for i, j in enumerate(jobs)], pipelined=True)[-1]
        assert math.isclose(got, want)


def test_serial_single_batch_commit_does_not_depend_on_order():
    items = hash_tree_items([3.0, 1.0, 7.0, 2.0], 2.0, 5.0, per_object=0.1)
    times = {round(commit_times(list(p), Batching(size=None))[-1], 9) for p in itertools.permutations(items)}
    assert len(times) == 1


def test_pipelined_single_batch_commit_does_depend_on_order():
    r = pal24.serial_against_pipelined()
    assert r["io_heavy_first, serial"] == r["cpu_heavy_first, serial"]
    assert r["io_heavy_first, pipelined"] != r["cpu_heavy_first, pipelined"]


def test_timestamp_renewal_work_depends_on_the_existing_evidence_structure():
    one_each = timestamp_items([1] * 1000, evidence_read=1.0, per_record_update=0.0)
    shared = timestamp_items([1000], evidence_read=1.0, per_record_update=0.0)
    assert finish_times(one_each)[-1] == 1000 and finish_times(shared)[-1] == 1


def test_document_profiles():
    c1 = document_items([1.0, 1000.0], fixed=2.0, bandwidth=math.inf)
    c2 = document_items([1.0, 1000.0], fixed=2.0, bandwidth=100.0)
    assert c1[0].stages == c1[1].stages
    assert c2[1].stages[0] == pytest.approx(12.0)


def test_workload_ratio_edge_cases():
    items = [Item("a", (2.0,))]
    assert workload_ratio([], 5.0) is None and workload_ratio([], 0.0) is None
    assert workload_ratio(items, 0.0) == math.inf
    assert workload_ratio(items, 4.0) == 0.5


def test_workload_ratio_is_the_reciprocal_of_rho_for_equal_costs():
    for n, C, W in itertools.product((1, 7, 150), (1, 3, 30), (1, 2, 8)):
        items = [Item(str(i), (1.0 / C,)) for i in range(n)]
        assert workload_ratio(items, W) == pytest.approx(1 / (C * W / n))


def test_same_lambda_different_outcomes():
    rows = pal24.same_lambda()
    assert {round(r["lambda"], 6) for r in rows} == {1.0}
    assert [r["protected"] for r in rows] == [100, 0, 49, 99, 70]


def test_theorem_I5_against_every_permutation():
    """Agreeable costs: LEF equals the best of all n! orders, for every break time tried, with one fixed order."""
    rng = random.Random(5)
    for _ in range(400):
        m = rng.randint(2, 6)
        costs = sorted(rng.randint(1, 6) / 2 for _ in range(m))
        expiries = sorted((rng.randint(2, 15) for _ in range(m)), reverse=True)
        records = list(zip(costs, expiries))
        start = rng.randint(0, 4) / 2
        for z in (2.25, 4.75, 7.25, 11.25):
            best = 0
            for perm in itertools.permutations(records):
                t, k = start, 0
                for p, e in perm:
                    t += p
                    k += e > z and t < z
                best = max(best, k)
            assert pal24.lef_count(records, start, z) == best == pal24.optimum_count(records, start, z)


def test_without_agreeability_no_order_is_optimal_for_every_break_time():
    cases = pal24.counterexamples()["no_order_is_optimal_for_every_break_time"]["cases"]
    winners = [max(c["at_risk_protected_by_order"], key=c["at_risk_protected_by_order"].get) for c in cases]
    assert winners == ["BA", "AB"]


@pytest.mark.parametrize("row", pal24.counterexamples()["lef_ratio"], ids=lambda r: str(r["small_records"]))
def test_lef_can_be_worse_by_any_factor(row):
    assert row["latest_expiration_first"] == 1 and row["optimum"] == row["small_records"]
