#!/usr/bin/env python3
"""PAL-24: what each renewal profile implies, on small exact examples. Writes results/pal24.json.

    python scripts/pal24.py

Every parameter here is a synthetic assumption (class D). The outputs show which distinctions can change an answer;
they say nothing about how large anything is in a real archive. Time unit: days.
"""
import itertools
import json
import math
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from palimpsest.resources import (Batching, Item, commit_times, document_items, hash_tree_items,  # noqa: E402
                                  protected, timestamp_items, workload_ratio)


def saved(items, z, batching=Batching(), pipelined=False, start=0.0):
    return protected(items, commit_times(items, batching, start, pipelined), z)


def evidence_structure():
    """Profile A: the same million records, different existing evidence structures."""
    out, n = [], 1_000_000
    read, update = 2e-7, 2e-8      # days per evidence read, days per record update
    for per_timestamp in (1, 100, 10_000, 1_000_000):
        items = timestamp_items([per_timestamp] * (n // per_timestamp), read, update)
        t = commit_times(items, Batching(size=None, overhead=0.01, latency=0.001))[-1]
        out.append({"records": n, "records_per_existing_timestamp": per_timestamp, "evidence_reads": len(items),
                    "days_to_commit_single_batch": round(t, 6)})
    return out


def batch_size_and_order():
    """When does order matter? 120 equal items in 120 days, break at day 80.5; value of best minus worst order."""
    groups = [1] * 60 + [9] * 60          # items that protect 1 record and items that protect 9
    out = []
    for size in (1, 10, 30, 60, 120):
        row = {"batch_size": size}
        for name, gs in (("small_groups_first", groups), ("large_groups_first", groups[::-1])):
            items = [Item(str(i), (1.0,), g) for i, g in enumerate(gs)]
            row[name] = saved(items, 80.5, Batching(size=size))
        out.append(row)
    return {"records": 600, "items": 120, "break_at": 80.5, "rows": out}


def serial_against_pipelined():
    """Profile B: the same 40 objects, I/O and CPU serial or overlapped, and two orders."""
    a = hash_tree_items([100.0] * 20, read_bandwidth=100.0, hash_throughput=400.0)      # 1.0 read, 0.25 hash
    b = [Item(f"cpu{i}", (0.25, 1.0)) for i in range(20)]                               # CPU-heavy format
    out = {}
    for order, items in (("io_heavy_first", a + b), ("cpu_heavy_first", b + a)):
        for pipe in (False, True):
            t = commit_times(items, Batching(size=None), pipelined=pipe)[-1]
            out[f"{order}, {'pipelined' if pipe else 'serial'}"] = round(t, 6)
    return out


def partial_batch():
    """Profile B: all objects hashed, token not yet obtained."""
    items = hash_tree_items([10.0] * 100, read_bandwidth=20.0, hash_throughput=20.0)    # 1 day per object, serial
    return {"objects": 100, "all_hashed_by_day": 100.0, "break_at_day": 100.5,
            "protected_single_batch_token_latency_1": saved(items, 100.5, Batching(size=None, latency=1.0)),
            "protected_batches_of_10_token_latency_1": saved(items, 100.5, Batching(size=10, latency=1.0))}


def same_lambda():
    """Four archives with lambda = 1 exactly and very different outcomes. Window [0, 100), 100 records."""
    z = 100.0 + 1e-9
    unit = [Item(str(i), (1.0,)) for i in range(100)]
    out = [{"name": "equal cost, all present, commit per record", "lambda": workload_ratio(unit, 100.0),
            "protected": saved(unit, z)}]
    out.append({"name": "equal cost, all present, one batch, token takes 1 day", "lambda": workload_ratio(unit, 100.0),
                "protected": saved(unit, z, Batching(size=None, latency=1.0))})
    skew = [Item("big", (99.01,))] + [Item(str(i), (0.01,)) for i in range(99)]
    out.append({"name": "same total work in one large and 99 small objects, large first",
                "lambda": round(workload_ratio(skew, 100.0), 9), "protected": saved(skew, 99.5)})
    out.append({"name": "same objects, small first", "lambda": round(workload_ratio(skew, 100.0), 9),
                "protected": saved(skew[::-1], 99.5)})
    # release times (Corollary I2.2): half the records exist only from day 80
    t, k = 0.0, 0
    for release in [0.0] * 50 + [80.0] * 50:
        t = max(t, release) + 1.0
        k += t < z
    out.append({"name": "equal cost, half the records arrive on day 80", "lambda": workload_ratio(unit, 100.0),
                "protected": k})
    return out


def best_count(costs, budget):
    k = 0
    for c in sorted(costs):
        if c > budget:
            break
        budget -= c
        k += 1
    return k


def lef_count(records, start, z):
    t, k = start, 0
    for p, e in sorted(records, key=lambda r: (-r[1], r[0])):
        t += p
        if e > z and t < z:
            k += 1
    return k


def optimum_count(records, start, z):
    """Most at-risk records that can finish strictly before z, knowing z: shortest first."""
    t, k = start, 0
    for p in sorted(p for p, e in records if e > z):
        t += p
        if t < z:
            k += 1
    return k


def agreeable_check(n=40_000, seed=24):
    """Theorem I5: LEF against the known-z optimum, with and without the agreeability condition."""
    rng = random.Random(seed)
    res = {"agreeable": [0, 0], "unrestricted": [0, 0]}
    for _ in range(n):
        m = rng.randint(2, 12)
        costs = [rng.randint(1, 8) / 4 for _ in range(m)]
        expiries = [rng.randint(2, 24) for _ in range(m)]
        z = rng.randint(2, 20)
        start = rng.randint(0, 6) / 2
        for kind in res:
            if kind == "agreeable":
                records = list(zip(sorted(costs), sorted(expiries, reverse=True)))
            else:
                records = list(zip(costs, expiries))
            lef, opt = lef_count(records, start, z), optimum_count(records, start, z)
            assert lef <= opt
            res[kind][0] += 1
            res[kind][1] += lef < opt
    return {"seed": seed, **{k: {"instances": a, "lef_below_optimum": b} for k, (a, b) in res.items()}}


def counterexamples():
    out = {}
    recs, start = [(2.0, 10), (1.0, 6)], 4.5
    cases = []
    for z in (5.9, 7.0):
        got = {}
        for perm in itertools.permutations(range(2)):
            t, k = start, 0
            for i in perm:
                t += recs[i][0]
                k += recs[i][1] > z and t < z
            got["".join("AB"[i] for i in perm)] = k
        cases.append({"break_at": z, "at_risk_protected_by_order": got})
    out["no_order_is_optimal_for_every_break_time"] = {
        "start": start, "records": {"A": {"cost": 2.0, "expires": 10}, "B": {"cost": 1.0, "expires": 6}}, "cases": cases}
    out["lef_ratio"] = []
    for n in (2, 4, 8):
        recs = [(float(n), 10)] + [(1.0, 9)] * n
        out["lef_ratio"].append({"small_records": n, "break_at": n + 0.5, "latest_expiration_first": lef_count(recs, 0.0, n + 0.5),
                                 "optimum": optimum_count(recs, 0.0, n + 0.5)})
    return out


def main():
    out = {"evidence_structure": evidence_structure(), "batch_size_and_order": batch_size_and_order(),
           "serial_against_pipelined": serial_against_pipelined(), "partial_batch": partial_batch(),
           "same_lambda": same_lambda(), "agreeable": agreeable_check(), "counterexamples": counterexamples()}
    (ROOT / "results" / "pal24.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
