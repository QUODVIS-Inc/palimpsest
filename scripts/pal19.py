#!/usr/bin/env python3
"""How much the renewal order matters, on a fully enumerated grid. Writes results/pal19.json.

    python scripts/pal19.py
"""
import itertools
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from palimpsest import integrity_oracle as io  # noqa: E402

GRID = {"break_year": tuple(range(2, 31, 2)), "lead": (1, 2, 3, 5, 8, 12), "capacity": (1, 3, 10, 30),
        "tsa_lag": (0, 2, 4), "retention": (5, 10, 20)}
POLICIES = ("on-warning", "deadline-5")
COHORTS, PER_YEAR = 15, 10


def kept(order, policy, z, lead, C, lag, R):
    ar = io.Archive(n_records=COHORTS * PER_YEAR, create_years=tuple(range(COHORTS)),
                    breaks=io.Break(signature={"ecdsa-p256": z}), horizon=60, retention_years=R,
                    advisory_lead=lead, capacity_per_year=C, tsa_lag=lag, order=order)
    return round(io.analytic_exact(ar, policy) * COHORTS * PER_YEAR)


def main():
    out = {"grid": {k: list(v) for k, v in GRID.items()}, "cohorts": COHORTS, "records_per_cohort": PER_YEAR,
           "information": {"oldest-first": "creation year", "newest-first": "creation year",
                           "risk-first": "creation year, retention period, break year"}, "policies": {}}
    n = COHORTS * PER_YEAR
    for policy in POLICIES:
        cells = list(itertools.product(*GRID.values()))
        k = {o: [kept(o, policy, *c) for c in cells] for o in io.ORDERS}
        row = {"conditions": len(cells), "mean_kept": {o: sum(v) / (n * len(cells)) for o, v in k.items()}}
        gaps = [b - a for a, b in zip(k["oldest-first"], k["risk-first"])]
        worst = max(range(len(cells)), key=lambda i: gaps[i])
        row["oldest_first_below_optimum"] = sum(g > 0 for g in gaps)
        row["oldest_first_above_optimum"] = sum(g < 0 for g in gaps)
        row["newest_first_differs_from_risk_first"] = sum(a != b for a, b in zip(k["newest-first"], k["risk-first"]))
        row["max_gap"] = {"records": gaps[worst], "of": n, "at": dict(zip(GRID, cells[worst]))}
        out["policies"][policy] = row
    path = ROOT / "results" / "pal19.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
