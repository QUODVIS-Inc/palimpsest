# PAL-29: estimands for the effect of renewal order

Numbers are in `results/pal29.json`; recompute with `python scripts/pal29.py`. Grid and simulator are PAL-21's, ingestion
model M1 (records created before the break), external readiness. Full enumeration; no sampling, so no confidence
intervals. Everything here is **exploratory**: these results were seen before any estimand was fixed.

## Definitions

For environment `i` with `n_i` at-risk records (created before the break, retention ending after it) and order `a`
renewing `k_i(a)` of them in time:

| estimand | definition | answers |
| --- | --- | --- |
| macro at-risk continuity | mean over eligible `i` of `k_i(a) / n_i` | how a randomly chosen **archive** fares |
| micro at-risk continuity | `sum k_i(a) / sum n_i` | how a randomly chosen **at-risk record** fares |
| paired difference | `(k_i(a) - k_i(b)) / n_i` for each eligible `i` | what switching from `b` to `a` does to one archive |
| continuous by expiry | records with retention ending at or before the break | nothing about renewal; reported separately |

An environment is eligible iff `n_i > 0`. **720 of 3,240 environments have no at-risk record and are excluded.** They are
not scored as 100%.

## Levels

| | on-warning, macro | on-warning, micro | deadline-5, macro | deadline-5, micro |
| --- | ---: | ---: | ---: | ---: |
| oldest-first | 20.96% | 20.29% | 11.69% | 15.01% |
| oldest-live-first | 23.47% | 21.89% | 14.30% | 16.67% |
| newest-first | 32.85% | 28.65% | 24.01% | 23.65% |

Records renewed in time, out of 170,640 at risk: on-warning 34,616 / 37,356 / 48,882; deadline-5 25,613 / 28,453 / 40,360.
A further 209,520 records are continuous because their retention ended before the break, identically under every order.

## newest-first against oldest-live-first

| | on-warning | deadline-5 |
| --- | ---: | ---: |
| net records | +11,526 | +11,907 |
| macro difference | +9.38 points | +9.71 points |
| micro difference | +6.75 points | +6.98 points |
| median paired difference | **0** | **0** |
| median paired difference among wins | +16.7 points | +16.7 points |
| 75th / 90th / 95th percentile | +7.5 / +30.0 / +55.6 | +7.5 / +30.0 / +62.5 |
| win / tie / loss | 849 / 1,671 / 0 | 874 / 1,646 / 0 |
| gain in (0, 10] points | 327 | 335 |
| gain in (10, 25] points | 230 | 258 |
| gain in (25, 50] points | 165 | 140 |
| gain above 50 points | 127 | 141 |
| maximum gain, one environment | 70 records | 70 records |
| maximum harm, one environment | none | none |

## Reading

* The mean hides the shape. **In about two thirds of eligible environments the order makes no difference at all**, and
  the median effect is zero. The average is produced by the remaining third, where the typical gain is large.
* Macro exceeds micro because the gain is larger, as a share, in environments with fewer at-risk records.
* "About 9 to 10 points", as reported after PAL-21, is the macro figure. Quoted without that word it overstates the
  per-record effect by roughly 2.7 points.
* No harm is observed, as Theorem I3 requires on this class (one break, common retention, unit cost). That column is
  not evidence about any other class.

## Rule for confirmatory work

PAL-26 must name its primary estimand before running. The recommendation from this analysis is the **macro paired
difference in at-risk continuity**, because the decision maker chooses one order for one archive, reported together
with the share of ties and the micro difference. This is a recommendation; it is fixed only when the PAL-26 protocol
is committed.
