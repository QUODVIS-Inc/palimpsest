"""PAL-23: Theorem I4 (latest-expiration-first) and the counterexamples that bound it."""
import itertools
import json
import pathlib
import random
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal23  # noqa: E402

LEF = pal23.POLICIES["latest-expiration-first"]
STORED = json.loads((ROOT / "results" / "pal23.json").read_text())


def brute_force(records, years, C, z):
    """Every schedule, with no reference to flows or priorities."""
    best = 0
    slots = [y for y in years for _ in range(C)]
    for choice in itertools.product([None] + sorted(set(slots)), repeat=len(records)):
        if any(choice.count(y) > C for y in set(slots)):
            continue
        if any(y is not None and y < records[i][0] for i, y in enumerate(choice)):
            continue
        done = {i: y for i, y in enumerate(choice) if y is not None}
        best = max(best, pal23.outcome(records, done, z))
    return best


def small_random(n, seed):
    rng = random.Random(seed)
    for _ in range(n):
        records = []
        for _ in range(rng.randint(1, 6)):
            c = rng.randint(0, 3)
            records.append((c, c + rng.randint(1, 7)))
        z = rng.randint(4, 9)
        years = tuple(sorted(rng.sample(range(z), rng.randint(1, 3))))
        yield records, years, rng.randint(1, 2), z


def test_max_flow_equals_brute_force():
    for inst in small_random(1500, 1):
        assert pal23.max_flow_optimum(*inst) == brute_force(*inst), inst


def test_latest_expiration_first_equals_brute_force():
    for records, years, C, z in small_random(1500, 2):
        done = pal23.schedule(records, years, C, z, LEF)
        assert pal23.outcome(records, done, z) == brute_force(records, years, C, z)


def test_one_schedule_is_optimal_for_every_break_year():
    """The quantifier order in the theorem: the schedule is fixed first, the break year is chosen afterwards."""
    for records, years, C, _ in small_random(600, 3):
        done = pal23.schedule(records, years, C, None, LEF)
        for z in range(max(c for c, _ in records) + 1, 12):
            assert pal23.outcome(records, done, z) == brute_force(records, years, C, z)


def test_policy_does_not_read_the_break_year():
    assert len({LEF((0, 7), z) for z in range(50)}) == 1


@pytest.mark.parametrize("policy", ["oldest-first", "newest-first", "earliest-expiration-first"])
def test_stored_smallest_counterexamples_are_counterexamples(policy):
    ce = STORED["exhaustive"]["policies"][policy]["smallest_counterexample"]
    records = [(r["created"], r["expires"]) for r in ce["records"]]
    years, C, z = tuple(ce["renewal_years"]), ce["capacity"], ce["break_year"]
    done = pal23.schedule(records, years, C, z, pal23.POLICIES[policy], policy == "earliest-expiration-first")
    assert pal23.outcome(records, done, z) == ce["kept"] < brute_force(records, years, C, z) == ce["optimum"]


def test_stored_counts():
    ex = STORED["exhaustive"]
    assert ex["instances"] == 325376
    assert ex["policies"]["latest-expiration-first"]["instances_below_optimum"] == 0
    r = STORED["randomised"]["policies"]
    assert r["latest-expiration-first"]["retained_records"] == STORED["randomised"]["optimum_records"]


def test_post_break_records_break_the_theorem():
    def kept(z, renewed):
        rec = [(0, 10), (2, 3)]
        def ok(i):
            c, e = rec[i]
            if c >= z:
                return renewed == i and c == 2
            return e <= z or (renewed == i and 2 < z)
        return ok(0) + ok(1)
    for case in STORED["assumption_counterexamples"]["post_break_record"]["cases"]:
        assert {str(i): int(kept(case["break_year"], i)) for i in (0, 1)} == case["kept_if_renewing"]


def test_unequal_values_admit_no_oblivious_optimum():
    ce = STORED["assumption_counterexamples"]["unequal_values"]
    best_choice = []
    for case in ce["cases"]:
        z = case["break_year"]
        got = {str(i): sum(r["value"] for j, r in enumerate(ce["records"]) if r["expires"] <= z or j == i)
               for i in (0, 1)}
        assert got == case["value_kept_if_renewing"]
        best_choice.append(max(got, key=got.get))
    assert best_choice == ["0", "1"]


def test_unequal_costs_fail_with_the_break_year_known():
    ce = STORED["assumption_counterexamples"]["unequal_costs"]
    recs, C = ce["records"], ce["capacity"]
    best = max(len(s) for k in range(len(recs) + 1) for s in itertools.combinations(recs, k)
               if sum(r["cost"] for r in s) <= C)
    served, left = 0, C
    for r in sorted(recs, key=lambda r: -r["expires"]):
        if r["cost"] <= left:
            served, left = served + 1, left - r["cost"]
    assert (served, best) == (1, 2)
