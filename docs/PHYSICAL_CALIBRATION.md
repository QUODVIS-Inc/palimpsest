# Physical calibration audit (PAL-39) and sample dependence (PAL-44)

Exploratory. `scripts/pal39.py`, `scripts/pal44.py`; results in `results/pal39.json`, `results/pal44.json`.

## Three experiments that must not be merged

| | Sizes | Time | Full pass | What it can say |
| --- | --- | --- | --- | --- |
| **N** (`pal31`, `pal31_calibrated`) | synthetic, or resampled from observed | normalised: `p = PASS * cost / cost.sum()` | forced to 4 units in every archive; the window is `4 / lambda` | how orders compare **at a given lambda**. Nothing about whether an archive has that lambda |
| **P** (`pal33`) | synthetic lognormal | physical seconds, all parameters chosen | follows from the parameters | how lambda responds to hardware and archive size, one factor at a time |
| **C** (`pal39`, new) | 41,000 observed files, or resampled from them | physical seconds, `a + b*s` with measured or assumed coefficients | follows from the parameters; **no renormalisation**; the window is exogenous | for which object counts and windows lambda is large enough for order to matter |

The results of N stand as recorded. Their scope is the sentence in the last column.

## Experiment C

G1 (per-object commitment), retention not binding, break time uniform on [0.5 W, 1.5 W]. Host profile: fixed cost and
per-byte cost measured on one 2-core VM (PAL-25); remote: 20 ms + 100 MB/s, assumed; high-latency: 200 ms + 200 MB/s,
assumed.

The observed sample itself (41,000 files, 0.12 TB) takes **about 2 minutes** to read and hash on the host profile. At
every window from one hour to a year, everything is protected in any order and the gain from ordering is **0**.

Points gained by smallest-first over a size-free order, host profile (lambda in brackets):

| objects | about | 1 hour | 1 day | 7 days | 30 days | 90 days |
| --: | --: | --: | --: | --: | --: | --: |
| 41 k (observed) | 0.12 TB | 0 (0.04) | 0 (0.001) | 0 | 0 | 0 |
| 1 M (extrapolated) | 2.9 TB | +8 (0.88) | 0 (0.04) | 0 | 0 | 0 |
| 10 M (extrapolated) | 29 TB | +72 (8.8) | 0 (0.37) | 0 | 0 | 0 |
| 100 M (extrapolated) | 290 TB | +30 (88) | +66 (3.7) | +0.05 (0.52) | 0 | 0 |
| 1 B (extrapolated) | 2.9 PB | +3 (880) | +52 (37) | +71 (5.2) | +20 (1.2) | 0 (0.41) |

`figures/d53/fig7_applicability.svg` shows all three profiles.

Reading:

- The large gains of experiment N are real for cells with lambda of about 1.5 to 10. With measured read and hash speed,
  getting there takes on the order of 10^7 objects and a one-hour window, or 10^9 objects and a one-week window.
- With a window of 90 days or more, the host profile shows no loss at any size up to 10^9 objects.
- When lambda is very large (pass much longer than the window) almost nothing is saved in any order.

Measurement error: at 10^8 objects the same table was recomputed with `a` and `b` each multiplied by 0.5, 1 and 2
(`measurement_error` in the result file). A factor of 2 in `b` moves a cell across the boundary as a factor of 2 in the
window would; cells near lambda = 1 are not robust to it.

Not covered: parallelism, contention with production traffic, tape or cold-storage recall, TSA latency, verification
of old evidence, retries. All of them change lambda, most of them upward. No operating archive was measured.

## Sample dependence (PAL-44)

Statistic: gain of smallest-first at lambda = 2, host profile, G1.

| Variant | Gain (points) | Size-dependent share phi |
| --- | --: | --: |
| Sample as drawn | 46.4 | 0.97 |
| File bootstrap, 500 draws, 95% range | 45.6 to 48.3 | 0.967 to 0.970 |
| **Project cluster bootstrap**, 500 draws, 95% range | 43.4 to 48.4 | 0.912 to 0.985 |
| Largest project by bytes removed (-53% of bytes) | 45.2 | 0.94 |
| 5 largest removed (-73%) | 45.0 | 0.90 |
| 10 largest removed (-81%) | 45.6 | 0.88 |
| Sizes capped at the 99th percentile | 46.1 | 0.97 |
| Fully synthetic: lognormal, matched log moments | 48.0 | 0.97 |
| Fully synthetic: Pareto, alpha 1.1, matched median | 38.2 | 0.82 |
| Fully synthetic: Pareto, alpha 1.5, matched median | 24.0 | 0.70 |

The result does not hang on a few large projects. It does depend on how dispersed sizes are and on phi (see
`REGIME_MAP.md`: with constant sizes the gain is exactly 0). The sample is from PyPI, which is a package index and not a
preservation archive; the cluster bootstrap addresses dependence within this sample and says nothing about other
sources. No new data source was added in this phase.
