# Order invariance under a single commitment event (PAL-52)

2026-12-16. This is an elementary observation. It is stated carefully because the paper's scope depends on it, and it is
not claimed as a mathematical result.

## Statement

Let `J` be a finite set of objects, `p_j >= 0` the processing time of object `j`, `tau >= 0` the duration of closing, and
let renewal start at time 0. Under assumptions A1-A9 below, for every processing order `pi` of `J` the renewed evidence
for every object in `J` becomes usable at

    T(pi) = sum_{j in J} p_j + tau,

which does not depend on `pi`. Hence, for any break time `z` that does not depend on `pi`, and any objective that is a
function only of `z` and of which objects have usable renewed evidence before `z`, the objective takes the same value
for all orders: reordering improves it by exactly 0. The same holds in expectation for a random `z` independent of `pi`.

Proof. A sum over a fixed finite set does not depend on the order of the terms. All objects share the usable time `T`,
so the set of objects with usable evidence before `z` is `J` if `T < z` and empty otherwise.

## Assumptions, and what happens without each

| | Assumption | Without it | Instance (all in `tests/test_directive60_proposition.py`) |
| --- | --- | --- | --- |
| A1 | **Fixed target set.** No arrivals or admissions change `J` | Counterexample | Queue open until its last object starts; an object arriving at t=3 is admitted after order (B=10, A=2) and not after (A=2, B=10): T = 17 or 12 |
| A2 | **No expiry-based skipping.** Every object in `J` is processed even if its retention ends first | Counterexample | A takes 10, kept until 100; B takes 1, kept until 5. T = 10 with A first, 11 with B first. At z = 10.5 only the first protects A |
| A3 | **No order-dependent setup time** | Counterexample | Two objects on one tape and one on another, switch costs 5: T = 8 grouped, 13 interleaved |
| A4 | **No history-dependent processing cost** (cache, deduplication, prefetch) | Counterexample | One-block cache, miss 4, hit 1: T = 9 with the two copies adjacent, 12 otherwise |
| A5 | **No order-dependent failures or retries** | Counterexample | Outage at t = 5 restarts the running job: jobs (4, 2) end at 7, jobs (2, 4) at 9 |
| A6 | **Serial processing, or more generally an order-independent makespan** | Counterexample | Two workers, list scheduling, jobs 3,2,2,3,2 end at 6 and jobs 3,3,2,2,2 at 7. The formula `sum p + tau` already presupposes one worker without idle time |
| A7 | **One common commitment event**: no object's renewed evidence is usable before `T` | Counterexample | Per-object commitment, p = (1, 10), z = 5: one object or none. Quantitatively: G1, G2 and G3 in PAL-42 and PAL-49 |
| A8 | **Break time independent of the order, and an objective that depends only on completion** | Counterexample for the objective | p = (1, 10), z = 5: completion-based count is 0 for both orders, "objects already hashed before z" is 1 or 0 |
| A9 | **No independent parallel evidence path** is credited by the objective | `T` stays order-invariant for this tree. The step from "not finished before z" to "continuity lost" fails | Second path under a hash that fails at 40: continuity holds at z = 10 although the first path commits at 15. See `EVIDENCE_SCOPE.md` |

Assumptions that can be weakened without losing the conclusion: `tau` may depend on `J` and on the multiset of
processing times; the start time may be any value that does not depend on `pi`; per-object weights may be arbitrary.

## Relation to the experiments

- G4 in `scripts/regime.py` is this model with A1-A9. The zero in PAL-42 is this proposition, not an empirical finding.
- G1, G2 (several units) and G3 (several batches) drop A7. PAL-42 and PAL-49 measure how much order is then worth on one
  sample under stated cost models.
- A2 is exercised by `results/pal42.json` (`skip_counterexample`).
- A1, A3-A6 are not exercised by any experiment in this repository. They are scope conditions.

## Wording for the paper

> If a fixed set of objects is processed serially with order-independent costs, and renewed evidence for all of them
> becomes usable at a single commitment event, then the completion time, and with it any completion-based measure of
> protection before an order-independent break time, is invariant to the processing order.

The contribution to claim is making the commitment structure an explicit parameter of migration evaluation and measuring
what follows from it. The invariance itself is immediate.
