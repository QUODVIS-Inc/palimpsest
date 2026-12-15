# Pre-registration for H4, H5 and H6

Dated 2026-12-15. Unlike the first registration, **the generator and the split manifest are committed in
this same commit**, not pointed at by a script that would compute them later. `docs/PREREGISTRATION_AUDIT.md`
records why that mattered.

| | |
| --- | --- |
| Generator | `palimpsest/uncertain.py`, seed `20261215` |
| Procedures | `palimpsest/decisions.py` |
| Scorer | `palimpsest/oracle.py` — used only to score, never by a procedure |
| Groups | 30 (one observable history and one belief each) |
| Environments | 300 (10 realisations per group) |
| Groups whose belief contains the realised future | 15 of 30 |
| Split manifest | `4e1d54894f5d1a535008d6742d6928200c68d6011416b8ee6e1bf5a1043107f6` |

## H4 — when does a dominant constant policy exist?

**Claim to be tested.** A post-quantum migration benchmark has a dominant constant policy exactly when the
four assumptions of `docs/THEOREM.md` hold: the maximal action is always available (A1), the environment's
copy schedule does not react to the action (A2), the break schedule does not react to the action (A3), and
the action lattice is ordered so that the objective is monotone in it (A4).

**How it is tested.** The theorem gives sufficiency. Necessity is tested by dropping each assumption in turn
and searching for a reversal: if dominance survives every drop, the claim that these assumptions are what
make it true is wrong. Reported per assumption, including any that cannot be made to reverse.

**Falsified if** dominance holds under a dropped assumption, or fails while all four hold.

## H5 — when is a per-record analytic method equivalent to simulation?

**Claim to be tested.** A closed form reproduces the simulator exactly when three conditions hold:
(i) the dynamics are deterministic given the parameters; (ii) the objective decomposes over records, with
records interacting only through a renewal budget resolved by a fixed priority; (iii) each record's outcome
depends on its copy set only through the earliest year any copy becomes readable.

**How it is tested.** `rules.analytic_exact` against `oracle` across the existing 1,920-condition sweep,
4,000 random conditions, and 3,360 deployment pairs, counting exposure and delivery errors separately; then
each condition is violated in turn — stochastic capture, a cross-record interaction, and a non-earliest-copy
objective — and the closed form is re-measured.

**Falsified if** the closed form disagrees where all three hold, or still agrees where one is violated.

## H6 — under uncertainty, does simulation-based selection add value?

**The task.** A procedure sees a group: an observable history and a belief, a finite weighted set of
futures. Break years, backup schedule, peer-support curve and intake schedule are realised **after** the
decision and are never shown. Several environments share one history and differ only in the realisation, so
a procedure that varies its answer inside a group is reading something it was not given; that is a test, not
a promise.

**Procedures**, all given the same information and the same number of (menu item, future) model evaluations:
`deadline`, `certainty-equivalent`, `expected-analytic`, `robust`, `expected-sim`, and `foresight` as a
labelled bound. `expected-sim` is the one H6 exists to test: it integrates over the same belief using the
benchmark's own simulator as its model.

**Primary comparison.** Mean exposure under `expected-analytic` minus mean exposure under `expected-sim`,
paired by environment, over all 300. Positive favours the simulator.

**Minimum useful gain**: 5 percentage points, as before, and for the same reason. **Delivery floor**: 95%,
exposure over intended records, infeasible runs kept and scored.

**Secondary, reported whether or not they favour anything**: each procedure against `foresight`; the split
between groups whose belief contains the realisation and groups where it does not; wall-clock and model
evaluations per decision; the per-group variance of outcomes within a shared history.

**H6 is supported** only if the paired 95% lower bound on the primary comparison exceeds 5 points.
**Contradicted** if the interval excludes that. **Inconclusive** otherwise.

**A separate question, reported but not the primary.** Whether integrating over the belief at all beats
ignoring it: `deadline` and `certainty-equivalent` against `expected-analytic`. A gain there belongs to
probabilistic reasoning, not to simulation, and will be attributed accordingly.

## Analysis

Unit is the environment; paired differences; 10,000 bootstrap resamples; 95% intervals; median and worst
case. Groups are reported as clusters where the per-group spread matters. No interim look decides whether to
continue. Sample size is fixed here at 30 groups and 10 realisations and is not revised after the run.
