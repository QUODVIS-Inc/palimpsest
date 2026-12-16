# PAL-31: does planning with the wrong resource model cost anything?

Status: **small exploratory experiment (Phase P1-A)**. Not confirmatory. Synthetic data only (class D).

## 1. Design, fixed before the first run

This section was committed before `scripts/pal31.py` produced any output. Results are in section 2 and later.

**Question.** An operator chooses a renewal order using resource model P, and the archive actually behaves according to
resource model E. How much at-risk continuity is lost relative to the same operator choosing with E?

**Environments.** 400 archives (seed 31), 200 records each, all present when renewal starts at time 0.
Retention end uniform on [0.5, 20] years; creation date uniform on [-10, 0]; size lognormal with sigma in {0.5, 1.5};
rank correlation between size and retention end in {negative, none, positive}; lambda in {0.5, 1, 2, 4}. A full pass
takes 4 years under every evaluation model, so lambda is the same across models. The break time is uniform on
[0.5, 1.5] x (4 / lambda). Each archive gets 40 training break times and 400 separate test break times.

**Resource models.** All three take the same action, a priority order over records, and have full pass 4 years.

* `record`: every record takes the same time; commits when it finishes.
* `byte`: a record takes a fixed part plus a size-proportional part (fixed parts are 10% of the pass); commits when it finishes.
* `batch`: every record takes the same time (50% of the pass in total); batches of 20 in processing order; each batch
  blocks for an equal share of the remaining 50% and commits when that ends.

**Policy class, identical for every planner.** Nine orders: oldest-first (processes expired records too),
oldest-live-first, newest-live-first, earliest-expiration-first, latest-expiration-first, random-live (fixed seed per
archive), smallest-live-first, cost-aware (size divided by the training-sample probability of being at risk), and
median-deadline (smallest first among records at risk at the median training break time, then the rest). All except
oldest-first skip a record whose retention has ended when its turn comes.

**Information and compute, identical for every planner.** Sizes, dates and the 40 training break times. The planner
evaluates all nine orders under its model P and takes the one with the highest mean training utility; ties go to the
order listed first above. Nobody sees test break times.

**Utility.** Share of records with retention end after `z` that commit strictly before `z`, averaged over test break
times with a non-empty at-risk set.

**Infeasible plans.** Feasible prefix: the chosen order is executed as is and whatever has committed by `z` counts. No
rejection, no replanning. This is the only handling used.

**Reported.**

* `Delta = U(choice under E; E) - U(choice under P; E)` on test break times, for all nine (P, E) pairs; mean with a
  bootstrap 95% interval over archives, median, shares of archives with Delta > 1 point and Delta < -1 point, maximum.
  Negative values are kept.
* In-class regret: best of the nine on test under E, minus the planner's choice. Separately, the gap from that best to
  the offline optimum that knows `z`.
* Prediction error: |U predicted under P - U realised under E|.
* False-safe rate: share of (archive, test z) where P predicts at least 95% continuity for the chosen order and E gives less.
* Feasibility violation rate: share of (archive, test z) where P predicts every at-risk record commits and under E one does not.
* Ranking reversals: share of pairs of orders, among pairs separated by more than 1 point under both P and E, that P and E rank oppositely.
* A simple rule with no model selection: cost-aware always, and latest-expiration-first always, under each E.

## 2. Results of the fixed design

`python scripts/pal31.py` writes `results/pal31.json` (about 30 s). One run, the seed above; the design was not changed
after seeing it.

| planned with | actually | mean Delta (points) | 95% interval | median | archives losing > 1 point | worst | prediction error | false-safe | feasibility violations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| record | byte | **13.94** | 12.09 to 15.85 | 4.76 | 65.0% | 77.85 | 8.66 | 0.8% | 0.7% |
| batch | byte | **13.94** | 12.09 to 15.84 | 4.76 | 65.0% | 77.85 | 9.32 | 0.4% | 0.4% |
| byte | record | 0.44 | 0.35 to 0.52 | 0.02 | 13.8% | 6.34 | 15.52 | 7.7% | 1.7% |
| byte | batch | 0.46 | 0.38 to 0.56 | 0.04 | 14.5% | 7.29 | 18.51 | 8.6% | 2.0% |
| record | batch | 0.00 | 0.00 to 0.01 | 0.00 | 0.0% | 0.77 | 2.96 | 0.8% | 0.6% |
| batch | record | 0.00 | 0.00 to 0.00 | 0.00 | 0.0% | 0.19 | 2.96 | 0.0% | 0.0% |

No archive gained more than a point from planning with the wrong model. Matched pairs are zero by construction and are
omitted.

Ranking reversals (pairs of orders separated by > 1 point under both models): record vs byte 1,523 of 6,182 (24.6%);
byte vs batch 1,546 of 6,161 (25.1%); record vs batch 0 of 6,352.

### With the same policy class, how far is each choice from what was achievable?

| actual model | matched choice | best of nine on test (in-class regret) | offline optimum, knows `z` | always cost-aware | always latest-expiration-first |
| --- | ---: | ---: | ---: | ---: | ---: |
| record | 67.95% | 0.00 points | 67.95% | 67.58% | 67.95% |
| byte | 83.03% | 0.004 points | 83.31% | **83.03%** | 69.39% |
| batch | 64.99% | 0.00 points | 64.99% | 64.60% | 64.99% |

### Where the loss is

Record planner in the byte world, by the generating strata that were fixed in the design:

| size dispersion (sigma) | size-retention correlation | archives | mean Delta (points) | 95% interval |
| ---: | --- | ---: | ---: | --- |
| 0.5 | negative | 79 | 1.68 | 1.34 to 2.04 |
| 0.5 | none | 58 | 8.24 | 6.43 to 10.06 |
| 0.5 | positive | 70 | 14.93 | 12.54 to 17.42 |
| 1.5 | negative | 72 | 5.99 | 3.94 to 8.46 |
| 1.5 | none | 70 | 20.79 | 16.25 to 25.54 |
| 1.5 | positive | 51 | 39.88 | 32.00 to 47.60 |

By lambda (**post hoc**: this split was added after the first output was seen): 0.0 at lambda 0.5 (every order finishes
before every break time drawn), 6.37 at 1, 22.31 at 2, 27.40 at 4.

## 3. Reading

1. Misspecification can cost a lot, and in this design it does so in one direction: **not knowing that cost depends on
   size**. Not knowing about batching cost nothing measurable for the choice of order, at this batch size.
2. The pattern is the one Theorem I5 predicts: small when long-retained records are small (near-agreeable), large when
   long-retained records are large.
3. **A single size-aware rule, with no model selection at all, is within 0.4 points of the matched choice under all three
   models.** This is the most important result for the research programme. As things stand, "choose the right resource
   model" adds almost nothing over "sort by size divided by the probability of being at risk", which is a textbook
   ratio rule.
4. Prediction error and decision loss are different. Planning with the byte model in a record world mispredicts
   continuity by 15.5 points and loses 0.44. A model can be badly wrong as a forecast and nearly harmless as a basis for
   ordering, so false-safe rates need reporting separately from regret.
5. The offline optimum is within 0.3 points of the best of the nine orders. In this design there is little left for a
   cleverer policy, including a learned one, to win.

## 4. What this run does not establish

* Anything about real archives. Size distributions, correlations, break-time distributions and cost shares are invented.
* Anything confirmatory. One seed, one design, chosen by the same author who expected an effect of size.
* That batching misspecification is harmless. Batch size was fixed exogenously and the decision was only the order. When
  the decision is the batch size itself, a model without per-batch cost has no basis for choosing (pair C below); that
  experiment has not been run.
* That the byte model is right. Which model describes a deployment is a calibration question (PAL-25).
* The interval is a bootstrap over generated archives. It expresses variation over this generator only.

## 5. Controlled pairs

`python scripts/pal31_controls.py` writes `results/pal31_controls.json`. Hand-constructed; existence only.

| | held fixed | varied | outcome |
| --- | --- | --- | --- |
| A | count, total work, retention, break time | size distribution | 50 protected with equal sizes; 5 with ten large records first; 94 with the same records small first |
| B | total bytes, per-object overhead, break time | number of objects | 100 objects: 100% of bytes protected; 10,000 objects: 60% |
| C | volume, per-batch wait, break time | batch size | batches of 5: 85 protected; batches of 50: 100 |
| D | records, total capacity | timing of the capacity | even: 60 protected; back-loaded: 20 |
| E | advisory, break, throughput | service readiness | ready in year 10: 90; ready in year 60: 40 |
| F | records, mean retention, break time | distribution of retention | all end before the break: nothing at risk; bimodal: 50 at risk |
| G | records, work, lambda | arrival times | all present: 100; half arrive late: 70 |

## 6. A bound for policies that do not observe size

Take `2m` records with identical retention, `m` of cost 1 and `m` that cannot finish within the window `m + 1/2`, with
the assignment of costs to records uniformly random. Processing is non-preemptive.

* A policy that observes sizes protects `m`.
* **Every** policy that does not, adaptive or randomised, protects `m/(m+1) < 1` in expectation. Until the first large
  record is started all unstarted records are exchangeable, and after it is started nothing else completes in time; the
  number of small records before the first large one in a random arrangement has mean `m/(m+1)`.

So two archives can be identical in every input of the record-count model (count, retention dates, mean throughput,
break time) and no rule reading only those inputs can do well on both. Verified exactly for `m` up to 7 (enumeration of
all placements and, separately, dynamic programming over adaptive policies).

This is elementary, and close in spirit to known lower bounds for scheduling with unknown processing times. It depends
on non-preemption and on sizes being hidden. File sizes are usually one metadata query away, which is why the practical
reading is "read the sizes", not "build a better learner".
