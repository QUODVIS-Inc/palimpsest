# PAL-23: renewal order when retention periods differ

Code: `scripts/pal23.py`. Results, including the smallest counterexamples in machine-readable form:
`results/pal23.json`. Tests: `tests/test_heterogeneous_retention.py`.

## Formal statement

A record `j` is a pair `(c_j, e_j)`: created in year `c_j`, retention ending in year `e_j > c_j`. The starting
algorithms become forgeable in year `z`. `Y` is a finite set of renewal years, and in each `y` in `Y` at most `C_y`
records that exist and have not been renewed can be renewed. A record with `c_j < z` is **kept** if `e_j <= z` or it is
renewed in some year `y` with `c_j <= y < z`.

*Latest-expiration-first* (LEF): in each year of `Y`, renew the `C_y` existing unrenewed records with the largest `e_j`
(all of them if there are fewer), ties broken arbitrarily.

**Theorem I4.** *For every finite set of records, every `Y`, every capacity sequence `(C_y)` and every `z` greater
than all creation years, the schedule produced by LEF keeps as many records as any schedule, including one chosen with
knowledge of `z`. LEF does not read `z`, so one and the same schedule is optimal for all `z` simultaneously.*

## Assumptions

1. One break; successor evidence never breaks.
2. Every record under consideration is created before the break.
3. Unit cost: renewing any record uses one unit of the year's capacity.
4. Unit value: every kept record counts the same.
5. `Y` and `(C_y)` do not depend on the order in which records are served.
6. A renewal is atomic within its year, and a renewed record needs no further renewal.

Different retention periods, gaps in `Y` (outages) and capacity that varies by year are all allowed.

## Proof

Fix `z`. Records with `e_j <= z` are kept by every schedule. Let `J_z = { j : e_j > z }`; only these can be affected.
Every record in `J_z` has a strictly larger expiry than every record outside `J_z`, so in any year in which a record
of `J_z` is waiting, LEF serves waiting records of `J_z` before any other. Hence LEF renews
`min(C_y, number of existing unrenewed records of J_z)` records of `J_z` in every year `y`: it is work-conserving on
`J_z`. All records of `J_z` have the same deadline `z`, so by the argument of Theorem I2 (with `C (z - t)` replaced by
the sum of `C_y` over the years of `Y` in `[t, z)`) a schedule that is work-conserving on `J_z` renews the maximum
possible number of them before `z`. The choice of schedule did not use `z`. ∎

Theorem I3's statement for pre-break records is the special case `e_j = c_j + R`, in which LEF is newest-first.

## Computational validation

| check | size | result |
| --- | ---: | --- |
| exhaustive: 1–3 records, created 0–3, expiry up to 6, every non-empty set of renewal years in 0–4, capacity 1 and 2, every admissible `z`; optimum by max-flow | 325,376 instances | LEF below the optimum in 0 |
| random: 4–40 records, expiry up to 34, 1–12 renewal years, capacity 1–4 | 20,000 instances | LEF below the optimum in 0; also 0 with ties broken at random |
| max-flow against enumeration of all schedules | 1,500 instances | equal on all |
| one fixed schedule against enumeration, for every `z` up to 11 | 600 record sets | equal on all |
| per-record outcomes against `integrity_oracle.continuity` | 16,770 schedules | equal on all |

The tests are a check on the proof and on the code. They are not the proof.

## Other orders

On the 20,000 random instances (optimum: 388,112 records kept in total):

| order | records kept | instances below the optimum |
| --- | ---: | ---: |
| latest-expiration-first | 388,112 | 0 |
| risk-first (knows `z`) | 388,112 | 0 |
| random among unexpired records | 369,229 | 7,923 |
| newest-first | 365,440 | 9,090 |
| oldest-first | 349,707 | 11,532 |
| earliest-expiration-first, skipping expired records | 339,000 | 11,105 |

These frequencies belong to this sampling distribution and are not estimates of anything about real archives.
Earliest-expiration-first, the natural rule for ordinary deadline scheduling, is the wrong rule here: a record's
retention end is not the deadline for renewing it. The deadline is `z`, for all of them, and a record that expires
soon is the one most likely not to need renewal at all.

## Counterexamples

Smallest instances found by the exhaustive search (capacity 1, two records, one renewal year):

| order | records (created, expires) | renewal year | break | kept | optimum |
| --- | --- | ---: | ---: | ---: | ---: |
| oldest-first | (0, 1), (1, 3) | 1 | 2 | 1 | 2 |
| newest-first | (0, 3), (1, 2) | 1 | 2 | 1 | 2 |
| earliest-expiration-first | (0, 1), (0, 2) | 0 | 1 | 1 | 2 |

So the recommendation "newest first" from Theorem I3 does **not** survive different retention periods.

Where the assumptions are needed:

* **Assumption 2 (no post-break records), under ingestion model M0.** Capacity 1, one renewal year, 2. Records (0, 10)
  and (2, 3). If the break is in year 2, only renewing the second record gains anything; if it is in year 3, only
  renewing the first is optimal. No policy that does not know whether the break has already happened is optimal in
  both. A policy that is told when the break happens can be: LEF before, records created in the current year first
  after.
* **Assumption 4 (unit value).** Capacity 1, renewal in year 0. A record worth 2 expiring in year 5 and a record worth 1
  expiring in year 10. With the break in year 4 the first should be renewed; with the break in year 6 the first is safe
  anyway and the second should be renewed. No order that ignores `z` is optimal in both.
* **Assumption 3 (unit cost).** Capacity 2, renewal in year 0, break in year 5. A record of cost 2 expiring in year 10
  and two records of cost 1 expiring in year 9. LEF keeps 1; the optimum is 2. This fails even with `z` known; with
  general costs and known `z` the single-year problem contains knapsack.

Assumptions 1, 5 and 6 are not tested here. Multiple breaks are PAL-27.

## Relation to prior work

The mathematics is not new. The sets of records that can be renewed by a given schedule of slots form a transversal
matroid, and LEF is the greedy algorithm for it with records ranked by expiry. Gale (1968, J. Combin. Theory 4(2),
176–180, doi:10.1016/S0021-9800(68)80039-0) shows that the greedy basis of such a system dominates every other
assignable set rank by rank, which gives optimality for every threshold "`e_j > z`" at once. The variation here, that
the slots usable for the count are also cut off at `z`, is absorbed by the fact that LEF builds its schedule in time
order, as the proof above shows.

What this project can claim is the identification: for evidence renewal before an unknown break, the right priority
key is the end of the retention period, latest first, and no forecast of the break year is needed. It should be
presented as an application of a classical result.

## Operational interpretation

If renewal is per record, all records cost about the same to renew, and all count the same, then a backlog should be
worked through in decreasing order of retention end date. An archive normally knows that date. Working by age in
either direction, or "expiring soonest first", has no such guarantee.

## Limitations

The result says nothing when renewal can be batched (see `RENEWAL_SEMANTICS.md`), when cost is proportional to file
size and sizes differ, when some records matter more, or when there may be a second break. No real archive's
distribution of retention periods, sizes or renewal throughput has been used.
