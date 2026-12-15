"""Decision under uncertainty (H6).

`H2.md` found that the H2 environments are deterministic functions of their observable summaries, so
"selection" there is arithmetic over a known function and any procedure with a correct model attains the
optimum. This module builds the task that H2's was not: the decision maker sees a **history** and a
**belief**, and the things that decide the outcome — when each algorithm breaks, when backups are taken,
how peer support evolves, how much is ingested — are realised *after* the decision and are never shown.

The construction, and why it is shaped this way:

* A **group** is one observable history together with one belief about the future. Several environments in
  the same group share the history exactly and differ only in which future was realised. A procedure sees
  the group, never the environment, so a procedure that returns different answers inside a group is reading
  something it was not given. `tests/test_uncertain.py` makes that a test rather than a promise.
* A **belief** is a finite set of weighted futures. Finite, because then expected loss and worst case are
  both exact and neither procedure wins by having a better integrator; and weighted, because a prior that
  is uniform over its support hides the difference between expectation and robustness.
* The belief is **not** required to contain the realised future. A procedure that is right only when its
  prior is right has not been shown to be useful, so some groups are drawn with the realisation outside the
  support of the belief, and that case is reported separately.

Nothing here imports `palimpsest.selectors`: the environment generator must not know what will be run on it.
"""
import hashlib
import random
from dataclasses import dataclass, replace
from typing import Dict, Tuple

from .oracle import Case

SEED = 20261215
HORIZON = 60
DECISION_YEAR = 0
RECORDS_PER_YEAR = 10

# Named shapes a future can take. The decision maker is told the belief is over these, never which one.
SUPPORT_CURVES = {
    "none": tuple(0.0 for _ in range(HORIZON)),
    "slow": tuple(min(1.0, max(0.0, (y - 4) * 0.08)) for y in range(HORIZON)),
    "fast": tuple(min(1.0, max(0.0, (y - 2) * 0.25)) for y in range(HORIZON)),
    "already": tuple(1.0 for _ in range(HORIZON)),
}
BACKUP_PATTERNS = {
    "never": (),
    "early": (3,),
    "regular": (3, 8, 13, 18),
    "constant": tuple(range(20)),
}


@dataclass(frozen=True)
class Future:
    """What is realised after the decision and never observed before it."""
    break_x: object            # year or None
    break_m: object
    support: str
    backups: str
    create_years: Tuple[int, ...]

    def apply(self, base):
        return replace(base, breaks={"x25519": self.break_x, "ml-kem-768": self.break_m},
                       peer_support=SUPPORT_CURVES[self.support],
                       backup_years=BACKUP_PATTERNS[self.backups],
                       create_years=self.create_years)


@dataclass(frozen=True)
class Group:
    """One observable history and one belief. This is all a selection procedure ever sees."""
    name: str
    base: Case                                    # the observable, future-independent part of the world
    belief: Tuple[Tuple[Future, float], ...]      # weighted futures, weights summing to 1
    in_support: bool                              # whether the realisations were drawn from the belief

    def observable(self):
        """Exactly what a procedure may read. The realised future is not in here and cannot be."""
        return {
            "sensitivity_years": self.base.sensitivity_years,
            "advisory_lead": self.base.advisory_lead,
            "capacity_per_year": self.base.capacity_per_year,
            "records_per_year": self.base.records_per_year,
            "transit": self.base.transit,
            "on_incompatible": self.base.on_incompatible,
            "horizon": self.base.horizon,
            "decision_year": DECISION_YEAR,
            "belief": tuple((f, w) for f, w in self.belief),
        }


def _rng(*parts):
    return random.Random(int(hashlib.blake2b(":".join(map(str, parts)).encode(),
                                             digest_size=8).hexdigest(), 16))


def _draw_future(rng):
    return Future(break_x=rng.choice([None, 6, 9, 12, 16, 20, 25]),
                  break_m=rng.choice([None, None, None, 11, 18, 24]),
                  support=rng.choice(list(SUPPORT_CURVES)),
                  backups=rng.choice(list(BACKUP_PATTERNS)),
                  create_years=tuple(range(rng.choice([10, 15, 20]))))


def group(i, n_futures=6, in_support=True):
    """Group `i`: one history, one belief over `n_futures` weighted futures."""
    rng = _rng(SEED, "group", i)
    base = Case(create_years=tuple(range(15)), records_per_year=RECORDS_PER_YEAR,
                sensitivity_years=rng.choice([5, 10, 15, 25]),
                breaks={"x25519": None, "ml-kem-768": None},     # placeholder; the future fills it in
                advisory_lead=rng.choice([0, 2, 5]),
                capacity_per_year=rng.choice([3, 10, 30, 150]),
                transit=rng.random() < 0.8,
                backup_years=(), horizon=HORIZON,
                peer_support=None,
                on_incompatible=rng.choice(["downgrade", "refuse"]))
    futures = []
    seen = set()
    while len(futures) < n_futures:
        f = _draw_future(rng)
        if f in seen:
            continue
        seen.add(f)
        futures.append(f)
    raw = [rng.random() + 0.05 for _ in futures]
    tot = sum(raw)
    belief = tuple((f, w / tot) for f, w in zip(futures, raw))
    return Group(name=f"g{i:03d}", base=base, belief=belief, in_support=in_support)


def realisations(g, k):
    """`k` environments that share `g`'s history and differ only in the realised future.

    When `g.in_support` the future is drawn from the belief with its own weights, so the prior is correct.
    Otherwise it is drawn from the whole space, which may put it outside the support: a procedure is then
    being asked to act on a prior that is wrong, which is the ordinary situation.
    """
    rng = _rng(SEED, "real", g.name)
    out = []
    for j in range(k):
        if g.in_support:
            f = rng.choices([f for f, _ in g.belief], weights=[w for _, w in g.belief])[0]
        else:
            f = _draw_future(rng)
        out.append((f, f.apply(g.base)))
    return out


def groups(n, in_support_share=0.5):
    """`n` groups, the first `in_support_share` of them with a correct prior."""
    cut = int(round(n * in_support_share))
    return [group(i, in_support=(i < cut)) for i in range(n)]
