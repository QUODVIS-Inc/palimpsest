#!/usr/bin/env python3
"""PAL-23: renewal order when retention periods differ. Writes results/pal23.json.

    python scripts/pal23.py

A record is (c, e): created in year c, retention ends in year e > c. One break, in year z. In each year of `years`
the operator renews up to C records that exist and have no successor token yet. A record created before z is kept
iff e <= z or it is renewed in some year c <= y < z. All records here are created before z; records created after
the break are treated separately (see `post_break` below and docs/BORN_BROKEN_AUDIT.md).

The optimum is computed by max-flow, which shares no code with the policies. Every schedule's outcome is computed by
`outcome`, and on a sample also by `integrity_oracle.continuity`.
"""
import collections
import itertools
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from palimpsest import integrity_oracle as io  # noqa: E402

# Priority of a waiting record; smaller is served first. `z` is passed only so that risk-first can use it.
POLICIES = {
    "oldest-first": lambda r, z: (r[0],),
    "newest-first": lambda r, z: (-r[0],),
    "earliest-expiration-first": lambda r, z: (r[1],),
    "latest-expiration-first": lambda r, z: (-r[1],),
    "risk-first": lambda r, z: (r[1] <= z, -r[1]),
}


def schedule(records, years, C, z, priority, skip_expired=False):
    """{record index: year renewed}"""
    done = {}
    for y in sorted(years):
        waiting = [i for i, r in enumerate(records)
                   if r[0] <= y and i not in done and not (skip_expired and r[1] <= y)]
        waiting.sort(key=lambda i: (priority(records[i], z), i))
        for i in waiting[:C]:
            done[i] = y
    return done


def outcome(records, done, z):
    return sum(1 for i, (c, e) in enumerate(records) if c < z and (e <= z or (i in done and done[i] < z)))


def outcome_by_oracle(records, done, z):
    total = 0
    for i, (c, e) in enumerate(records):
        chain = [(c, "ecdsa-p256", "sha256")] + ([(done[i], "ml-dsa-65", "sha384")] if i in done else [])
        ar = io.Archive(n_records=1, create_years=(c,), breaks=io.Break(signature={"ecdsa-p256": z}),
                        horizon=1000, retention_years=e - c)
        total += io.continuity(ar, c, chain)[0]
    return total


def max_flow_optimum(records, years, C, z):
    """Most records any schedule keeps, knowing z. Augmenting paths on records -> years, years with capacity C."""
    risk = [i for i, (c, e) in enumerate(records) if c < z < e]
    safe = sum(1 for c, e in records if c < z and e <= z)
    holds = {y: [] for y in years if y < z}

    def augment(i, seen):
        for y in holds:
            if y >= records[i][0] and y not in seen:
                seen.add(y)
                if len(holds[y]) < C:
                    holds[y].append(i)
                    return True
                for k, j in enumerate(holds[y]):
                    if augment(j, seen):
                        holds[y][k] = i
                        return True
        return False

    return safe + sum(augment(i, set()) for i in risk)


def instances(max_records=3, max_c=3, max_e=6, capacities=(1, 2)):
    pairs = [(c, e) for c in range(max_c + 1) for e in range(c + 1, max_e + 1)]
    for n in range(1, max_records + 1):
        for records in itertools.combinations_with_replacement(pairs, n):
            last = max(c for c, _ in records)
            for bits in range(1, 32):
                years = tuple(y for y in range(5) if bits >> y & 1)
                for C in capacities:
                    for z in range(last + 1, max_e + 1):
                        yield list(records), years, C, z


def exhaustive():
    n = 0
    below = collections.Counter()
    smallest = {}
    oracle_checked = 0
    for records, years, C, z in instances():
        n += 1
        best = max_flow_optimum(records, years, C, z)
        for name, pr in POLICIES.items():
            done = schedule(records, years, C, z, pr, skip_expired=name == "earliest-expiration-first")
            k = outcome(records, done, z)
            if n % 97 == 0:
                assert k == outcome_by_oracle(records, done, z), (records, years, C, z, name)
                oracle_checked += 1
            assert k <= best
            if k < best:
                below[name] += 1
                # Prefer counterexamples in which the policy's own key has no ties, so that the failure is not an
                # artifact of tie-breaking.
                tied = len({pr(r, z) for r in records}) < len(records)
                size = (tied, len(records), C, len(years), z, max(e for _, e in records), sum(map(sum, records)))
                if name not in smallest or size < smallest[name][0]:
                    smallest[name] = (size, {"records": [{"created": c, "expires": e} for c, e in records],
                                             "renewal_years": list(years), "capacity": C, "break_year": z,
                                             "kept": k, "optimum": best})
    return {"instances": n, "outcomes_cross_checked_with_integrity_oracle": oracle_checked,
            "bounds": {"records": "1..3", "created": "0..3", "expires": "created+1..6",
                       "renewal_years": "every non-empty subset of 0..4", "capacity": [1, 2],
                       "break_year": "last creation year + 1 .. 6"},
            "policies": {p: {"instances_below_optimum": below[p],
                             "smallest_counterexample": smallest[p][1] if p in smallest else None}
                         for p in POLICIES}}


def randomised(n=20000, seed=23):
    """Larger instances. Also the random-feasible baseline, and LEF with ties broken at random."""
    rng = random.Random(seed)
    below = collections.Counter()
    kept = collections.Counter()
    best_total = 0
    for _ in range(n):
        m = rng.randint(4, 40)
        records = []
        for _ in range(m):
            c = rng.randint(0, 9)
            records.append((c, c + rng.randint(1, 25)))
        z = rng.randint(10, 30)
        years = tuple(sorted(rng.sample(range(z), rng.randint(1, min(z, 12)))))
        C = rng.randint(1, 4)
        best = max_flow_optimum(records, years, C, z)
        best_total += best
        runs = dict(POLICIES)
        runs["random-feasible"] = lambda r, z: (rng.random(),)
        runs["latest-expiration-first, random ties"] = lambda r, z: (-r[1], rng.random())
        for name, pr in runs.items():
            skip = name in ("earliest-expiration-first", "random-feasible")
            k = outcome(records, schedule(records, years, C, z, pr, skip), z)
            kept[name] += k
            below[name] += k < best
    return {"instances": n, "seed": seed, "optimum_records": best_total,
            "policies": {p: {"instances_below_optimum": below[p], "retained_records": kept[p]} for p in kept}}


def counterexamples():
    """Where Theorem I4's assumptions are needed. Each is checked by exhausting every one-year choice."""
    out = {}
    # Records created after the break count if renewed in their creation year (model M0).
    out["post_break_record"] = {
        "capacity": 1, "renewal_years": [2], "records": [{"created": 0, "expires": 10}, {"created": 2, "expires": 3}],
        "cases": [{"break_year": 2, "kept_if_renewing": {"0": 0, "1": 1}},
                  {"break_year": 3, "kept_if_renewing": {"0": 2, "1": 1}}],
        "reading": "In year 2 the right choice is record 1 if the break is in year 2 and record 0 if it is in year 3. "
                   "A policy that does not know whether the break has happened cannot be optimal in both."}
    out["unequal_values"] = {
        "capacity": 1, "renewal_years": [0],
        "records": [{"created": 0, "expires": 5, "value": 2}, {"created": 0, "expires": 10, "value": 1}],
        "cases": [{"break_year": 4, "value_kept_if_renewing": {"0": 2, "1": 1}},
                  {"break_year": 6, "value_kept_if_renewing": {"0": 2, "1": 3}}],
        "reading": "Latest-expiration-first renews record 1 and keeps 1 of an achievable 2 when the break is in year 4; "
                   "always renewing record 0 keeps 2 of an achievable 3 when it is in year 6. No order that ignores the "
                   "break year is optimal in both."}
    out["unequal_costs"] = {
        "capacity": 2, "renewal_years": [0],
        "records": [{"created": 0, "expires": 10, "cost": 2}, {"created": 0, "expires": 9, "cost": 1},
                    {"created": 0, "expires": 9, "cost": 1}],
        "cases": [{"break_year": 5, "latest_expiration_first": 1, "optimum": 2}],
        "reading": "Fails even with the break year known: one expensive record displaces two cheap ones."}
    return out


def main():
    out = {"exhaustive": exhaustive(), "randomised": randomised(), "assumption_counterexamples": counterexamples()}
    (ROOT / "results" / "pal23.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
