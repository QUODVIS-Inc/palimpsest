"""Environment families for H2 and H3.

A *family* is a structural way the world can differ, not a seed. Holding out seeds tests nothing about
generalisation: the generator is the same, so a held-out seed is a draw from a distribution the design
already saw. Holding out a family asks whether a procedure tuned where peers never upgrade still works where
they upgrade late, or where load and backups rise together.

Families are listed in `docs/PREREGISTRATION.md` with which are exploratory and which are held for
confirmation. Nothing here reads an outcome.
"""
import hashlib
import json
import random
from dataclasses import replace

from .oracle import Case

SEED = 20261215
HORIZON = 60
CREATE_YEARS = tuple(range(15))
RECORDS_PER_YEAR = 10

EXPLORATORY = ("steady", "early-break")
CONFIRMATION = ("staged-upgrade", "late-upgrade", "correlated-load", "no-break")
FAMILIES = EXPLORATORY + CONFIRMATION


def _support(family, rng):
    """Share of peers able to do post-quantum key establishment, by year. An assumption, swept by family."""
    if family == "staged-upgrade":
        start, step = rng.choice([2, 3, 4]), rng.choice([0.1, 0.2, 0.3])
        return tuple(min(1.0, max(0.0, (y - start) * step)) for y in range(HORIZON))
    if family == "late-upgrade":
        t = rng.choice([7, 8, 9])
        return tuple(0.0 if y < t else min(1.0, 0.4 * (y - t + 1)) for y in range(HORIZON))
    base = rng.choice([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    return tuple(base for _ in range(HORIZON))


def environment(family, i):
    """One environment of a family. Deterministic in (family, i)."""
    rng = random.Random(int(hashlib.blake2b(f"{SEED}:{family}:{i}".encode(), digest_size=8).hexdigest(), 16))
    if family == "early-break":
        zx = rng.randrange(0, HORIZON // 3)
        zm = rng.choice([None, rng.randrange(0, HORIZON // 3)])
    elif family == "no-break":
        zx = zm = None
    else:
        zx = rng.choice([None] + list(range(4, 30)))
        zm = rng.choice([None, None, rng.randrange(6, 40)])
    create = CREATE_YEARS
    backups = tuple(sorted(rng.sample(range(HORIZON // 2), rng.choice([0, 1, 2, 3]))))
    if family == "correlated-load":
        create = tuple(range(20))                       # intake runs longer
        backups = tuple(sorted(set(backups) | set(range(10, 20, 2))))
    case = Case(create_years=create, records_per_year=RECORDS_PER_YEAR,
                sensitivity_years=rng.choice([5, 8, 10, 20]),
                breaks={"x25519": zx, "ml-kem-768": zm},
                advisory_lead=rng.choice([-2, 0, 3, 5]),
                capacity_per_year=rng.choice([1, 3, 10, 30, 150]),
                transit=rng.random() < 0.8, backup_years=backups,
                horizon=HORIZON, peer_support=_support(family, rng),
                on_incompatible=rng.choice(["downgrade", "refuse"]))
    return case


def observable(case):
    """What a selection procedure may see at the decision date. No future event, no realised outcome."""
    return {"create_years": case.create_years, "records_per_year": case.records_per_year,
            "sensitivity_years": case.sensitivity_years, "breaks": dict(case.breaks),
            "advisory_lead": case.advisory_lead, "capacity_per_year": case.capacity_per_year,
            "transit": case.transit, "backup_years": case.backup_years, "horizon": case.horizon,
            "peer_support": case.peer_support, "on_incompatible": case.on_incompatible}


def rebuild(obs):
    """A Case from an observable summary alone, so a selector cannot reach anything it was not given."""
    return Case(**obs)


def manifest(counts):
    """A hash over exactly which environments are in the run, so a later reader can check the split."""
    items = [[f, i, observable(environment(f, i))] for f in sorted(counts) for i in range(counts[f])]
    blob = json.dumps(items, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode()).hexdigest()
