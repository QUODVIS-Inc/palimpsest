"""Scenario = break timeline (signature algorithms and hash functions) + operator knowledge + TSA behaviour."""
from dataclasses import dataclass, field
from typing import Dict, Optional

from .algs import ECDSA, MLDSA, SLH

H1, H2 = "sha256", "sha3-512"      # H1 may break in a scenario; H2 never does


@dataclass(frozen=True)
class Scenario:
    name: str
    break_years: Dict[str, Optional[int]]                      # signature alg -> first year a forger exists
    hash_breaks: Dict[str, Optional[int]] = field(default_factory=dict)   # hash id -> first year collisions can be made
    advisory_lead: int = 5                      # operator learns of a break this many years BEFORE it (negative = after)
    verifier_margin: int = 0                    # verifier deprecates an algorithm this many years BEFORE the true break
    horizon: int = 50
    create_years: tuple = (0, 1, 2)
    capacity_per_year: int = 100                # per-record operations per year (operator or TSA throughput)
    tsa_lag: int = 0                            # the external timestamp authority adopts a new algorithm this many years later than the operator

    # ground truth
    def broken(self, alg, t):
        b = self.break_years.get(alg)
        return b is not None and t >= b

    def hbroken(self, hid, t):
        b = self.hash_breaks.get(hid)
        return b is not None and t >= b

    def any_capability(self, t):
        return any(self.broken(a, t) for a in self.break_years) or any(self.hbroken(h, t) for h in self.hash_breaks)

    def first_break(self):
        ys = [v for v in self.break_years.values() if v is not None] + \
             [v for v in self.hash_breaks.values() if v is not None]
        return min(ys) if ys else None

    def event_years(self):
        ys = [v for v in self.break_years.values() if v is not None] + \
             [v for v in self.hash_breaks.values() if v is not None]
        return sorted(set(ys))

    # operator knowledge
    def learned(self, alg, y):
        b = self.break_years.get(alg)
        return b is not None and b - self.advisory_lead <= y

    def hlearned(self, hid, y):
        b = self.hash_breaks.get(hid)
        return b is not None and b - self.advisory_lead <= y

    def best_alg(self, y, lag=0):
        for a in (MLDSA, SLH):
            if not self.learned(a, y - lag):
                return a
        return SLH

    def cur_alg(self, y, lag=0):
        """Algorithm in use at year y: classical until its break becomes known (plus lag), then the newest unbroken one."""
        return ECDSA if not self.learned(ECDSA, y - lag) else self.best_alg(y, lag)

    def best_hash(self, y):
        return H2 if self.hlearned(H1, y) else H1

    # verifier policy at verification year t_v
    def dep_year(self, alg):
        b = self.break_years.get(alg)
        return None if b is None else b - self.verifier_margin

    def hdep_year(self, hid):
        b = self.hash_breaks.get(hid)
        return None if b is None else b - self.verifier_margin

    def layer_dep(self, alg, hid):
        """Earliest deprecation year of a (signature algorithm, hash) pair, or None."""
        ds = [d for d in (self.dep_year(alg), self.hdep_year(hid)) if d is not None]
        return min(ds) if ds else None

    def layer_dead(self, alg, hid, t_v):
        d = self.layer_dep(alg, hid)
        return d is not None and d <= t_v

    def deprecated(self, alg, t_v):
        d = self.dep_year(alg)
        return d is not None and d <= t_v


def standard_scenarios():
    """name -> kwargs for Scenario (named, hand-written set)."""
    return {
        "std":          dict(break_years={ECDSA: 15}),
        "early":        dict(break_years={ECDSA: 8}),
        "pq-flaw":      dict(break_years={ECDSA: 12, MLDSA: 20}),
        "pq-first":     dict(break_years={MLDSA: 12, ECDSA: 25}),
        "double-early": dict(break_years={ECDSA: 4, MLDSA: 4}),
        "hash-only":    dict(break_years={}, hash_breaks={H1: 10}),
        "sig+hash":     dict(break_years={ECDSA: 15}, hash_breaks={H1: 8}),
        "tsa-slow":     dict(break_years={ECDSA: 15}, tsa_lag=4),
    }
