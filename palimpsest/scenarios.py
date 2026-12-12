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
HELDOUT_COMMITMENT = "869d60619a988208c777f7e7e08b319f834a91b2b20163c9ec410fcf57bf6a40"   # sha256 of the maintainers' private seed string (reveal later to verify)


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
