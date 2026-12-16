#!/usr/bin/env python3
"""PAL-16: the nine disagreements between the integrity closed form and the replay, and the check that there
are none left.

    python scripts/pal16.py              # writes results/pal16.json (about three minutes)
"""
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from palimpsest.integrity_oracle import Archive, Break, POLICIES, analytic_exact, evaluate  # noqa: E402

# The draws are part of the recorded result. They must not depend on `integrity_oracle.ORDERS`, which grows when
# an order is added: adding newest-first silently replaced all of them once (PAL-20).
ORDERS = ("oldest-first", "risk-first")


def original_sample(n=6000):
    """The sample behind the published 5,991/6,000: the generator of the Phase D test, run to 6,000 draws."""
    rng = random.Random(4)
    for k in range(n):
        z = rng.choice([None] + list(range(2, 41)))
        ar = Archive(n_records=rng.choice([30, 150, 300]), create_years=(0, 1, 2),
                     breaks=Break(signature={"ecdsa-p256": z}),
                     advisory_lead=rng.choice([-3, 0, 2, 5, 8, 12]),
                     capacity_per_year=rng.choice([1, 5, 10, 30, 75, 150, 300]),
                     tsa_lag=rng.choice([0, 2, 4]), retention_years=rng.choice([10, 20, 30, 40]),
                     order=rng.choice(ORDERS))
        yield k, ar, rng.choice(list(POLICIES))


def wide_sample(n, seed=20261216):
    """A wider space: gaps in intake, records born after the break, outages, hash breaks, uneven counts."""
    rng = random.Random(seed)
    for k in range(n):
        years = tuple(sorted(rng.sample(range(0, 15), rng.randint(1, 6))))
        z = rng.choice([None] + list(range(0, 30)))
        sig, h = {}, {}
        kind = rng.choice(["sig", "hash", "both"])
        if kind in ("sig", "both"):
            sig["ecdsa-p256"] = z
        if kind in ("hash", "both"):
            h["sha256"] = z if kind == "hash" or z is None else z + rng.randint(0, 6)
        outage = rng.choice([None, None, (a := rng.randint(0, 20), a + rng.randint(0, 6))])
        ar = Archive(n_records=rng.randint(len(years), 90), create_years=years, breaks=Break(sig, h),
                     horizon=60, retention_years=rng.randint(1, 45), advisory_lead=rng.randint(-5, 15),
                     capacity_per_year=rng.randint(0, 40), tsa_lag=rng.randint(0, 6), tsa_outage=outage,
                     order=rng.choice(ORDERS))
        yield k, ar, rng.choice(list(POLICIES))


def describe(k, ar, policy):
    return {"draw": k, "policy": policy, "order": ar.order, "n_records": ar.n_records,
            "create_years": list(ar.create_years), "break_year": ar.breaks.first(),
            "advisory_lead": ar.advisory_lead, "capacity": ar.capacity_per_year, "tsa_lag": ar.tsa_lag,
            "retention_years": ar.retention_years,
            "tsa_ready_year": (ar.breaks.first() - ar.advisory_lead + ar.tsa_lag) if ar.breaks.first() is not None else 0}


def main():
    orig = json.loads((ROOT / "tests" / "data" / "pal16_disagreements.json").read_text())
    out = {"published": orig, "after_fix": {}}
    for name, sample in (("original_6000", original_sample()), ("wide_200000", wide_sample(200_000))):
        n = bad = 0
        for k, ar, pol in sample:
            n += 1
            bad += abs(evaluate(ar, pol)["evidence_continuity"] - analytic_exact(ar, pol)) > 1e-12
        out["after_fix"][name] = {"conditions": n, "disagreements": bad}
        print(name, out["after_fix"][name], flush=True)
    (ROOT / "results" / "pal16.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
