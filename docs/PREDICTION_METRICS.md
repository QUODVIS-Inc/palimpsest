# PAL-36: false-safe rates and prediction error

`python scripts/pal36.py` writes `results/pal36.json`. Exploratory, synthetic (Tier 5), Experiment N, the 400 PAL-31
archives. "Safe" is at-risk continuity of at least 95%. Every rate is archive-weighted; counts are over 160,000
(archive, test break time) pairs per row. A rate with a zero denominator is `null` in the JSON.

The `false_safe_rate` of PAL-31 is the joint probability. It is not a conditional error rate.

## A. Conditional on the realised break time

Given `z`, does model P call the order it chose safe at `z`, and is it safe at `z` under model E? This measures model
accuracy. **It is not available to an operator**, who does not know `z`.

| planned → actual | joint false-safe | P(unsafe \| predicted safe) | P(predicted safe \| unsafe) | P(predicted unsafe \| safe) | predicted-safe cases | actually-unsafe cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| record → record | 0.0% | 0.0% | 0.0% | 0.0% | 68,190 | 91,810 |
| record → byte | 0.8% | 1.8% | 1.4% | 6.4% | 68,190 | 88,410 |
| record → batch | 0.8% | 1.9% | 1.4% | 0.0% | 68,190 | 93,138 |
| byte → record | 7.7% | 15.4% | 13.3% | 0.1% | 79,888 | 92,393 |
| byte → byte | 0.0% | 0.0% | 0.0% | 0.0% | 79,888 | 80,112 |
| byte → batch | 8.6% | 17.3% | 14.7% | 0.0% | 79,888 | 93,931 |
| batch → record | 0.0% | 0.0% | 0.0% | 1.9% | 66,862 | 91,810 |
| batch → byte | 0.4% | 1.0% | 0.7% | 7.5% | 66,862 | 88,410 |
| batch → batch | 0.0% | 0.0% | 0.0% | 0.0% | 66,862 | 93,138 |

## B. Ex ante, with planning-time information only

The planner declares its chosen order safe if its mean continuity under P over the 40 training break times is at least
95%. One declaration per archive, compared with each test break time under E.

| planned → actual | joint false-safe | P(unsafe \| predicted safe) | P(predicted safe \| unsafe) | P(predicted unsafe \| safe) | predicted-safe cases | actually-unsafe cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| record → record | 0.4% | 1.3% | 0.7% | 34.0% | 45,600 | 91,810 |
| record → byte | 0.3% | 1.2% | 0.6% | 37.0% | 45,600 | 88,410 |
| record → batch | 0.4% | 1.4% | 0.7% | 32.8% | 45,600 | 93,138 |
| byte → record | 5.4% | 12.5% | 9.3% | 11.5% | 68,400 | 92,393 |
| byte → byte | 2.2% | 5.1% | 4.3% | 18.7% | 68,400 | 80,112 |
| byte → batch | 6.0% | 14.1% | 10.2% | 11.0% | 68,400 | 93,931 |
| batch → record | 0.0% | 0.0% | 0.0% | 36.1% | 43,600 | 91,810 |
| batch → byte | 0.0% | 0.0% | 0.0% | 39.1% | 43,600 | 88,410 |
| batch → batch | 0.0% | 0.0% | 0.0% | 34.8% | 43,600 | 93,138 |

Even with the correct model (the matched rows), an ex ante declaration is sometimes wrong, because the break time is
random. That part of the error is not model misspecification.

## Prediction error and decision regret (percentage points, means over archives)

"Difference of mean utility" is what PAL-31 called `mean_prediction_error_points`. It compares two models on the same
test break times and is not an operational forecast error; "ex ante |error|" compares the training-time prediction under
P with the test outcome under E.

| planned → actual | \|difference of mean utility\| | mean \|per-scenario difference\| | signed bias (predicted − actual) | ex ante \|error\| | decision regret | Spearman(error, regret) over archives |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| record → byte | 8.66 | 8.75 | -1.15 | 8.72 | 13.94 | +0.69 |
| record → batch | 2.96 | 2.96 | +2.96 | 3.03 | 0.00 | +0.11 |
| byte → record | 15.52 | 15.54 | +15.52 | 15.50 | 0.44 | +0.49 |
| byte → batch | 18.51 | 18.52 | +18.51 | 18.48 | 0.46 | +0.48 |
| batch → record | 2.96 | 2.96 | -2.96 | 3.14 | 0.00 | -0.02 |
| batch → byte | 9.32 | 9.42 | -4.10 | 9.29 | 13.94 | +0.61 |

## H-C, with saved examples

Both directions occur (`examples` in the JSON; archive numbers index the PAL-31 generator, seed 31).

| | archive | planned → actual | chosen under P | chosen under E | mean absolute prediction error | decision regret |
| --- | ---: | --- | --- | --- | ---: | ---: |
| small error, large loss | 303 | record → byte | latest-expiration-first | cost-aware | 7.25 | 58.47 |
| large error, no loss | 98 | byte → record | median-deadline | latest-expiration-first | 60.03 | 0.00 |

The relation is not absent (rank correlations up to about 0.69) and it is not monotone. A forecast-accuracy metric cannot
be used as a stand-in for decision quality here. That this can happen is established in the decision-focused learning
literature (see `RELATED_WORK.md`); nothing about the phenomenon is new.
