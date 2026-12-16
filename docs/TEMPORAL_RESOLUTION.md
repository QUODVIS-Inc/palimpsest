# PAL-30: time resolution and what a policy may know

`python scripts/pal30.py` writes `results/pal30.json`; `tests/test_pal30.py`. All scenario distributions are synthetic
(class D).

## 1. How much does a one-year step cost?

20,000 scenarios, each defined in real-valued time: 10,000 records, a full pass lasting between one week and ten years
(log-uniform), renewal starting between year 0 and 5, a break between 0.05 and 5 years after the start. The reference is
the exact continuous-time count of records finished strictly before the break. Each scenario is then run on a grid with
a yearly, monthly, weekly or daily step. Annual throughput is identical at every resolution (capacity is accumulated, not
rounded per step), so only the rounding of the two dates differs.

Error in the share of records protected, against the continuous reference, in percentage points:

| step | rounding of start / break | mean | 95th pct. | share of scenarios off by > 10 points | "did the pass finish?" answered wrongly |
| --- | --- | ---: | ---: | ---: | ---: |
| year | late / early (conservative) | 24.38 | 100.0 | 40.7% | 21.1% |
| year | nearest / nearest | 7.42 | 56.9 | 13.9% | 6.4% |
| year | early / late (optimistic) | 6.25 | 35.9 | 21.1% | 7.5% |
| month | conservative | 1.60 | 5.6 | 2.8% | 1.5% |
| month | nearest | 0.37 | 1.5 | 0.5% | 0.3% |
| month | optimistic | 0.92 | 4.4 | 1.8% | 1.0% |
| week | conservative | 0.26 | 1.1 | 0.3% | 0.3% |
| week | nearest | 0.09 | 0.4 | 0.0% | 0.1% |
| week | optimistic | 0.25 | 1.1 | 0.2% | 0.3% |
| day | conservative | 0.04 | 0.15 | 0.0% | 0.0% |
| day | nearest | 0.01 | 0.05 | 0.0% | 0.0% |
| day | optimistic | 0.03 | 0.15 | 0.0% | 0.0% |

Readings:

* A yearly step is not a harmless coarsening. With the rounding convention alone, the mean error moves between 6 and 24
  points, which is as large as or larger than the policy effects reported on the yearly grid (PAL-29: macro 9.4 points
  between orders).
* This does **not** show that the yearly-grid results are wrong. Those results are exact statements about a model whose
  events happen on year boundaries. It shows that they cannot be transferred to an archive whose full pass takes months
  without re-running at a finer step. BSI TR-03125 M.3 describes hash-tree renewal of large archives as taking months.
* The distribution of scenarios is chosen, so the percentages are properties of that distribution. The comparison between
  rows is the result.
* The continuous count is itself available in closed form for this scenario class. Where that is so, there is no reason
  to discretise at all.

## 2. The events that are different events

| event | symbol in the yearly grid | separated? |
| --- | --- | --- |
| actual break | `z` | yes; scoring only |
| public advisory | `z - lead` | yes |
| operator awareness of the advisory, and time to act | `z - lead + lag` | advisory is separated; awareness and mobilisation are one parameter (`lag`) |
| operator awareness of the break itself | `z + delay` (section 4) | yes, in `pal30.oldest_live_first` |
| timestamp service readiness | `ready` (section 3); in PAL-19/21 external readiness was tied to `z - lead + lag` | yes, in section 3 |
| migration start | first renewal year | derived from policy and readiness |
| processing completion | year in which a record's unit of capacity is spent | **not** separated from commitment on the yearly grid |
| evidence commitment | commit time in `palimpsest/resources.py` | yes, in PAL-24 |

## 3. A calendar policy is only a calendar policy if readiness is exogenous

The policy called `deadline-5` in PAL-19 and PAL-21 starts at `max(5, z - lead + lag)`, because external readiness was
defined from the advisory. It therefore depends on the break year and the warning lead. Separating the two, on the same
grid (M1, newest-first, macro at-risk continuity over the 2,520 eligible environments):

| policy | service ready in year | all | lead 1 | lead 5 | lead 12 |
| --- | ---: | ---: | ---: | ---: | ---: |
| calendar (year 5), exogenous readiness | 0 or 3 | 46.84% | 46.8 | 46.8 | 46.8 |
| calendar (year 5), exogenous readiness | 8 | 37.78% | 37.8 | 37.8 | 37.8 |
| calendar (year 5), warning-dependent readiness (= `deadline-5`) | — | 24.01% | 5.4 | 29.3 | 44.4 |
| warning-driven (= `on-warning`) | — | 32.85% | 7.4 | 39.8 | 60.9 |
| readiness-only | 0 | 64.48% | 64.5 | 64.5 | 64.5 |
| readiness-only | 3 | 53.31% | 53.3 | 53.3 | 53.3 |
| readiness-only | 8 | 37.78% | 37.8 | 37.8 | 37.8 |

So any earlier sentence of the form "a fixed calendar date does worse than acting on the warning" is a statement about
warning-dependent readiness. With a service that is ready by year 3, the same calendar date gets 46.8% against 32.9% for
acting on the warning: the overall comparison reverses. It reverses at leads of 5 years or less and not at leads of 8
or 12. These policies also differ in when
they stop and therefore in how much capacity they spend; no cost is charged here, so the table is not a recommendation
to start early.

## 4. What does oldest-live-first observe?

The order skips two kinds of record: those whose retention has ended (known from the operator's own schedule) and those
the break has already made unrecoverable (known only if the operator knows of the break). We let the operator learn of
the break 0, 1 or 3 years after it, or never.

| | at-risk records retained | post-break records retained |
| --- | ---: | ---: |
| on-warning, M1 or M0, any delay | 37,356 | 0 |
| deadline-5, M1, any delay | 28,453 | 0 |
| deadline-5, M0, known at once | 28,453 | 55,800 |
| deadline-5, M0, known after 1 year | 28,453 | 52,070 |
| deadline-5, M0, known after 3 years | 28,453 | 43,330 |
| deadline-5, M0, never | 28,453 | 19,070 |

The PAL-21 headline (at-risk records, M1) does not depend on the operator knowing that the break has happened. The
post-break numbers under M0 do, heavily. Any result for oldest-live-first that counts records created after the break
must state the awareness assumption.
