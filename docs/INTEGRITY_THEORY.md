# Integrity under capacity-limited renewal: statements and proofs

These are statements about the model in `palimpsest/integrity_oracle.py`. They are elementary, and the scheduling
content is classical (unit jobs with release dates and deadlines). They are written down so that claims elsewhere in
the repository have a definite scope. Every statement is checked against the replay model, and Theorem I3 against an
exhaustive search, in `tests/test_integrity_theory.py`; the tests are not the proofs.

## 0. Model

* Time is in integer years. Cohort `c` is a set of records created in year `c`. Creation years are distinct.
* Every record starts with evidence under the starting algorithms, which become forgeable in year `z` (the break).
  The successor algorithms never break.
* A renewal replaces nothing and appends a link under the successor algorithms. A policy determines the set `Y` of
  years in which renewals can be issued (warning, service lag and outages are all inside `Y`). In each year of `Y`
  at most `C` records that exist and have not yet been renewed are renewed. A renewed record is not renewed again.
* A record from cohort `c` must be provable until `c + R`, and `c + R` lies within the horizon.

From the definition of `continuity`, a record of cohort `c` has unbroken evidence if and only if exactly one of the
following holds:

1. **expired**: `c < z` and `c + R <= z`;
2. **at risk and saved**: `c < z < c + R` and the record is renewed in some year `y` with `c <= y < z`;
3. **born broken and saved**: `c >= z` and the record is renewed in year `c`.

A renewal in the year `z` or later does nothing for a record created before `z`. This irreversibility is the feature
that distinguishes the problem from migration planning with a cost that keeps accruing.

## Theorem I1 (the closed form is exact)

*Under the model above, for oldest-first, newest-first and risk-first order, `analytic_exact` equals the share of
records for which `run` followed by `continuity` reports unbroken evidence.*

**Proof.** In each year the replay sorts the existing records by a key whose leading components depend only on the
creation year (and on `R` and `z`, which are common to all records), with the record id as the final tie-break, and
renews the first `C` unrenewed records in that order. Let `u_c(y)` be the number of unrenewed records of cohort `c`
before year `y`. The number renewed from each cohort in year `y` is obtained by walking the cohorts in key order and
taking `min(remaining budget, u_c(y))`, which is a function of the vector `u(y)` alone. Hence the map from the replay
state to the vector `u` commutes with the transition (the chain is exactly lumpable). By the characterisation 1–3, the
number of records of cohort `c` with unbroken evidence is a function of `c` and of the per-year numbers renewed from
`c`. `analytic_exact` computes precisely this recursion and this function. ∎

The assumptions are used. If creation years repeat, or a successor algorithm can break, the statement is not claimed.

## Effective window

For the `on-warning` policy with warning lead `L`, service lag `D >= 0` and no outage, renewals can be issued in the
years `y` with `max(0, z - L + D) <= y < z`. The number of such years is

    W_eff = min(z, max(0, L - D)).

The candidate `max(0, min(z, L) - D)` is a different quantity. It would be correct if the service lag were counted
from `max(0, z - L)`, i.e. if a warning that predates the archive only reached the timestamp authority when the
archive opened. In this model the authority's clock starts at `z - L`. At `z = 2, L = 5, D = 4` the model has one
renewal year and the candidate gives none
(`test_the_window_formula_with_the_lag_inside_the_minimum`). With an outage, `W_eff` is the number of years in the
interval that are outside the outage.

The two definitions are used as follows. **A, external readiness** (the formula for `W_eff` above) is the main
definition and is what the oracle implements: preparation at the authority starts with the global warning. **B, local
readiness**, `max(0, min(z, L) - D)`, is a sensitivity analysis for settings in which preparation cannot start before
the archive exists. Neither is claimed to be the right one in general. Results under both are in
`BORN_BROKEN_AUDIT.md`.

Because readiness gates every policy, calendar-driven policies such as `deadline-5` also depend on `z` in this model.

## Theorem I2 (how many at-risk records can be saved)

*Let `J` be the at-risk records, with release years `c_j < z`, and let the renewal years be `s, ..., z-1`. Put
`r_j = max(c_j, s)`. The largest number of records in `J` that can be renewed before `z` is*

    K(C) = min over t in {s, ..., z} of  #{ j : r_j < t } + C (z - t),

*and it is attained by every order that, in each year, renews `min(C, number of released unrenewed records in J)`
records of `J`.*

**Proof.** Upper bound: for any `t`, the saved records either have `r_j < t` or are renewed in one of the `z - t` years
`t, ..., z-1`, of which there are `C (z - t)` slots. Attainment: take a schedule that is work-conserving on `J`. If
every year in `[s, z)` uses all `C` slots, it saves `C (z - s)`, the term `t = s`. Otherwise let `t - 1` be the last
year with an unused slot. All records with `r_j < t` were renewed by the end of year `t - 1`, and every year from `t`
on is full with records having `r_j >= t`, so the schedule saves `#{ j : r_j < t } + C (z - t)`. ∎

This is the processor-demand argument for a common deadline; no novelty is claimed for it.

### Corollary I2.1 (minimum capacity)

*All records in `J` can be saved if and only if `W_eff >= 1` and*

    C >= max over t in {s, ..., z-1} of  ceil( #{ j : r_j >= t } / (z - t) ).

### Corollary I2.2 (utilisation is necessary and not sufficient)

Let `rho = C W_eff / |J|`. The term `t = s` gives `K(C) / |J| <= min(1, rho)`. The converse fails. Take 75 records
created in year 0, 75 in year 4, `z = 5`, `L = 5`, `D = 0`, `C = 30`. Then `rho = 1`, but at most 30 of the second
cohort can be renewed (only year 4 is available to them), and `K = 105`: **30% of the archive is lost at
utilisation one** (`test_utilisation_of_one_is_not_sufficient`). `rho >= 1` is sufficient when every at-risk record
already exists at the start of the window.

A summary statistic of the form "capacity times window over archive size" therefore should not be used as a
predictor of loss for an archive that is still growing.

### Boundary cases

The min-cut `K` is the primary statement; `rho` is an auxiliary summary and is undefined in one case.

| case | `K(C)` | `rho = C W_eff / \|J\|` | can every record in `J` be saved? |
| --- | --- | --- | --- |
| `J` empty | 0 | undefined (division by zero) | yes, vacuously, for any `C` including 0 |
| `J` non-empty, `W_eff = 0` | 0 | 0 | no, for any `C` |
| `J` non-empty, `C = 0` | 0 | 0 | no |

Corollary I2.1's condition `W_eff >= 1` is for non-empty `J`. `test_min_cut_boundary_cases` checks all three against
exhaustive search.

### Corollary I2.3 (when capacity has any effect)

*Assume no record's retention ends before `z` and the policy is `on-warning`. For `C1 < C2`, `K(C1) != K(C2)` if and
only if `W_eff >= 1` and `K(C1) < |J|`.*

**Proof.** If `W_eff = 0` both values are 0, and if `K(C1) = |J|` both equal `|J|` because `K` is non-decreasing.
Otherwise the term `t = z` equals `|J| > K(C1)`, so every minimiser at `C1` has `t < z`. Each term with `t < z` is
strictly increasing in `C` and the term `t = z` exceeds `K(C1)`, hence `K(C2) > K(C1)`. ∎

This is the condition behind PAL-14. On the published integrity grid (150 records, `C` in {30, 300}), leads of 0 and
−3 give `W_eff = 0`, and at lead 5 with lag 0 a window of five years is enough for `C = 30` except where the start of
the archive truncates it.

## Theorem I3 (an optimal order that needs no forecast)

*Under the model of section 0, for every set `Y` of renewal years, both risk-first and newest-first maximise the number
of records with unbroken evidence, over all allocations of the yearly capacity, including clairvoyant ones.*

**Proof.** By the characterisation 1–3, a renewal in a year `y < z` can only help an at-risk record, and a renewal in a
year `y >= z` can only help a record of cohort `y`. Renewals before and after `z` therefore contribute to disjoint sets
of records, and it suffices to be optimal in each part.

*Years before `z`.* By Theorem I2 (whose proof does not need the years to be consecutive if `z - t` is replaced by the
number of years of `Y` in `[t, z)`), any order that is work-conserving on the at-risk records is optimal. Risk-first is
so by definition. For newest-first, note that `R` is common to all records, so `c + R > z` holds for a cohort if and
only if it holds for every newer cohort: every existing at-risk cohort is ahead of every expired one. Hence
newest-first also never spends a slot on an expired record while an at-risk record is waiting.

*A year `y >= z`.* The only records that can gain are those of cohort `y`, and at most `min(C, |cohort y|)` of them.
Cohort `y` is the newest existing cohort, and under risk-first it has the latest expiry among unexpired cohorts, so
both orders serve it first and attain the bound. ∎

Newest-first uses only the creation year. It needs neither a forecast of `z` nor the retention period. Oldest-first,
which is what the benchmark's schemes do, has neither guarantee: it spends early slots on records that may expire
before the break, and after the break it spends every slot on a backlog that can no longer be helped.

**Where this stops being true.** The proof uses one break and a common retention period. With different retention
periods, newest-first is no longer optimal and the right key is the end of retention, latest first (Theorem I4 in
`HETEROGENEOUS_RETENTION.md`). With two breaks, or successor algorithms that can break, a renewal can be needed twice and
the separation into before and after fails; that case is not covered. The part of the gain over oldest-first that
depends on records created after the break is separated out in `BORN_BROKEN_AUDIT.md`.

**Scope.** As recorded in `docs/RELATED_WORK.md` section 2, timestamp renewal under RFC 4998 can be batched over a hash
tree, in which case a per-record `C` does not bind. These results are about renewal work that is per record, such as
hash-tree renewal over data that must be read back.

## Measured size of the effect

`python scripts/pal19.py` (about 2 s, deterministic) writes `results/pal19.json`. 15 cohorts of 10 records created in
years 0–14; break year 2, 4, ..., 30; lead 1, 2, 3, 5, 8, 12; capacity 1, 3, 10, 30; lag 0, 2, 4; retention 5, 10, 20:
3,240 fully enumerated conditions per policy.

| | `on-warning` | `deadline-5` |
| --- | ---: | ---: |
| mean share kept, oldest-first | 0.50234 | 0.52048 |
| mean share kept, newest-first | 0.53169 | 0.62897 |
| mean share kept, risk-first | 0.53169 | 0.62897 |
| conditions where oldest-first is strictly below the optimum | 894 / 3,240 | 1,912 / 3,240 |
| conditions where oldest-first is above it | 0 | 0 |
| conditions where newest-first differs from risk-first | 0 | 0 |
| largest gap, records out of 150 | 70 | 100 |

The means weight the grid points equally and are properties of this grid (see `docs/FACTOR_SENSITIVITY.md`); the zero
counts are what Theorem I3 predicts.
