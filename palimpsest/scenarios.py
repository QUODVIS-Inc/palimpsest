"""Seeded random scenario generator.

`generate(seed, n)` is deterministic. The public development set uses DEV_SEED.
The maintainers keep a held-out seed private and publish only its SHA-256
(HELDOUT_COMMITMENT) so that a later reveal can be checked.
"""
import hashlib
import random

from .algs import ECDSA, MLDSA
from .model import H1, Scenario

DEV_SEED = 2026
DEV3_SEED = 2027
HELDOUT_COMMITMENT = "869d60619a988208c777f7e7e08b319f834a91b2b20163c9ec410fcf57bf6a40"   # sha256 of the maintainers' private seed string (seed revealed in the README, 0.2 held-out run published)


def commit(seed_str):
    return hashlib.sha256(seed_str.encode()).hexdigest()


def generate(seed, n, capacity=None):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        mode = rng.choice(["alg", "alg", "alg+hash", "hash"])
        breaks, hb = {}, {}
        if mode == "hash":
            hb[H1] = rng.randint(6, 20)
        else:
            breaks[ECDSA] = rng.randint(6, 20)
            if rng.random() < 0.35:
                breaks[MLDSA] = rng.randint(8, 45)
            if mode == "alg+hash":
                hb[H1] = rng.randint(6, 45)
        out.append(Scenario(
            f"r{seed}-{i:03d}", breaks, hash_breaks=hb,
            advisory_lead=rng.choice([-4, -2, 0, 1, 2, 3, 5, 8, 12]),
            tsa_lag=rng.choice([0, 0, 1, 2, 4]),
            capacity_per_year=capacity or rng.choice([30, 60, 100, 300]),
        ))
    return out


HELDOUT3_COMMITMENT = "a03abd1d06a396ae5e323e3a4a26a36ce4bab344e3b25eb78cb45642ac240bb4"    # sha256 of the maintainers' private seed string for the 0.3 held-out set


def generate_v3(seed, n):
    """0.3 set: as `generate`, plus TSA outages, verifier policy ahead of or behind the true break, and a wider
    renewal load (capacity 5 to 300 records per year; with the default 150 records that is 30 down to 0.5 years of renewal work)."""
    rng = random.Random(seed)
    out = []
    for i in range(n):
        base = generate(rng.randrange(1 << 30), 1)[0]
        fb = base.first_break()
        outage = None
        if rng.random() < 0.4:
            start = max(3, fb - base.advisory_lead + rng.randint(-2, 6))
            outage = (start, start + rng.choice([2, 5, 10]) - 1)
        out.append(Scenario(
            f"v3-{seed}-{i:03d}", base.break_years, hash_breaks=base.hash_breaks,
            advisory_lead=base.advisory_lead, tsa_lag=base.tsa_lag, tsa_outage=outage,
            verifier_margin=rng.choice([0, 0, 0, 2, 5, -2, -5]),
            capacity_per_year=rng.choice([5, 10, 25, 50, 100, 300]),
        ))
    return out
