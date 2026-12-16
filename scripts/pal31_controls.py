#!/usr/bin/env python3
"""PAL-31: controlled pairs A-G and an exact information bound. Writes results/pal31_controls.json.

    python scripts/pal31_controls.py

The pairs are constructed by hand. They show that each distinction *can* change the answer and carry no information
about how often it does.
"""
import itertools
import json
import pathlib
import sys
from fractions import Fraction as F

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from palimpsest.resources import Batching, Item, commit_times, protected  # noqa: E402


def saved(costs, z):
    items = [Item(str(i), (c,)) for i, c in enumerate(costs)]
    return protected(items, commit_times(items), z)


def serial_batches(n, size, wait, z):
    t, k = 0, 0
    for i in range(0, n, size):
        b = min(size, n - i)
        t += b + wait
        k += b if t < z else 0
    return k


def capacity_profile(n, rate_of_year, z):
    """Records done strictly before integer year z, with rate_of_year(y) records finished by the end of year y."""
    return min(n, sum(rate_of_year(y) for y in range(z)))


def pairs():
    out = []
    equal, skew = [1.0] * 100, [0.1] * 90 + [9.1] * 10
    out.append({"id": "A", "held_fixed": "100 records, 100 time units of work, same retention, break at 50.5",
                "varied": "size distribution; large records first", "outcome": "records protected",
                "left": {"all equal": saved(equal[::-1], 50.5)}, "right": {"10 large first": saved(skew[::-1], 50.5)},
                "right_reordered": {"same records, small first": saved(skew, 50.5)}})
    out.append({"id": "B", "held_fixed": "100 bytes at 1 byte per time unit, 0.01 overhead per object, break at 120",
                "varied": "number of objects", "outcome": "share of bytes protected",
                "left": {"100 objects": saved([1.01] * 100, 120) / 100},
                "right": {"10,000 objects": saved([0.02] * 10_000, 120) / 10_000}})
    out.append({"id": "C", "held_fixed": "100 records of 1 time unit, 2 units of blocking wait per batch, break at 125.5",
                "varied": "batch size", "outcome": "records protected",
                "left": {"batches of 5": serial_batches(100, 5, 2, 125.5)},
                "right": {"batches of 50": serial_batches(100, 50, 2, 125.5)}})
    out.append({"id": "D", "held_fixed": "100 records, 100 units of capacity over 100 years, break in year 60",
                "varied": "when the capacity is available", "outcome": "records protected",
                "left": {"1 per year": capacity_profile(100, lambda y: 1, 60)},
                "right": {"none for 50 years, then 2 per year": capacity_profile(100, lambda y: 0 if y < 50 else 2, 60)}})
    out.append({"id": "E", "held_fixed": "advisory in year 10, break in year 100, 100 records at 1 per year",
                "varied": "year the timestamp service is ready", "outcome": "records protected",
                "left": {"ready in year 10": capacity_profile(100, lambda y: int(y >= 10), 100)},
                "right": {"ready in year 60": capacity_profile(100, lambda y: int(y >= 60), 100)}})
    a, b = [50] * 100, [10] * 50 + [90] * 50
    out.append({"id": "F", "held_fixed": "100 records, mean retention end 50, break at 60",
                "varied": "distribution of retention ends", "outcome": "records at risk (None: nothing to renew)",
                "left": {"all end at 50": sum(e > 60 for e in a) or None}, "right": {"half at 10, half at 90": sum(e > 60 for e in b)}})

    def with_arrivals(releases, z):
        t, k = 0.0, 0
        for r in releases:
            t = max(t, r) + 1
            k += t < z
        return k
    out.append({"id": "G", "held_fixed": "100 records of 1 time unit, break just after 100, lambda = 1",
                "varied": "arrival times", "outcome": "records protected",
                "left": {"all present": with_arrivals([0] * 100, 100.001)},
                "right": {"half arrive at 80": with_arrivals([0] * 50 + [80] * 50, 100.001)}})
    return out


def size_blind_expectation(m):
    """m records of cost 1 and m records that cannot finish inside the window (cost W + 1, W = m + 1/2).

    A policy that does not observe sizes processes records non-preemptively in an order that may depend on anything it
    has seen. Its expected count under a uniformly random placement of the large records is computed exactly, over all
    C(2m, m) placements, for every fixed order (they all give the same value).
    """
    window = F(2 * m + 1, 2)
    placements = list(itertools.combinations(range(2 * m), m))
    total = 0
    for large in placements:
        t, k = F(0), 0
        for pos in range(2 * m):
            t += window + 1 if pos in large else 1
            if t >= window:
                break
            k += 1
        total += k
    return F(total, len(placements))


def best_adaptive(m):
    """Value of the best adaptive size-blind policy, by dynamic programming over what has been observed.

    State: (small records left, large records left). Every unstarted record is exchangeable, and the first large record
    started ends the game, so the next record is small with probability s / (s + l) whichever record is chosen.
    """
    def value(s, l):
        if s == 0:
            return F(0)
        return F(s, s + l) * (1 + value(s - 1, l))
    return value(m, m)


def main():
    out = {"pairs": pairs(), "information_bound": []}
    for m in range(1, 9):
        e = size_blind_expectation(m)
        out["information_bound"].append({"m": m, "records": 2 * m, "size_aware": m, "size_blind_expected": str(e),
                                         "best_adaptive_size_blind": str(best_adaptive(m)), "formula_m_over_m_plus_1": str(F(m, m + 1))})
    (ROOT / "results" / "pal31_controls.json").write_text(json.dumps(out, indent=1) + "\n")
    for p in out["pairs"]:
        print({k: v for k, v in p.items() if k in ("id", "left", "right", "right_reordered")})
    for r in out["information_bound"]:
        print(r)


if __name__ == "__main__":
    main()
