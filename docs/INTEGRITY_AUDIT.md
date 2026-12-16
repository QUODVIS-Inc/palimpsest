# Integrity track: independent verification

Directive 3.0, Phase D. An independent reference model (`palimpsest/integrity_oracle.py`) built from the
standards rather than from the benchmark: it imports nothing from `palimpsest.schemes`,
`palimpsest.runner` or `palimpsest.model`, performs no cryptography, and knows nothing about how the
integrity track is organised.

The question Phase D was given: **the integrity track reports that warning lead explains 73–99% of the
variance in its results. Is that a finding about archives, or a consequence of how the experiment was
set up?** The answer is below and it is the second.

## 1. The headline result is an artefact of the chosen factor levels

The integrity grid uses three warning leads (5, 0, −3 years), two renewal capacities (30 and 300 records a
year) and two timestamp-authority lags (0 and 4 years), over 150 records.

Work out what those levels can produce. With one break in year `z`, a policy that renews on warning, and a
timestamp authority that adopts the new algorithm `lag` years after the operator learns of the break, the
archive has `lead − lag` years of renewal before the break and renews `capacity × (lead − lag)` records:

| lead | lag | renewal years | records renewed at capacity 30 | at capacity 300 |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 0 | 5 | 150 of 150 — **all** | 150 of 150 — **all** |
| 5 | 4 | 1 | 30 of 150 | 150 of 150 — **all** |
| 0 | 0 or 4 | 0 | **none** | **none** |
| −3 | 0 or 4 | 0 | **none** | **none** |

Capacity changes the answer in exactly one of the six (lead, lag) cells. In the other five, 30 a year is
already enough or no capacity would help. **The experiment could not have found capacity to matter.**

Measured on the independent model, with first-order variance shares over the same factors:

| factor | share on the original levels | share when capacity levels separate |
| --- | ---: | ---: |
| warning lead | **0.743** | 0.214 |
| renewal capacity | 0.026 | **0.448** |
| timestamp-authority lag | 0.022 | 0.052 |
| break year | 0.025 | 0.020 |

The second column uses leads of 1, 2, 3, 5, 8 and 12 years and capacities of 1, 3, 10, 30, 100 and 300 a
year — ranges in which both factors can bind. **The ranking reverses.** The original grid produces seven
distinct outcomes; the separating grid produces thirty-one.

**Conclusion.** "Warning lead explains most of the variance" is a statement about the levels this benchmark
chose, not about long-term archives. It should not be reported as a finding, and `STRESS_INTEGRITY.md`'s
factor table should carry this qualification. A variance share on a fixed grid is a property of the grid.

## 2. The quantity behind it is elementary

What the integrity track measures reduces, wherever one break dominates, to

> **kept = min(1, capacity × (lead − lag) / records)**, plus records whose retention expired before the break

which is a deadline-scheduling statement, not a cryptographic one. Capacity-limited migration under a
deadline already has a literature — `pqcplan` models PQC migration as a multi-mode multi-skill
resource-constrained project scheduling problem minimising expected quantum exposure — and this project
should cite it rather than re-derive it. See `docs/RELATED_WORK.md`.

## 3. Does a closed form reproduce the simulation? Almost

The integrity analogue of H5. `integrity_oracle.analytic_exact` carries counts per creation year rather
than records, honours the renewal order, and never replays. Against the event-level model over 6,000
random conditions crossing break year, warning lead, capacity, timestamp lag, retention period, record
count, renewal order and six policies:

> **disagreements: 9 of 6,000 (0.15%), largest 0.333**

So the integrity track is, like the confidentiality track, very nearly a calculation — but **not exactly**,
and the residue is informative. Every remaining disagreement involves renewal in the same year a record is
created, where whether the record ever depended on the old algorithms turns on the order in which that
year's budget was spent. That is a genuine coupling between scheduling and record identity, and it is the
kind of condition H5 names as requiring simulation.

## 4. What is separated, and why it must be

The directive asks for genuine acceptance, false rejection, false acceptance, evidence continuity,
verification availability and authenticity preservation to be reported apart. Doing so exposed something
the single "forgery accepted" number was hiding:

**False rejection and false acceptance are the same structural event seen by two verifiers.** A record
whose evidence chain has a gap cannot be proved to predate the break; a forgery made after the break
cannot be shown not to. A *strict* verifier, demanding an unbroken chain, turns every gap into a false
rejection and accepts no forgery. A *lenient* verifier, accepting any signature under an algorithm it has
not yet deprecated, rejects nothing genuine and accepts every forgery over a gap. One number for "errors"
conceals which verifier is assumed. The oracle reports both, and `evidence_continuity` separately as the
verifier-independent quantity.

**Verification availability** is separate again: a renewal that the timestamp authority cannot issue —
because it has not adopted the new algorithm, or is in an outage — leaves a record whose evidence is
incomplete for a reason that is nobody's cryptographic failure.

## 5. Renewal order matters, and the benchmark's order is wasteful

Building the closed form surfaced a modelling point the track had not made. The benchmark renews
oldest-record-first, which is the obvious implementation. But the oldest records are the ones whose
retention is closest to expiring, and **a record that expires before the break never needed renewing at
all**. A risk-first order — at-risk records first, longest remaining retention first — strictly dominates
oldest-first whenever capacity binds and some retention expires before the break.

Both orders are implemented (`Archive.order`) and both are reproduced by the closed form. This is a small
result but it is a real one about renewal policy, and it belongs to scheduling rather than to cryptography.

## 6. What this does not establish

Nothing here is a security proof. Break years are test conditions supplied by the caller, exactly as in the
confidentiality track; a statement that a record "is authentic" means "is authentic in this model, under
these assumed break years". The oracle does not evaluate any signature scheme, does not model
implementation flaws, and does not establish conformance with RFC 4998 or ETSI TS 119 511 — it models the
renewal obligation those documents state, which is a different thing from conforming to them.

The oracle was also written by the same author as the benchmark, in the same week. It is independent of the
benchmark's *code*, not of its author's assumptions.
