"""Structural probes for benchmark validity.

Five questions a benchmark should be able to answer about itself, written as executable probes rather than
as checklist items. Each takes an **adapter** — a small object describing the benchmark in the terms the
probe needs — and returns a verdict with the evidence behind it.

The probes are about *structure*, not about implementation bugs. They ask whether the task, as specified,
can measure what it is presented as measuring. A benchmark can be flawlessly implemented and still fail
every one of them.

Relation to prior work, so that nothing here is presented as more novel than it is:

* Reporting a trivial do-nothing baseline is item R.13/R.14 of the Agentic Benchmark Checklist
  (Zhu et al., *Establishing Best Practices for Building Rigorous Agentic Benchmarks*, NeurIPS 2025
  Datasets and Benchmarks, arXiv:2507.02825), prompted by τ-bench-Airline, where a do-nothing agent passes
  38% of tasks. `dominant_constant` goes one step further than reporting that number: a do-nothing agent
  scoring zero does **not** rule out a dominant constant, because the dominant action need not be "do
  nothing". The probe searches the whole constant-action set and reports the structural conditions under
  which one must exist.
* Perfect-foresight oracles are standard in control and operations research. `bound_violation` uses one as
  an *alarm* rather than as a reference point: a procedure that beats a bound computed over admissible
  actions is not impressive, it is evidence that the comparison is unsound.
* Construct-validity critique of ML benchmarks is a large literature (Raji et al., arXiv:2111.15366;
  the 445-benchmark review in arXiv:2511.04703, which found that only 53.4% of benchmarks justify their
  construct and 16% report a statistical test). The probes here are narrow and mechanical by comparison:
  they do not ask whether a construct is well chosen, only whether the task can discriminate at all.

`closed_form_equivalence` and `observable_determinism` are the two the author has not found named elsewhere.
"""
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence


@dataclass
class Adapter:
    """What a probe needs to know about a benchmark.

    actions           the constant actions available, as names
    worlds            a finite sample of worlds (scenario instances) to search over
    score             (world, action) -> objective value; lower is better
    feasible          (world, action) -> bool, whether a constraint outside the objective is met
    observable        world -> a hashable summary of what a solver may see before acting
    cheap_model       optional (world, action) -> objective value, computed without the benchmark's
                      own machinery. If one exists and agrees, the machinery is not doing the work.
    """
    name: str
    actions: Sequence[str]
    worlds: Sequence[object]
    score: Callable
    feasible: Callable = lambda w, a: True
    observable: Callable = None
    cheap_model: Optional[Callable] = None


@dataclass
class Verdict:
    probe: str
    passed: bool
    headline: str
    detail: Dict = field(default_factory=dict)

    def __str__(self):
        return f"[{'ok  ' if self.passed else 'FLAG'}] {self.probe}: {self.headline}"


def dominant_constant(ad, tol=1e-12):
    """Is some constant action never beaten by any other action, in any world?

    A benchmark with a dominant constant cannot measure judgement with that objective: the optimum is a
    fixed string, and a leaderboard ordered by the objective measures distance from it. Reporting a
    do-nothing baseline does not detect this, because the dominant action is often not "do nothing" — in
    Palimpsest's confidentiality track it is "always use the strongest available algorithm".
    """
    best_by_world = [min(ad.score(w, a) for a in ad.actions) for w in ad.worlds]
    dominant = []
    for a in ad.actions:
        if all(ad.score(w, a) <= best + tol for w, best in zip(ad.worlds, best_by_world)):
            dominant.append(a)
    gaps = {a: max(ad.score(w, a) - best for w, best in zip(ad.worlds, best_by_world)) for a in ad.actions}
    return Verdict("dominant-constant", not dominant,
                   (f"{len(dominant)} constant action(s) are never beaten in {len(ad.worlds)} worlds: "
                    f"{', '.join(dominant)}" if dominant else
                    f"no constant action dominates across {len(ad.worlds)} worlds"),
                   {"dominant": dominant, "worst_gap_by_action": gaps, "worlds": len(ad.worlds)})


def closed_form_equivalence(ad, tol=1e-12):
    """Does a model that does not run the benchmark reproduce its scores?

    If a closed form given the same inputs matches everywhere, the benchmark's machinery is not adding
    information: it is computing something a reader could compute, and — worse — something they cannot
    check without running it. The probe does not say the benchmark is wrong. It says the simulation is
    not where its value lies, and the benchmark should say so.
    """
    if ad.cheap_model is None:
        return Verdict("closed-form-equivalence", True, "no cheap model supplied; probe not run",
                       {"run": False})
    diffs = [abs(ad.score(w, a) - ad.cheap_model(w, a)) for w in ad.worlds for a in ad.actions]
    bad = sum(1 for d in diffs if d > tol)
    return Verdict("closed-form-equivalence", bad > 0,
                   (f"a closed form reproduces the benchmark in {len(diffs) - bad} of {len(diffs)} "
                    f"(world, action) pairs"),
                   {"pairs": len(diffs), "disagreements": bad,
                    "max_abs_error": max(diffs) if diffs else 0.0})


def observable_determinism(ad):
    """Is the outcome a deterministic function of what a solver can see before acting?

    If it is, there is nothing to decide under uncertainty: a solver carrying a correct model attains the
    optimum by arithmetic, and the task measures whether its model is right. That is worth measuring and is
    not what an agent benchmark is usually read as measuring. The probe groups worlds by their observable
    summary and looks for two worlds that look identical and score differently.
    """
    if ad.observable is None:
        return Verdict("observable-determinism", True, "no observable summary supplied; probe not run",
                       {"run": False})
    groups = {}
    for w in ad.worlds:
        groups.setdefault(ad.observable(w), []).append(w)
    ambiguous = 0
    for key, ws in groups.items():
        if len(ws) < 2:
            continue
        for a in ad.actions:
            vals = {round(ad.score(w, a), 12) for w in ws}
            if len(vals) > 1:
                ambiguous += 1
                break
    multi = sum(1 for ws in groups.values() if len(ws) >= 2)
    if multi == 0:
        headline = ("every world has its own observable summary, so this adapter cannot tell a "
                    "deterministic task from an uncertain one — supply coarser observables")
        passed = True                          # not a finding either way
    elif ambiguous == 0:
        headline = (f"all {multi} observable summaries that cover several worlds give the same outcome: the "
                    "task is a deterministic function of what a solver sees, so there is nothing to decide "
                    "under uncertainty")
        passed = False
    else:
        headline = (f"{ambiguous} of {multi} observable summaries cover worlds with different outcomes, so "
                    "the task does involve uncertainty")
        passed = True
    return Verdict("observable-determinism", passed, headline,
                   {"groups": len(groups), "groups_with_several_worlds": multi, "ambiguous": ambiguous})


def bound_violation(ad, bound):
    """Does any action beat a bound computed over the admissible actions?

    `bound(world)` should return the best achievable objective over actions that satisfy `feasible`. Nothing
    admissible can beat it. A violation means the compared procedure chose something inadmissible, or the
    bound and the score are not computed over the same thing. Either way the comparison is unsound, and the
    probe is cheap enough to run on every leaderboard submission.
    """
    violations, checked = [], 0
    for w in ad.worlds:
        b = bound(w)
        for a in ad.actions:
            if not ad.feasible(w, a):
                continue                       # an inadmissible action may beat it; that is constraint gaming
            checked += 1
            if ad.score(w, a) < b - 1e-12:
                violations.append((str(w)[:60], a, ad.score(w, a), b))
    return Verdict("bound-violation", not violations,
                   (f"{len(violations)} of {checked} admissible (world, action) pairs score better than the "
                    f"admissible bound" if violations else
                    f"nothing admissible beats the admissible bound, over {checked} pairs"),
                   {"violations": violations[:20], "count": len(violations), "checked": checked})


def constraint_gaming(ad, floor_name="feasible"):
    """Can an action improve the objective by breaking a constraint the objective does not price?

    The objective and the constraint are usually written separately, and a procedure optimising the first
    will happily break the second. The probe compares the best objective over all actions with the best
    over admissible ones, and reports the gap: that gap is exactly what a submission can win by cheating.
    """
    gaps = []
    for w in ad.worlds:
        allv = [ad.score(w, a) for a in ad.actions]
        okv = [ad.score(w, a) for a in ad.actions if ad.feasible(w, a)]
        if okv and min(allv) < min(okv) - 1e-12:
            gaps.append(min(okv) - min(allv))
    return Verdict("constraint-gaming", not gaps,
                   (f"in {len(gaps)} of {len(ad.worlds)} worlds the unconstrained optimum beats the "
                    f"admissible one, by up to {max(gaps):.4f}" if gaps else
                    "the admissible optimum is the unconstrained optimum everywhere"),
                   {"worlds_with_a_gap": len(gaps), "largest_gap": max(gaps) if gaps else 0.0})


PROBES = {"dominant-constant": dominant_constant,
          "closed-form-equivalence": closed_form_equivalence,
          "observable-determinism": observable_determinism,
          "constraint-gaming": constraint_gaming}


def run_all(ad, bound=None):
    out: List[Verdict] = [p(ad) for p in PROBES.values()]
    if bound is not None:
        out.append(bound_violation(ad, bound))
    return out
