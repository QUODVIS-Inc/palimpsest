# Starting earlier and going faster (PAL-40, PAL-41)

Exploratory. `scripts/pal40.py`, `scripts/pal41.py`; results in `results/pal40.json`, `results/pal41.json`.

## Starting earlier (PAL-40)

**The defect.** `pal31_calibrated.commits()` takes a start time and never looks at creation times. Its early-start arms
could therefore re-hash objects that did not exist yet: up to 33% of the objects in some cells.

**The two models.**

- **S, static backlog.** Every object exists before processing starts. This is what the old code computes.
- **G, growing archive.** An object can start no earlier than `max(its creation, readiness of the new algorithm)`. A free
  processor takes the best-ranked object that exists and idles if none does. No preemption.

Both assume the operator chose to start before any public warning existed. How they would know is not modelled.

**Result.** On all 60 predeclared cells, S reproduces the committed numbers to within 0.001 points (the difference is the tie-breaking among equal file sizes, fixed here; see ERRATA), and **G gives the same numbers as
S**. The defect did not move any recorded result. The reason: objects were created over the 10 years before the warning,
so there was always other work to do, and every object that had to wait was caught up before the earliest possible
break. The same objects were done by the time it mattered, in a different order.

That is a property of those archives. A constructed case (added after seeing the result; W = 2 years, full pass 4 years,
start 1 year early) shows where it fails:

| Objects created over the last | 10 y | 2 y | 1 y | 6 months | 3 months | 5 weeks |
| --- | --: | --: | --: | --: | --: | --: |
| Gain assuming a static backlog | 25.0 | 25.0 | 25.0 | 25.0 | 25.0 | 25.0 |
| Gain respecting creation times | 25.0 | 25.0 | 25.0 | 12.5 | 6.2 | 2.5 |

**Rule.** An early-start gain may be quoted only for work that exists at the early start date.

If the new algorithm is usable only from halfway through the early period (arm `G+readiness`), the gain for an advance
of `e` equals the gain for `e/2`. An early start is worth nothing before there is something to migrate to.

## Three meanings of "twice as fast" (PAL-41)

With `t = a + b*s`:

- bandwidth x2: `a + (b/2)*s`
- fixed overhead x1/2: `a/2 + b*s`
- ideal x2: `(a + b*s)/2` (both halve; threads achieve this only if nothing is shared, which was not measured)

Gain in points of objects protected, G1, 41,000 observed sizes, base = size-free order, window derived from lambda:

| profile (phi) | lambda | smallest-first | start 25% of W earlier | bandwidth x2 | overhead x1/2 | ideal x2 |
| --- | --: | --: | --: | --: | --: | --: |
| host (0.97) | 1 | 11.9 | 9.3 | 12.4 | 0.6 | 12.4 |
| host | 2 | **46.4** | 12.3 | 35.8 | 0.8 | 37.0 |
| host | 4 | **66.4** | 6.2 | 23.0 | 0.4 | 24.5 |
| remote (0.59) | 2 | **37.5** | 12.4 | 20.5 | 12.7 | 37.2 |
| high-latency (0.07) | 1 | 2.1 | 9.4 | 1.3 | **12.4** | 12.5 |
| high-latency | 2 | 3.5 | 12.5 | 1.7 | **34.9** | 37.5 |
| high-latency | 4 | 1.7 | 6.2 | 0.8 | **21.8** | 25.0 |

What it would take to match smallest-first without reordering:

| profile | lambda | start earlier by | or multiply bandwidth by |
| --- | --: | --: | --: |
| host | 1 | 40% of W | 1.8 |
| host | 2 | 116% of W | 3.0 |
| host | 4 | 150% of W or more | 5.3 |
| high-latency | 2 | 7% of W | 34 |

No prices are attached to any intervention, so none of this says which is cheaper. "Start earlier" here assumes a static
backlog. All rows are G1; under G4 the reordering column is 0 and the others act on the single commit time.
