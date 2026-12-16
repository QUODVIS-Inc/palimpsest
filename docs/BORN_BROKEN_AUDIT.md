# PAL-21: records created after the break

Numbers are in `results/pal21.json`; recompute with `python scripts/pal21.py`, check with
`python scripts/check_results.py pal21`. Full enumeration, no sampling. The grid is PAL-19's: 3,240 conditions per
policy, 15 yearly cohorts of 10 records. Under M0 the simulator used here equals `analytic_exact` on all 19,440
(condition, policy, order) combinations.

## The question

The oracle keeps ingesting records under the old algorithm after that algorithm is broken, and counts such a record
as continuous if it receives a successor token in its creation year. A renewal order that serves new records first
therefore "rescues" records that a competent operator would have created safely in the first place. How much of the
reported effect of ordering is this?

## Models

| model | records created in year c >= z (break year) |
| --- | --- |
| M0 legacy | ingested under the old algorithm, need a token in year c (current oracle, unchanged) |
| M1 pre-break only | not ingested, not scored |
| M2 secure by default | born under the successor: continuous, no renewal slot. **Creation cost is not modelled** |
| M3, delay d | as M0 for z <= c < z+d, as M2 from z+d. on-warning keeps issuing tokens until z+d |

`oldest-live-first` is added as the simple baseline: oldest-first, skipping records whose retention has ended and
records already known to be unrecoverable. It uses nothing an operator would not know that year.

## Result 1: newest-first against oldest-first

Net records over all 3,240 conditions; "max" is the largest gain in any one condition, out of 150.

| policy | model | net gain | of which pre-break | of which post-break | max | max: pre / post | better / tie / worse |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| on-warning | M0 | 14,266 | 14,266 | 0 | 70 | 70 / 0 | 894 / 2,346 / 0 |
| on-warning | M1 | 14,266 | 14,266 | 0 | 70 | 70 / 0 | 894 / 2,346 / 0 |
| on-warning | M2 | 14,266 | 14,266 | 0 | 70 | 70 / 0 | 894 / 2,346 / 0 |
| on-warning | M3, d=1 | 18,352 | 14,266 | 4,086 | 70 | 70 / 0 | 1,438 / 1,802 / 0 |
| on-warning | M3, d=3 | 26,458 | 14,266 | 12,192 | 70 | 40 / 30 | 1,654 / 1,586 / 0 |
| on-warning | M3, d=5 | 33,178 | 14,266 | 18,912 | 90 | 40 / 50 | 1,714 / 1,526 / 0 |
| deadline-5 | M0 | 52,727 | 14,747 | 37,980 | 100 | 0 / 100 | 1,912 / 1,328 / 0 |
| deadline-5 | M1 | 14,747 | 14,747 | 0 | 70 | 70 / 0 | 919 / 2,321 / 0 |
| deadline-5 | M2 | 14,747 | 14,747 | 0 | 70 | 70 / 0 | 919 / 2,321 / 0 |
| deadline-5 | M3, d=1 | 18,797 | 14,747 | 4,050 | 70 | 70 / 0 | 1,300 / 1,940 / 0 |
| deadline-5 | M3, d=3 | 28,007 | 14,747 | 13,260 | 70 | 40 / 30 | 1,648 / 1,592 / 0 |
| deadline-5 | M3, d=5 | 37,427 | 14,747 | 22,680 | 90 | 40 / 50 | 1,912 / 1,328 / 0 |

## Result 2: the same comparison against the simple baseline

| policy | model | newest-first minus oldest-live-first, net | max |
| --- | --- | ---: | ---: |
| on-warning | M0, M1, M2, M3 (every d) | 11,526 | 70 |
| deadline-5 | M0, M1, M2, M3 (every d) | 11,907 | 70 |

The post-break part of the gain disappears entirely against this baseline, at every delay. The pre-break part loses
about a fifth (the part that was oldest-first spending tokens on records whose retention had already ended).

## Result 3: levels, by class

Mean continuity over the conditions in which the class is non-empty (2,520 for pre-break at risk, 1,512 for
post-break). `risk-first` equals `newest-first` and the clairvoyant bound in every cell below.

| policy, model | order | overall | pre-break at risk | post-break |
| --- | --- | ---: | ---: | ---: |
| on-warning, M0 | oldest-first | 50.2% | 21.0% | 0.0% |
| on-warning, M0 | oldest-live-first | 50.8% | 23.5% | 0.0% |
| on-warning, M0 | newest-first | 53.2% | 32.8% | 0.0% |
| on-warning, M1 | oldest-first | 58.8% | 21.0% | n/a |
| on-warning, M1 | oldest-live-first | 59.4% | 23.5% | n/a |
| on-warning, M1 | newest-first | 62.1% | 32.8% | n/a |
| deadline-5, M0 | oldest-first | 52.0% | 11.7% | 15.5% |
| deadline-5, M0 | oldest-live-first | 60.4% | 14.3% | 52.6% |
| deadline-5, M0 | newest-first | 62.9% | 24.0% | 52.6% |
| deadline-5, M1 | oldest-first | 51.9% | 11.7% | n/a |
| deadline-5, M1 | oldest-live-first | 52.6% | 14.3% | n/a |
| deadline-5, M1 | newest-first | 55.4% | 24.0% | n/a |

Under M2 the pre-break column is the M1 one and the post-break column is 100% by assumption.

## Answers

1. **How much of "up to 70" and "up to 100" comes from post-break records?** None of the 70 (on-warning, z=16, lead 8).
   All of the 100 (deadline-5, z=2, lead 1: the calendar policy does not start until year 5, after the break, and
   oldest-first then spends its tokens on records that are already unrecoverable). Over the whole deadline-5 grid,
   72% of the net gain is post-break.
2. **Does the newest-first gain survive M1 and M2?** Yes, at about 14,300 to 14,700 records net, maximum 70, never
   negative. M1 and M2 give identical differences between orders, because born-safe records neither queue nor vary.
3. **Does counting expired records as successes inflate the result?** It inflates levels, not differences. 209,520
   records expire before the break and are continuous under every order; they are why "overall" is around 50-60% while
   continuity of the records actually at risk is 12-33%. Any headline percentage should use the at-risk denominator.
   They contribute exactly 0 to every gain in Result 1. (Spending tokens on them is a separate matter; see Result 2.)
4. **What is theorem and what is a practically meaningful gain?** That newest-first attains the optimum for one break
   and a common retention period is Theorem I3, and the zero optimality gap here is a consequence of it, not evidence
   for it. The empirical content is the size of the gap between newest-first and what an operator would do without
   the theorem: about 9 to 10 percentage points of at-risk continuity on this grid, against oldest-live-first
   (23.5% to 32.8%; 14.3% to 24.0%). Whether that is large in a real archive is not shown: the grid is not calibrated.

## A dependency worth stating

`deadline-5` is calendar-driven in when it wants to renew, but in the oracle no policy can obtain a successor token
before `z - lead + lag`. So deadline-5 is **not** independent of the break year, and its results should not be read as
"what a fixed published date achieves regardless of when the break comes".

## Readiness definition (sensitivity)

Main definition A (external): the authority's preparation starts at the warning, `W = min(z, max(0, L - D))`.
Definition B (local): preparation cannot start before the archive exists, `W = max(0, min(z, L) - D)`. They differ only
when L > z and D > 0.

| policy, model | net gain over oldest-first, A | B | max, A | B |
| --- | ---: | ---: | ---: | ---: |
| on-warning, M0 | 14,266 | 14,420 | 70 | 70 |
| on-warning, M1 | 14,266 | 14,420 | 70 | 70 |
| deadline-5, M0 | 52,727 | 52,727 | 100 | 100 |
| deadline-5, M1 | 14,747 | 14,747 | 70 | 70 |

No conclusion above depends on the choice.

## Consequences for how the work is described

* The headline for renewal order should be the pre-break, at-risk figure (M1), with the simple baseline shown.
* "Up to 100 of 150 records" should not be quoted. It is a property of M0 ingestion combined with a queue that does not
  drop unrecoverable records.
* M0 results remain valid as statements about M0 and are not deleted.
