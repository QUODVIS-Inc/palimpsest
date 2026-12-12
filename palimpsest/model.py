"""Scenario = break timeline + how early the operator hears about it."""
from dataclasses import dataclass, field
from typing import Dict, Optional

from .algs import ECDSA, MLDSA, SLH


@dataclass(frozen=True)
class Scenario:
    name: str
    break_years: Dict[str, Optional[int]]      # alg -> first year a forger exists (None = never in horizon)
    advisory_lead: int = 5                      # operator learns of a break this many years BEFORE it (negative = after)
    verifier_margin: int = 0                    # verifier deprecates an alg this many years BEFORE the true break
    horizon: int = 50
    create_years: tuple = (0, 1, 2)
    capacity_per_year: int = 100                # per-record operations the operator can do per year (scaled archive)

    # ground truth: can an adversary forge with `alg` at year t?
    def broken(self, alg, t):
        b = self.break_years.get(alg)
        return b is not None and t >= b

    # operator knowledge
    def learn_year(self, alg):
        b = self.break_years.get(alg)
        return None if b is None else b - self.advisory_lead

    def learned(self, alg, y):
        ly = self.learn_year(alg)
        return ly is not None and ly <= y

    def best_alg(self, y):
        for a in (MLDSA, SLH):
            if not self.learned(a, y):
                return a
        return SLH

    # verifier policy at verification year t_v
    def dep_year(self, alg):
        b = self.break_years.get(alg)
        return None if b is None else b - self.verifier_margin

    def deprecated(self, alg, t_v):
        d = self.dep_year(alg)
        return d is not None and d <= t_v


def standard_scenarios():
    return {
        "std":          {ECDSA: 15},
        "early":        {ECDSA: 8},
        "pq-flaw":      {ECDSA: 12, MLDSA: 20},
        "pq-first":     {MLDSA: 12, ECDSA: 25},
        "double-early": {ECDSA: 4, MLDSA: 4},
    }
