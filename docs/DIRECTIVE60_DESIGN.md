# Directive 6.0: design, written before any new run

2026-12-16. Baseline `ed04c57`. This file is committed before the scripts it describes are run. Departures are listed
at the bottom as they happen. Everything here is exploratory. PAL-46 is not run.

## PAL-49: what the 46.4 points are measured against

Unchanged from PAL-42: the 41,000 observed sizes, both cost profiles (host, high-latency), lambda in
{0.75, 1, 1.5, 2, 4}, non-binding retention, break times on the 401-point grid over [0.5 W, 1.5 W], utility = mean share
of objects whose new evidence exists strictly before the break.

With non-binding retention the reference order of PAL-41/42 is a uniform random permutation drawn with seed 53. It is
called the **size-independent reference order** here; "LEF" is not used for it.

Arms, per profile and lambda:

1. The historical order, seed 53, unchanged. Must reproduce the committed PAL-42 values.
2. 2,000 independent uniform permutations, `np.random.default_rng([49, k])`, k = 0..1999. The same 2,000 permutations in
   every cell. Reported: mean, SD, median, 2.5% and 97.5% quantiles of utility and of (smallest-first minus reference),
   Monte Carlo SE of the mean, and the rank of seed 53 among them. The 2.5-97.5% range is variation over orders on this
   one fixed sample. It is not a confidence interval for other archives.
3. Expected utility: exact by enumeration on small instances (test of the estimator), and the closed-form fluid limit
   `E_z min(1, z / T)` for per-object commitment, reported next to the Monte Carlo mean and labelled an approximation.
4. Size-free deterministic orders, listed now: stored file order, reversed stored order, oldest upload year first
   (ties by stored position), newest upload year first (ties by stored position). "Best size-free" is the maximum of
   these four and the historical order, chosen after seeing the results, which favours the baseline.
5. Smallest-first, stable.
6. Group level (fixed units = PyPI projects): 2,000 uniform unit orders, `default_rng([4902, k])`, members in stored
   order (within-unit order cannot matter); fewest-files-first (uses counts, no sizes); shortest total time first; time
   per file first. Batches: G3 with B = 1,000 under the same 2,000 permutations as arm 2.

Rule for the paper, fixed now: the headline gain is the gain over the **mean of the 2,000 orders**, with the order range
beside it, whether that is larger or smaller than the seed-53 figure. Seed 53 stays in the record. The same rule applies
to the G2 baseline (25.0% is one draw of a unit order).

## PAL-50: determinism and tolerances

- `results/pal31_calibrated.json` is historical. It is frozen by SHA-256 and no longer recomputed: it is not a function
  of its inputs alone (unstable sort of tied sizes).
- `scripts/pal31_calibrated_v2.py` is the same experiment with ties among equal sizes broken by stored position and no
  other change. `results/pal31_calibrated_v2.json` is recomputed in CI. Cells of scenarios A, D, E never touch the sort
  and must equal the historical file.
- The 0.1 tolerance is removed. Comparison is by unit: fractions 1e-10 absolute; percentage points 1e-8 absolute;
  configuration fields, integers, strings, booleans exact; other floats 1e-9 relative.
- Tests inject: +1 point in a points field, +0.01 in a fraction field, a count off by one, a changed input digest, a
  changed configuration value; and check that last-bit float noise passes.

## PAL-51, PAL-52

No new experiment. Counterexamples are two- or three-object instances written as tests.

## Figures

Four paper figures drawn from committed JSON only. Figure 2 shows the PAL-49 mean and order range, not the seed-53 value.

## Deviations

1. **PAL-49, added after the first run of arms 1-6.** The intervention comparison of PAL-41 (start 25% earlier, double
   bandwidth, half overhead) is also evaluated over the same 2,000 orders, so that Figure 3 and Figure 2 are measured
   against the same reference. The interventions themselves are unchanged. Nothing from arms 1-6 was altered.
