"""Scenario priors as data, so that their effect on the results can be measured (quality/sensitivity.py).

`integrity(seed, n, **overrides)` and `confidentiality(pack, seed, n, **overrides)` draw scenarios like the
development generators. With no overrides, `integrity` returns exactly `scenarios.generate(seed, n)` and
`confidentiality` exactly `conf.generate(pack, seed, n)` (tests/test_priors.py checks this), so the
published sets are the baseline of every comparison.
"""
import random
from dataclasses import dataclass, replace
from typing import Optional, Tuple

from .algs import ECDSA, MLDSA
from .model import H1, Scenario


@dataclass(frozen=True)
class IntegrityPriors:
    modes: Tuple[str, ...] = ("alg", "alg", "alg+hash", "hash")
    classical_break: Tuple[int, int] = (6, 20)        # ECDSA (and the record hash in "hash" mode)
    pq_break_prob: float = 0.35                        # ML-DSA breaks too
    pq_break: Tuple[int, int] = (8, 45)
    late_hash_break: Tuple[int, int] = (6, 45)         # hash break in "alg+hash" mode
    leads: Tuple[int, ...] = (-4, -2, 0, 1, 2, 3, 5, 8, 12)
    tsa_lags: Tuple[int, ...] = (0, 0, 1, 2, 4)
    capacities: Tuple[int, ...] = (30, 60, 100, 300)


@dataclass(frozen=True)
class ConfPriors:
    crqc_prob: float = 0.75                            # X25519 breaks at all
    classical_break: Tuple[int, int] = (6, 20)
    pq_break_prob: float = 0.35                        # ML-KEM-768 breaks (cryptanalysis), independently
    pq_break: Tuple[int, int] = (8, 45)
    leads: Tuple[int, ...] = (-4, -2, 0, 2, 3, 5, 8, 12)
    migrate_years: Tuple[int, ...] = (4, 4, 9, 9, 14)
    capacities: Tuple[int, ...] = (5, 10, 30, 100, 300)
    sensitivity_years: Optional[int] = None            # None: the pack's value
    pq_first_only: bool = False                        # targeted set: keep only scenarios where ML-KEM breaks before
                                                       # X25519 (or X25519 never breaks)


def integrity(seed, n, prefix=None, **overrides):
    p = replace(IntegrityPriors(), **overrides)
    rng = random.Random(seed)
    out = []
    for i in range(n):
        mode = rng.choice(list(p.modes))
        breaks, hb = {}, {}
        if mode == "hash":
            hb[H1] = rng.randint(*p.classical_break)
        else:
            breaks[ECDSA] = rng.randint(*p.classical_break)
            if rng.random() < p.pq_break_prob:
                breaks[MLDSA] = rng.randint(*p.pq_break)
            if mode == "alg+hash":
                hb[H1] = rng.randint(*p.late_hash_break)
        out.append(Scenario(
            f"{prefix or 'r'}{seed}-{i:03d}", breaks, hash_breaks=hb,
            advisory_lead=rng.choice(list(p.leads)),
            tsa_lag=rng.choice(list(p.tsa_lags)),
            capacity_per_year=rng.choice(list(p.capacities)),
        ))
    return out


def confidentiality(pack_name, seed, n, prefix=None, **overrides):
    from .conf import MLKEM, X25519, ConfScenario
    from .packs import PACKS
    p = replace(ConfPriors(), **overrides)
    pk = PACKS[pack_name]
    rng = random.Random(f"{pack_name}:{seed}")
    out, i = [], 0
    while len(out) < n:
        xb = rng.randint(*p.classical_break)
        if rng.random() < 1 - p.crqc_prob:
            xb = None
        mb = rng.randint(*p.pq_break) if rng.random() < p.pq_break_prob else None
        backups = tuple(sorted(rng.sample(range(1, 30), pk.backup_thefts)))
        sc = ConfScenario(
            f"{prefix or 'c-' + pack_name + '-'}{seed}-{i:03d}", pack_name, {X25519: xb, MLKEM: mb},
            advisory_lead=rng.choice(list(p.leads)),
            migrate_year=rng.choice(list(p.migrate_years)),
            capacity_per_year=rng.choice(list(p.capacities)),
            backup_years=backups, seed=rng.randrange(1 << 30),
            sensitivity_years=p.sensitivity_years)
        i += 1
        if p.pq_first_only and not (mb is not None and (xb is None or mb < xb)):
            continue
        out.append(sc)
    return out
