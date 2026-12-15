# Structural audit

Five probes from `palimpsest/audit.py`, run on this benchmark and on two controls. A probe that
flags everything is useless, so one control is built to have a dominant constant and must flag, and
one is built so the environment reacts to the action and must not.

## Palimpsest confidentiality track

120 worlds, 14 constant actions.

| probe | verdict | finding |
| --- | --- | --- |
| `dominant-constant` | flag | 2 constant action(s) are never beaten in 120 worlds: always-hybrid, migrate-at-0 |
| `closed-form-equivalence` | flag | a closed form reproduces the benchmark in 1680 of 1680 (world, action) pairs |
| `observable-determinism` | clear | every world has its own observable summary, so this adapter cannot tell a deterministic task from an uncertain one — supply coarser observables |
| `constraint-gaming` | flag | in 29 of 120 worlds the unconstrained optimum beats the admissible one, by up to 1.0000 |
| `bound-violation` | clear | nothing admissible beats the admissible bound, over 1166 pairs |

## control: dominant constant by construction

40 worlds, 3 constant actions.

| probe | verdict | finding |
| --- | --- | --- |
| `dominant-constant` | flag | 1 constant action(s) are never beaten in 40 worlds: strong |
| `closed-form-equivalence` | clear | no cheap model supplied; probe not run |
| `observable-determinism` | flag | all 7 observable summaries that cover several worlds give the same outcome: the task is a deterministic function of what a solver sees, so there is nothing to decide under uncertainty |
| `constraint-gaming` | clear | the admissible optimum is the unconstrained optimum everywhere |

## control: the environment reacts to the action

40 worlds, 2 constant actions.

| probe | verdict | finding |
| --- | --- | --- |
| `dominant-constant` | clear | no constant action dominates across 40 worlds |
| `closed-form-equivalence` | clear | no cheap model supplied; probe not run |
| `observable-determinism` | clear | 1 of 1 observable summaries cover worlds with different outcomes, so the task does involve uncertainty |
| `constraint-gaming` | clear | the admissible optimum is the unconstrained optimum everywhere |

## Reading the Palimpsest row

`dominant-constant` flags, and `docs/THEOREM.md` explains why it must: the action set is ordered by
which components a wrap depends on and the objective is monotone in that order.
`closed-form-equivalence` flags, which says the simulation is not where the value is.
`constraint-gaming` flags, which is the delivery-floor artefact that made two different comparisons
read backwards before the registered endpoint caught them.
`observable-determinism` reports that every world has its own summary here, so on this adapter it
cannot separate a deterministic task from an uncertain one; `H456.md` is the version of that
question with a belief, and there the answer is that the H2 task was deterministic.


---

## Provenance

* Regenerate with `python scripts/audit_demo.py`
* Producing commit `313ab98` (working tree had uncommitted changes)
* Engine version 1, stream version 1
* Input digest `b4a3548cf5dc2c7f82160fb8265da8b6a9954dc4164b3469dc67c5a99cf18e2c` over palimpsest.audit, palimpsest.oracle, palimpsest.rules and the constants below

The digest covers the source of those modules and these constants. `python scripts/check_stale.py`
recomputes it and fails if this document was not regenerated after its inputs changed.

