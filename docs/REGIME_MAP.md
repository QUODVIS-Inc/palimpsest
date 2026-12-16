# Regime map (PAL-45)

Exploratory. `scripts/pal45.py`, `results/pal45.json`. 41,000 observed file sizes; `a` and `b` are set to reach each
size-dependent share phi; lambda is full pass / mean window; 448 cells over lambda, phi, four commitment structures and
two objectives.

## The map for G1, files (U1)

Points gained by smallest-first over a size-free order (`figures/d53/fig2_lambda_phi.svg`):

| phi \ lambda | 0.5 | 0.75 | 1 | 1.5 | 2 | 3 | 4 | 8 |
| --: | --: | --: | --: | --: | --: | --: | --: | --: |
| 0.99 | 0 | 4 | 12 | 31 | 47 | 61 | 67 | 74 |
| 0.9 | 0 | 4 | 12 | 31 | 46 | 59 | 64 | 62 |
| 0.75 | 0 | 4 | 12 | 30 | 44 | 52 | 51 | 35 |
| 0.5 | 0 | 4 | 11 | 25 | 32 | 29 | 23 | 12 |
| 0.25 | 0 | 3 | 7 | 14 | 15 | 11 | 8 | 4 |
| 0.1 | 0 | 2 | 3 | 6 | 5 | 4 | 3 | 1 |
| 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Conditions that can be stated without the simulation

These are elementary. None is claimed as new; the scheduling facts behind them are textbook material.

1. **Zero ordering benefit.** If `1.5 W` exceeds the full pass plus closing time, every order protects everything. If all
   objects take the same time and commit individually, every order protects the same number. If there is one commit unit
   and the set of objects processed is fixed, every order protects the same number.
2. **Commitment dominates.** Under G4 the protected share is 0 or 1 at any break time. No ordering rule changes it.
3. **Size information is useful for counting objects** only if processing time varies with size (phi > 0 *and* sizes
   vary) and the pass does not fit. For a known break time and G1, shortest-processing-time-first maximises the number
   finished; being simultaneously optimal for every break time is why no knowledge of the break time is needed.
4. **Count and bytes disagree** whenever smallest-first helps the count: the first objects finished are by construction
   the ones carrying the fewest bytes.
5. **The whole archive cannot be saved** if the full pass exceeds the latest possible break time, in any order.

## Where simple recommendations are unsafe

**phi and lambda do not determine the gain.** Same phi, same lambda, different size distributions:

| phi | lambda | observed sizes | lognormal, matched | uniform, 0.5–1.5 of mean | constant |
| --: | --: | --: | --: | --: | --: |
| 0.5 | 2 | +32.1 | +31.5 | +5.7 | 0 |
| 0.9 | 2 | +45.9 | +44.8 | +10.0 | 0 |
| 0.99 | 4 | +66.9 | +68.5 | +11.1 | 0 |

A map indexed by (lambda, phi) alone would recommend reordering to an archive with constant file sizes. Dispersion is a
third necessary coordinate.

**"Largest first for bytes" can do harm once units are coarse.** With batches of 1,000 (G3) or projects as units (G2),
putting the most bytes per unit time first builds huge early units that have not closed when the hash breaks. At
phi = 0.99, lambda = 3, the a-priori byte rule is **32 points worse** than a size-free order under G3 and 31 points worse
under G2. The rule is sensible for a smooth objective and wrong for one with an all-or-nothing unit.

**Retention matters.** Same cost model, 5,000 objects, simulated retention periods, gain of smallest-first over
latest-expiration-first at lambda = 2: independent of size +42, larger kept longer +81, smaller kept longer +6, same
for all +47.

## Which intervention gains most

`largest_gain` in the result file records, for each cell, which of {reorder, start 25% earlier, bandwidth x2, overhead
x1/2} gained most at those particular magnitudes. In outline, for G1 and files: nothing when lambda = 0.5; fixed overhead
when phi <= 0.25; reordering when phi >= 0.5 and lambda >= 1.5; bandwidth around lambda = 0.75 to 1 at high phi. For G4
reordering never appears. These labels compare interventions of arbitrary relative size and carry no cost information.

## Unstable regions

- Around lambda = 1, a factor of 2 in throughput or window moves a cell between "no effect" and double-digit effects.
- With coarse units (G3 with few batches, G2 with skewed units), the gain is not monotone in lambda or in unit size,
  because whole units cross the break time at once.
- With commit latency, the best batch size depends on the latency (`EVIDENCE_COMMITMENT.md`).
