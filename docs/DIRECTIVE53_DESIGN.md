# Directive 5.3: design, fixed before the runs

Written 2026-12-16 and committed before any of the scripts below existed or ran. Everything here is **exploratory**.
Nothing here is the PAL-26 confirmation experiment, which is not run. Deviations made later are listed at the bottom.

## What was known when this was written

- All results through P1-B (`results/pal31_calibrated.json`, `pal33.json`, `pal34.json`, `pal38.json`).
- From reading sources today: BSI TR-03125 M.3 describes hash-tree renewal as one new tree over all stored objects,
  closed by one timestamp. So the case "no record is protected until all are" (G4 below) is not a hypothetical. This
  motivated putting the commitment structure into every experiment as an explicit label.
- From reading code: `pal31_calibrated.commits()` does not look at creation times, so its early-start arms can
  process records before they exist.

## Common definitions

- Object `j` has size `s_j`, processing time `t_j = a + b*s_j`. A policy is an order.
- A **commit unit** is a set of objects whose new evidence comes into existence at one instant: when its last member
  has been processed, plus a commit latency `tau`. An object is protected at break time `z` iff its unit's commit
  time is strictly less than `z`.
- **G1** every object is its own unit. **G2** fixed units given by the data (here: PyPI project), processed
  contiguously. **G3** consecutive batches of `B` objects in processing order. **G4** one unit: all objects.
- `lambda = full pass time / W`, where `W` is the mean of the break-time distribution `z ~ U(0.5W, 1.5W)`.
  `phi = b*sum(s) / sum(t)`, the size-dependent share of processing time.
- Break times are integrated on a fixed grid of 401 quantiles, not sampled.
- Where retention is not the subject, no object expires before `1.5W`, so every object is at risk and nothing is
  skipped. Where retention is the subject, an object whose retention has ended is skipped when reached.
- **Reference policy**: latest-expiration-first (LEF) with retention ends drawn independently of size, i.e. a
  size-free order. Where a size-free baseline other than LEF could be stronger, the best size-free policy is chosen on
  separate development archives and applied unchanged (no per-cell post-hoc choice).

## Phase A

### PAL-39, Experiment C (`scripts/pal39.py`)

Physical seconds, no renormalisation. Object populations: (i) the 41,000 observed files, each once (**observed
sizes**); (ii) 1e6, 1e7, 1e8, 1e9 objects represented by 41,000 blocks, each block standing for `n/41000` objects of
one resampled size (**extrapolated**, 20 resamples). Cost profiles: the three of PAL-31-calibrated. Exogenous windows:
1 hour, 1, 7, 30, 90, 365 days. Outputs: full-pass time, lambda, U1 for LEF and smallest-first, their difference, and
whether the whole archive can finish before the earliest break time. A second table gives the window-derived view
(lambda in 0.5, 1, 2, 4) for population (i), labelled as derived. Measurement-error sensitivity: `a` and `b` each
multiplied by 0.5 and 2 at population 1e8.

### PAL-40, early start (`scripts/pal40.py`)

The same 60 cells, streams and archives as `pal31_calibrated`. Arms: LEF started `e*W` before the warning,
`e` in 0.10, 0.25, 0.50, under
- **S** (static backlog): every object exists before processing starts. Must reproduce the committed numbers exactly.
- **G** (growing archive): the committed creation times (uniform on the 10 years before the warning); an object can
  start no earlier than `max(creation, readiness)`; when the processor is free it takes the best-ranked object that
  exists, and idles if none does.
- **G + readiness**: as G, with the new algorithm usable only from `-0.5*e*W`.
Both S and G assume the operator decided to migrate before any warning existed; nothing here models how they would know.

### PAL-41, interventions (`scripts/pal41.py`)

Population: 41,000 observed files. `phi` follows from the profile. lambda in 0.75, 1, 1.5, 2, 4 (window derived from
the base full pass). Base: LEF, G1. Interventions: smallest-first; start 10/25/50% of `W` earlier (static backlog);
bandwidth x2 (`a + (b/2)s`); overhead x1/2 (`a/2 + bs`); ideal 2x (`(a+bs)/2`). Reported: U1 gain in points, and the
start advance and bandwidth multiplier that would match smallest-first's gain (bisection; "unreachable" if infinite
bandwidth does not). No costs are attached to interventions, so no statement about cost-effectiveness is made.

### PAL-42, commitment (`scripts/pal42.py`)

Source check first (`docs/EVIDENCE_COMMITMENT.md`). Model: the 41,000 observed files, host and high-latency profiles,
lambda in 0.75, 1, 1.5, 2, 4, structures G1, G2 (projects), G3 (B = 100, 1,000, 10,000), G4; `tau = 0`, with a latency
sensitivity `tau` in {0.001, 0.01} W per unit for G3. For G2 the between-unit and within-unit orders are varied
separately. Statements to check, written before running:
1. G4 without skipping: U1 is identical for every order.
2. G4 with skipping of expired objects: order can change the commit time. A two-object counterexample should exist.
3. G2 without skipping, contiguous units: U1 is invariant to the within-unit order.
4. G3: the smallest-minus-LEF gain shrinks as `B` grows (expected, not proved).

## Phase B

### PAL-43, objectives (`scripts/pal43.py`)

41,000 observed files, host profile, G1 processing, lambda in 1, 2, 4, retention non-binding. Policies: LEF,
smallest-first, largest-first, random, project-smallest-total-first (contiguous), project-fewest-files-first
(contiguous). Objectives: U1 records; U2 bytes; U3 share of projects with all files committed; U4 probability that
everything is committed before `z`; U5 records weighted by i.i.d. lognormal(0,1) weights, 50 draws, exploratory. Outputs:
policy x objective table, pairwise reversals, regret of optimising one objective and being scored on another, Pareto set
over (U1, U2, U3).

### PAL-44, sample dependence (`scripts/pal44.py`)

Statistic: smallest-minus-LEF U1 gain, host profile, G1, lambda = 2, and `phi`. Variants: file bootstrap (500),
project cluster bootstrap on the anonymised `project` column (500), largest 1 / 5 / 10 projects by bytes removed, size
caps at the 99th and 99.9th percentile, lognormal matched to the log-size moments, Pareto with alpha 1.1 and 1.5 matched
to the median. The extraction rule is not changed.

### PAL-45, regime map (`scripts/pal45.py`)

Grid: lambda in 0.5, 0.75, 1, 1.5, 2, 3, 4, 8; phi in 0, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, set by choosing `a` and `b`
on the observed sizes; structures G1, G3 (B = 1,000), G2 (projects), G4; objectives U1, U2. In each cell: gain of the
better of {smallest-first, largest-first} chosen per objective a priori (smallest for U1, largest for U2), of a 25%
earlier start, of bandwidth x2, of overhead x1/2. Counterexample search: at fixed (lambda, phi), replace the observed
sizes by constant sizes and by the matched lognormal and record cells where the ordering gain differs by more than 5
points. Retention sensitivity on 5,000 resampled objects: retention independent of size, positively and negatively
rank-correlated, common.

## Stopping rules

As in Directive 5.3 section 15. In particular, if the gains of ordering exist only under G1 or small-unit G3, that is
the headline and no feature is added to work around it.

## Deviations

1. **G4 commit time is computed with `math.fsum`.** With a plain cumulative sum, two orders gave full-pass times that
   differed in the last bit, and one break-time grid point lies exactly on the full pass at lambda = 1, so G4 showed
   a spurious -0.25 point "ordering effect". Found on the first run of PAL-42; a test now covers it.
2. **PAL-40 has one added, post-hoc case** (`young_archive`). The 60 predeclared cells came out identical between S and
   G, which left open whether the correction can matter at all. The added case is constructed so that it can and is
   not evidence about how often it does.
3. **PAL-45 under G2**: "smallest-first" and "largest-first" are not defined for units with several members. The
   size-aware rule used is units in ascending processing time per unit of the objective (per file for U1, per byte
   for U2). Members inside a unit are in file order.
4. **PAL-40 and PAL-45 deadlines**: found by CI after the results were first committed. `pal31_calibrated.deadlines`
   ranks file sizes with numpy's default sort, so which of two equally large files gets the earlier deadline depends
   on the CPU. The new scripts pass it ranks with ties broken by file position. This moves PAL-40's arm S by at most
   0.001 points from the older committed values. No conclusion changes.
