# PAL-32: what information the ordering policies use

`python scripts/pal32.py` writes `results/pal32.json` (about 50 s). Exploratory; synthetic data (Tier 5), the 400 PAL-31
archives.

## Why

The P1-A report said that the information needed to avoid the large loss "is size". The policy behind the best number,
cost-aware, also uses retention end dates and a sample of break times. The three are separated here.

## One policy class

Skip expired records; otherwise process in increasing order of `size_hat / weight_hat`, ties by creation time.

| set | known to the planner | `size_hat` | `weight_hat` | the resulting policy |
| --- | --- | --- | --- | --- |
| OBS-0 | creation time, expiry has passed or not | 1 | 1 | oldest-live-first |
| OBS-1 | + size | size | 1 | smallest-live-first |
| OBS-2 | retention end, no size | 1 | retention end | latest-expiration-first |
| OBS-3 | size, retention end | size | retention end | size per year of retention |
| OBS-4 | size, retention end, sample of break times | size | share of the sample before the retention end | cost-aware |
| OBS-5 | the realised break time | — | — | shortest first among at-risk (reference, not a policy) |

newest-live-first and random-live are further OBS-0 policies; median-deadline is a further OBS-4 policy.

## Mean at-risk continuity

| | record world | byte world |
| --- | ---: | ---: |
| OBS-0 oldest-live-first | 66.54% | 66.86% |
| OBS-0 newest-live-first | 66.51% | 66.84% |
| OBS-0 random-live | 66.52% | 66.91% |
| OBS-1 smallest-live-first | 66.33% | **82.60%** |
| OBS-2 latest-expiration-first | **67.95%** | 69.39% |
| OBS-3 size per year of retention | 67.70% | 81.00% |
| OBS-4 cost-aware (correct distribution, n=400) | 67.58% | **83.03%** |
| OBS-4 median-deadline (correct distribution, n=400) | 67.67% | 82.75% |
| OBS-5 reference | 67.95% | 83.31% |

## Values, paired by archive (percentage points, bootstrap 95% interval over archives)

| contrast | record world | byte world |
| --- | --- | --- |
| size, without retention: OBS-1 − OBS-0 | −0.21 (−0.39, −0.03) | **+15.74** (14.16, 17.39) |
| size, given retention: OBS-3 − OBS-2 | −0.25 (−0.31, −0.19) | +11.61 (9.94, 13.39) |
| retention, without size: OBS-2 − OBS-0 | +1.41 (1.27, 1.54) | +2.54 (1.11, 3.95) |
| retention, given size: OBS-3 − OBS-1 | +1.37 (1.18, 1.56) | **−1.59** (−1.87, −1.34) |
| distribution: OBS-4 − OBS-3 | −0.12 (−0.16, −0.07) | +2.03 (1.73, 2.34) |
| clairvoyance: OBS-5 − OBS-4 | +0.36 (0.29, 0.44) | +0.28 (0.24, 0.31) |

The contrasts are **policy-class-specific improvements**. They are not information values in the decision-theoretic
sense: an optimal user of more information cannot do worse, and this class does (retention given size is negative in the
byte world, because dividing by the retention end date is a poor use of it). In particular the +2.03 for the
distribution is mostly the repair of that poor use: relative to size alone, OBS-4 − OBS-1 is +0.43 (PAL-35).

## Misspecified and estimated break-time distributions

cost-aware minus OBS-3, points. Test break times are always uniform on `[0.5, 1.5] W`. Five sample draws per archive.

| condition | train and test from the same distribution | record world | byte world |
| --- | --- | --- | --- |
| 1. correct, n=400 | yes | −0.12 (−0.16, −0.07) | +2.03 (1.73, 2.35) |
| 2. optimistic: breaks believed 1.5x later | no | +0.14 (0.09, 0.18) | +1.68 (1.39, 1.98) |
| 3. pessimistic: breaks believed 1.5x earlier | no | −0.50 (−0.58, −0.42) | +1.98 (1.69, 2.28) |
| 4. wrong shape: exponential, same mean | no | −0.53 (−0.61, −0.45) | +1.97 (1.69, 2.27) |
| 5. no distribution | — | 0 (this is OBS-3) | 0 (this is OBS-3) |
| 6a. correct, n=3 | yes | −0.13 (−0.19, −0.08) | +1.89 (1.60, 2.21) |
| 6b. correct, n=10 | yes | −0.12 (−0.17, −0.08) | +2.00 (1.71, 2.31) |
| 6c. correct, n=40 | yes | −0.12 (−0.17, −0.08) | +2.02 (1.73, 2.32) |

median-deadline under the same conditions is in `results/pal32.json`; it is more sensitive to an optimistic belief
(byte world +0.94 against +1.75 when correct).

## What this says about the hypotheses

* **H-A** (size alone recovers most of the utility when cost depends on size): supported on these archives. From OBS-0 to
  the OBS-5 reference is 16.45 points; size alone closes 15.74 of them.
* **H-B** (the break-time distribution is worth less than size): supported on these archives. Over smallest-live-first,
  adding retention and a correct distribution is worth +0.43 points, against +15.74 for size.
* Both are statements about one generator with a uniform break-time distribution and independent creation times.

## Corrected wording

Not: "the information needed is size". Instead: "when processing cost depends strongly on size, a rule that uses size
alone obtains most of the continuity that the best rule tested obtains. The best rule tested also uses retention dates
and a break-time distribution."
