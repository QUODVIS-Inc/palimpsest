# PAL-35: paired and tail results behind "within 0.4 points"

`python scripts/pal35.py` regenerates the 400 PAL-31 archives, requires the regenerated summary to equal
`results/pal31.json`, and writes `results/pal35.json` (including the per-archive paired outcome table). Exploratory,
synthetic (Tier 5), Experiment N.

**Direction.** For "A vs B", loss = U(A) − U(B): what is lost by using B instead of A. Positive is bad for B. One value
per archive (the mean over its 400 test break times); bootstrap over archives, 10,000 resamples. Win / tie / loss counts
are B's.

## All 400 archives (percentage points)

| world | A vs B | mean | 95% CI | median | p90 | p95 | p99 | max | CVaR 5% | >1 | >5 | >10 | B W/T/L |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| byte | matched vs cost-aware | 0.01 | 0.00, 0.01 | 0.00 | 0.03 | 0.08 | 0.16 | 0.25 | 0.14 | 0.0% | 0.0% | 0.0% | 17/318/65 |
| byte | matched vs smallest | 0.44 | 0.37, 0.51 | 0.12 | 1.39 | 2.03 | 3.27 | 3.98 | 2.77 | 14.5% | 0.0% | 0.0% | 7/148/245 |
| byte | cost-aware vs smallest | 0.43 | 0.36, 0.50 | 0.11 | 1.38 | 2.00 | 3.14 | 3.82 | 2.74 | 14.5% | 0.0% | 0.0% | 21/130/249 |
| byte | cost-aware vs LEF | 13.63 | 11.80, 15.47 | 4.77 | 43.24 | 61.20 | 70.32 | 77.85 | 67.86 | 65.0% | 50.0% | 37.2% | 0/109/291 |
| byte | smallest vs LEF | 13.20 | 11.41, 15.10 | 4.27 | 43.18 | 60.99 | 70.05 | 77.71 | 67.67 | 64.5% | 47.7% | 36.7% | 0/109/291 |
| record | matched vs cost-aware | 0.37 | 0.30, 0.45 | 0.01 | 1.22 | 1.95 | 3.51 | 5.01 | 2.92 | 12.5% | 0.3% | 0.0% | 1/189/210 |
| record | matched vs smallest | 1.62 | 1.40, 1.84 | 0.35 | 5.62 | 6.56 | 8.30 | 10.21 | 7.71 | 37.8% | 13.0% | 0.5% | 0/153/247 |
| record | cost-aware vs smallest | 1.25 | 1.07, 1.43 | 0.25 | 4.46 | 5.37 | 6.55 | 8.04 | 6.15 | 35.0% | 7.2% | 0.0% | 0/171/229 |
| record | cost-aware vs LEF | −0.37 | −0.45, −0.30 | −0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0% | 0.0% | 0.0% | 210/190/0 |
| record | smallest vs LEF | −1.62 | −1.85, −1.39 | −0.35 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0% | 0.0% | 0.0% | 247/153/0 |
| batch | matched vs cost-aware | 0.39 | 0.32, 0.47 | 0.03 | 1.37 | 1.96 | 3.51 | 5.41 | 2.94 | 13.0% | 0.3% | 0.0% | 0/188/212 |
| batch | matched vs smallest | 1.76 | 1.52, 2.00 | 0.41 | 6.08 | 7.06 | 8.33 | 10.61 | 8.08 | 38.0% | 15.5% | 0.5% | 0/156/244 |
| batch | cost-aware vs smallest | 1.37 | 1.18, 1.56 | 0.32 | 4.70 | 5.83 | 7.49 | 7.94 | 6.71 | 35.0% | 9.0% | 0.0% | 0/162/238 |
| batch | cost-aware vs LEF | −0.39 | −0.47, −0.32 | −0.03 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0% | 0.0% | 0.0% | 212/188/0 |
| batch | smallest vs LEF | −1.76 | −2.01, −1.53 | −0.41 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0% | 0.0% | 0.0% | 244/156/0 |

## The 291 archives in which order can matter at all

At lambda 0.5 (109 archives) every order finishes before every break time drawn, so those archives contribute exact ties
and pull every mean toward zero. Second view, not primary:

| | byte | record | batch |
| --- | --- | --- | --- |
| matched vs cost-aware, mean (95% CI) | 0.01 (0.01, 0.02) | 0.51 (0.42, 0.61) | 0.54 (0.45, 0.64) |
| matched vs smallest, mean (95% CI) | 0.60 (0.52, 0.70) | 2.22 (1.95, 2.51) | 2.42 (2.12, 2.72) |
| matched vs smallest, CVaR 5% | 2.98 | 7.96 | 8.37 |

## Reading

* In the byte world both size-aware rules are close to the matched choice in the mean and in the tail.
* **In the record and batch worlds smallest-first is not close in the tail**: CVaR 7.7 and 8.1 points, about one archive
  in seven losing more than 5. The P1-A sentence "a single size-aware rule is within 0.4 points under all three models"
  is true of the mean for cost-aware only, and says nothing about the tail.
* These losses are relative to the best choice *within nine orders under a normalised pass*. They do not bound losses
  outside this generator.

## Non-inferiority

No non-inferiority test is claimed here. The results above have been seen, so any margin chosen now is not blind. A
proposal for the PAL-26 margin, primary metric and method, with its basis, is in section "Proposal for PAL-26" of
`docs/EMPIRICAL_CALIBRATION.md`, for the Research Lead to accept or replace before any confirmation data are generated.
