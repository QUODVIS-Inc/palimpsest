# What the ordering gains are measured against (PAL-49)

2026-12-16. Exploratory. Design: `DIRECTIVE60_DESIGN.md`, committed before the run. Numbers: `results/pal49.json`.
Reproduce: `python3 scripts/pal49.py` (about 3 minutes on two cores). Check: `python3 scripts/check_results.py pal49`.

## Summary

1. In PAL-41 and PAL-42 retention never binds, and the order called "LEF" there is a uniform random permutation drawn
   once with seed 53. It is a **size-independent reference order**. It uses no retention information that matters.
2. For per-object commitment the headline survives. Over 2,000 independent orders the gain of smallest-first on the host
   profile at lambda = 2 is **+47.0 points on average** (SD 0.70, median 47.1, 95% of orders between +45.6 and +48.4).
   Seed 53 gave +46.4.
3. For fixed units (PyPI projects) the earlier baseline **does not survive**. The quoted 25.0% for a random unit order
   was one draw. Over 2,000 unit orders the mean is **47.7%**, the SD 22.9 points and 95% of orders lie between 12.3% and
   84.6%. "25% to 95%" must not be used.

## Per-object commitment (G1), smallest-first minus size-independent order

Points of objects protected. "Range" is the 2.5-97.5% quantile range over 2,000 orders of one fixed sample of 41,000
files. It describes dependence on the reference order and is not a confidence interval for other archives.

| Profile | full pass / window | seed 53 | mean | SD | median | range | best size-free order |
| --- | --: | --: | --: | --: | --: | --- | --- |
| host | 0.75 | +4.00 | +4.03 | 0.13 | +4.03 | +3.77 to +4.28 | +3.09 (oldest upload year first) |
| host | 1 | +11.91 | +12.01 | 0.28 | +12.01 | +11.45 to +12.56 | +10.72 (oldest upload year first) |
| host | 1.5 | +31.35 | +31.71 | 0.57 | +31.73 | +30.52 to +32.83 | +28.26 (oldest upload year first) |
| host | 2 | +46.42 | **+47.05** | 0.70 | +47.07 | **+45.58 to +48.39** | +42.03 (oldest upload year first) |
| host | 4 | +66.37 | +67.46 | 0.66 | +67.46 | +66.13 to +68.68 | +43.30 (stored order) |
| high-latency | 0.75 | +1.07 | +1.07 | 0.01 | +1.07 | +1.05 to +1.09 | +1.00 (oldest upload year first) |
| high-latency | 1 | +2.11 | +2.12 | 0.02 | +2.12 | +2.08 to +2.15 | +2.02 (oldest upload year first) |
| high-latency | 1.5 | +3.90 | +3.93 | 0.04 | +3.93 | +3.84 to +4.00 | +3.57 (oldest upload year first) |
| high-latency | 2 | +3.49 | +3.54 | 0.05 | +3.54 | +3.43 to +3.63 | +2.94 (stored order) |
| high-latency | 4 | +1.74 | +1.82 | 0.05 | +1.82 | +1.72 to +1.90 | +0.62 (stored order) |

The last column is smallest-first minus the best of five deterministic orders that do not look at sizes (stored order,
reversed stored order, oldest upload year first, newest upload year first, seed 53), with the best picked after seeing
the results. An operator's existing order can carry size information by accident: the stored order groups files by
project, and at lambda = 4 it already recovers about a third of the gain.

### Expected utility

The expectation over uniform random orders has no useful closed form for a finite archive. In the fluid limit (no single
object takes a noticeable share of the pass) it is `E_z min(1, z / T)`, which is 95.83, 87.50, 66.67, 50.00 and 25.00% at
the five values of lambda. The Monte Carlo means are within 0.03 points of these. The sampling estimator is tested against
exact enumeration of all orders of a six-object instance.

## Batches of 1,000 objects (G3), same 2,000 orders

| Profile | lambda | seed 53 | mean | SD | median | range |
| --- | --: | --: | --: | --: | --: | --- |
| host | 0.75 | +3.86 | +3.87 | 0.13 | +3.87 | +3.62 to +4.12 |
| host | 1 | +11.78 | +11.89 | 0.28 | +11.90 | +11.33 to +12.44 |
| host | 1.5 | +31.15 | +31.51 | 0.57 | +31.52 | +30.32 to +32.62 |
| host | 2 | +46.51 | +47.14 | 0.70 | +47.16 | +45.68 to +48.48 |
| host | 4 | +66.42 | +67.49 | 0.65 | +67.49 | +66.16 to +68.72 |
| high-latency | 2 | +3.50 | +3.55 | 0.05 | +3.55 | +3.45 to +3.64 |

## Fixed units: 1,500 PyPI projects (G2)

Share of objects protected (%).

| Profile | lambda | earlier single draw | random units: mean | SD | range | fewest files first | shortest total time first | time per file first |
| --- | --: | --: | --: | --: | --- | --: | --: | --: |
| host | 0.75 | 91.0 | 93.1 | 2.7 | 88.6 to 98.8 | 95.3 | 99.1 | 99.1 |
| host | 1 | 75.5 | 82.5 | 7.5 | 71.3 to 97.5 | 90.5 | 98.3 | 98.3 |
| host | 1.5 | 44.0 | 60.0 | 17.3 | 34.0 to 91.0 | 79.5 | 95.9 | 96.1 |
| host | 2 | **25.0** | **47.7** | 22.9 | **12.3 to 84.6** | **76.3** | 94.4 | **95.2** |
| host | 4 | 23.1 | 34.0 | 16.6 | 1.7 to 61.2 | 59.1 | 82.5 | 90.0 |
| high-latency | 2 | 47.5 | 49.1 | 1.5 | 46.8 to 51.5 | 51.7 | 51.8 | 52.3 |

At host, lambda = 2, ordering units by processing time per file is +47.5 points over the mean random unit order and
+18.9 points over fewest-files-first, which needs file counts and no sizes. The wide spread is a property of this
sample: one project holds 51.4% of the total processing time (and 3.4% of the files), and the outcome depends largely on
where it happens to fall. The distribution over unit orders is wide enough that a mean without the range is misleading.

## Interventions against the same 2,000 orders

Per-object commitment. Mean gain in points (95% order range). Added after the first run of the audit; see deviation 1.

| Profile | lambda | smallest-first | start 25% of window earlier | bandwidth x2 | per-object overhead x1/2 |
| --- | --: | --: | --: | --: | --: |
| host | 1 | +12.0 (11.5, 12.6) | +9.4 (9.0, 9.8) | +12.5 (11.9, 13.0) | +0.6 (0.6, 0.6) |
| host | 2 | +47.0 (45.6, 48.4) | +12.5 (12.1, 12.9) | +36.3 (35.4, 37.2) | +0.8 (0.8, 0.8) |
| host | 4 | +67.5 (66.1, 68.7) | +6.2 (5.9, 6.6) | +23.5 (22.7, 24.3) | +0.4 (0.4, 0.4) |
| high-latency | 1 | +2.1 (2.1, 2.2) | +9.4 (9.4, 9.4) | +1.3 (1.2, 1.3) | +12.4 (12.4, 12.4) |
| high-latency | 2 | +3.5 (3.4, 3.6) | +12.5 (12.5, 12.5) | +1.8 (1.7, 1.8) | +34.9 (34.9, 34.9) |
| high-latency | 4 | +1.8 (1.7, 1.9) | +6.2 (6.2, 6.3) | +0.9 (0.8, 0.9) | +21.8 (21.7, 21.9) |

"Reordering wins on the host profile" holds at lambda 1.5, 2 and 4. At lambda = 1 doubling bandwidth is slightly better,
and at 0.75 reordering, doubling bandwidth and starting earlier are within 0.2 points of each other.

## Wording for the paper

- Say "relative to a size-independent random order (mean over 2,000 orders)". Do not say "relative to LEF" for these cells.
- Use LEF only where retention ends differ and can bind (PAL-31 calibrated cells, PAL-45 retention sensitivity).
- PAL-39, PAL-43, PAL-44, PAL-45 use the seed-53 order as their reference where they use one. They were not rerun over
  2,000 orders. Quote their gains as conditional on that order.
