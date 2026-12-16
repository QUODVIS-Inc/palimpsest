# Structural audit of the batch model (PAL-34)

Exploratory. Synthetic data: the 400 PAL-31 archives. Code: `scripts/pal34.py`; numbers: `results/pal34.json`.

## 1. Why PAL-31 saw no reversal between the record and batch models

In PAL-31 both models give every record the same processing time, and the batch model closes a batch of 20 after
exactly the time the record model needs for 20 records. So the batch commit time of the record at position *k* is the
record-model commit time of position 20⌈k/20⌉: **the batch model is the record model with the number of protected
positions rounded down to a multiple of 20.** Both utilities are the same prefix curve of the order, read at slightly
different points. Two orders can swap only if their prefix curves cross inside a batch width by enough to survive
averaging over break times.

That makes "0 reversals" unsurprising. It is not a theorem: with 40 records, order A can protect 25 against 20 at
record level and 15 against 20 at batch size 20 (the `counterexample` entry). It should not have been read as evidence
that batching does not matter for ordering.

## 2. The same orders under other batch structures

Reversals are counted against the record model, among pairs of the nine orders that differ by more than one point in
both. "Loss" is what a planner that selects its order under the record model gives up, in points of at-risk continuity.

| Variant | Reversals | Mean loss | p95 loss | Max loss |
| -- | --: | --: | --: | --: |
| batch 1, time-normalized | 0 / 6,563 | 0.00 | 0.00 | 0.00 |
| batch 5, time-normalized | 0 / 6,515 | 0.00 | 0.00 | 0.30 |
| batch 20, time-normalized (PAL-31) | 0 / 6,352 | 0.00 | 0.00 | 0.77 |
| batch 30, partial final batch | 0 / 6,243 | 0.01 | 0.13 | 0.26 |
| batch 100, time-normalized | 6 / 4,784 | 0.00 | 0.00 | 0.00 |
| batch 20, token overhead 0.02 | 1 / 3,448 | −0.00 | 0.00 | 2.61 |
| batch 20, token overhead 0.8 | 23 / 5,158 | 3.82 | 15.34 | 18.39 |
| batch 20, **size-dependent processing** | **1,214 / 6,147** | **7.37** | **31.92** | **46.73** |
| batch 20, **fixed evidence groups** | **348 / 1,985** | 0.41 | 1.38 | 3.09 |

The invariance holds while per-record time is constant and the batch overhead is moderate. It fails as soon as
processing depends on size, and it fails in a different way when the operator cannot choose who shares a batch. "Batch
versus record" is therefore not the relevant axis; **whether per-item cost is heterogeneous, and whether the grouping
is given, are.**

## 3. Commitment time is not finish time

A record is protected when its batch's token arrives, not when the record has been hashed. All numbers here score
`commit < z`. A record hashed before the break whose batch commits after it counts as unprotected.

## 4. The PAL-31 batch "offline optimum" was not the optimum

`pal31.offline` submits all at-risk records, shortest first, and flushes only when a batch is full or the list ends.
A planner that knows *z* can do better by ending its list early, so that a partial batch commits before *z*.

- For equal batch capacity and a fixed wait per batch, the optimum is: the largest *K* such that the *K* shortest
  at-risk records, in ⌈K/b⌉ batches, all commit strictly before *z*. This matched exhaustive search over all ordered
  subsets on 300 of 300 random instances with 6 records and batch size 3, both when a short batch is allowed only at
  the end of the list and when any batch may be flushed early.
- On those instances the PAL-31 reference was strictly below the optimum in 72 of 300.
- On the PAL-31 test breaks the reference averages 64.99% and the optimum 66.40%: **1.40 points higher on average,
  at most 3.10**, and more than 1 point higher in 214 of 400 archives.

Effect on earlier claims: the batch row of `offline_optimum` and `gap_best_in_class_to_offline_points` in
`results/pal31.json` understate the clairvoyant value. No planner-versus-planner loss uses them. The saved file is
left as it was; see `ERRATA.md`.

## 5. What was not done

No batch-composition optimizer was built. Public ERS libraries leave composition to the integrator and no real
workflow with a measured token latency was found (`OPERATIONAL_RELEVANCE.md`), so there is nothing to calibrate one
against.
