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
