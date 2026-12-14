# Results (v0.2.0)

All numbers are statements about the simulation model, not about the real world. Metrics are measured relative to the first break in each scenario (a 10-year and a 30-year window after it), so they do not depend on the 50-year horizon. Before the first break, every scheme must show zero false accepts and zero false rejects; the runs check this (`pre_far`, `pre_frr`).

## A. Development set: 60 random scenarios (seed 2026)

Archive of 150 synthetic records, 5 claims per class per year, one attack at the earliest break year. Scenario draws: ECDSA break 6-20 (or none in hash-only scenarios), ML-DSA break 8-45 in 35% of signature scenarios, SHA-256 collisions 6-45 in some, advisory lead -4..+12, TSA lag 0-4 years, capacity 30-300 per year.

### All scenarios (60 scenarios)

Mean over scenarios, with a 95% bootstrap interval over scenarios. `unsafe` = share of years in the window after the first break in which a forged or rewritten claim was accepted. `frr` = mean share of genuine claims rejected in the window. `P(false accept)` = share of scenarios with at least one false-accept year in the 30-year window (Wilson 95% interval).

| scheme | unsafe, 10 y | unsafe, 30 y | frr, 10 y | frr, 30 y | P(false accept) | signing ops per record | evidence bytes, last year |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s0_lenient | 0.97 [0.93, 1.00] | 0.99 [0.97, 1.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [0.94, 1.00] | 1.00 | 79 |
| s0_strict | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.97 [0.93, 1.00] | 0.99 [0.97, 1.00] | 0.00 [0.00, 0.06] | 1.00 | 79 |
| s3_naive_resign | 0.59 [0.47, 0.71] | 0.62 [0.50, 0.74] | 0.10 [0.06, 0.15] | 0.05 [0.03, 0.08] | 0.65 [0.52, 0.76] | 2.36 | 7,524 |
| s3t_resign_timed | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.37 [0.25, 0.49] | 0.38 [0.26, 0.51] | 0.00 [0.00, 0.06] | 2.36 | 7,524 |
| lta_per_record | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.39 [0.27, 0.52] | 0.41 [0.30, 0.54] | 0.00 [0.00, 0.06] | 2.36 | 7,516 |
| ers_rfc4998 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.35 [0.23, 0.48] | 0.37 [0.25, 0.50] | 0.00 [0.00, 0.06] | 0.03 | 9,492 |

### Operator learns of the break late or at the last moment (lead <= 0) (21 scenarios)

Mean over scenarios, with a 95% bootstrap interval over scenarios. `unsafe` = share of years in the window after the first break in which a forged or rewritten claim was accepted. `frr` = mean share of genuine claims rejected in the window. `P(false accept)` = share of scenarios with at least one false-accept year in the 30-year window (Wilson 95% interval).

| scheme | unsafe, 10 y | unsafe, 30 y | frr, 10 y | frr, 30 y | P(false accept) | signing ops per record | evidence bytes, last year |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s0_lenient | 0.95 [0.86, 1.00] | 0.98 [0.95, 1.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [0.85, 1.00] | 1.00 | 79 |
| s0_strict | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.95 [0.86, 1.00] | 0.98 [0.95, 1.00] | 0.00 [0.00, 0.15] | 1.00 | 79 |
| s3_naive_resign | 0.78 [0.68, 0.87] | 0.87 [0.76, 0.94] | 0.28 [0.20, 0.37] | 0.13 [0.08, 0.20] | 0.95 [0.77, 0.99] | 2.30 | 7,762 |
| s3t_resign_timed | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.95 [0.86, 1.00] | 0.98 [0.95, 1.00] | 0.00 [0.00, 0.15] | 2.30 | 7,762 |
| lta_per_record | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.95 [0.86, 1.00] | 0.98 [0.95, 1.00] | 0.00 [0.00, 0.15] | 2.30 | 7,754 |
| ers_rfc4998 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.95 [0.86, 1.00] | 0.98 [0.95, 1.00] | 0.00 [0.00, 0.15] | 0.03 | 9,951 |

### Operator learns of the break at least a year early (lead > 0) (39 scenarios)

Mean over scenarios, with a 95% bootstrap interval over scenarios. `unsafe` = share of years in the window after the first break in which a forged or rewritten claim was accepted. `frr` = mean share of genuine claims rejected in the window. `P(false accept)` = share of scenarios with at least one false-accept year in the 30-year window (Wilson 95% interval).

| scheme | unsafe, 10 y | unsafe, 30 y | frr, 10 y | frr, 30 y | P(false accept) | signing ops per record | evidence bytes, last year |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s0_lenient | 0.98 [0.95, 1.00] | 0.99 [0.98, 1.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [0.91, 1.00] | 1.00 | 79 |
| s0_strict | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.98 [0.95, 1.00] | 0.99 [0.98, 1.00] | 0.00 [0.00, 0.09] | 1.00 | 79 |
| s3_naive_resign | 0.49 [0.33, 0.64] | 0.49 [0.33, 0.64] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.01] | 0.49 [0.34, 0.64] | 2.39 | 7,396 |
| s3t_resign_timed | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.06 [0.00, 0.13] | 0.06 [0.00, 0.13] | 0.00 [0.00, 0.09] | 2.39 | 7,396 |
| lta_per_record | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.09 [0.02, 0.18] | 0.11 [0.03, 0.20] | 0.00 [0.00, 0.09] | 2.39 | 7,387 |
| ers_rfc4998 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.03 [0.00, 0.08] | 0.04 [0.00, 0.11] | 0.00 [0.00, 0.09] | 0.03 | 9,245 |

### SHA-256 collisions occur (33 scenarios)

Mean over scenarios, with a 95% bootstrap interval over scenarios. `unsafe` = share of years in the window after the first break in which a forged or rewritten claim was accepted. `frr` = mean share of genuine claims rejected in the window. `P(false accept)` = share of scenarios with at least one false-accept year in the 30-year window (Wilson 95% interval).

| scheme | unsafe, 10 y | unsafe, 30 y | frr, 10 y | frr, 30 y | P(false accept) | signing ops per record | evidence bytes, last year |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s0_lenient | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [0.90, 1.00] | 1.00 | 79 |
| s0_strict | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.10] | 1.00 | 79 |
| s3_naive_resign | 0.36 [0.22, 0.53] | 0.39 [0.23, 0.56] | 0.10 [0.04, 0.16] | 0.05 [0.01, 0.09] | 0.42 [0.27, 0.59] | 2.34 | 4,418 |
| s3t_resign_timed | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.37 [0.21, 0.53] | 0.37 [0.21, 0.53] | 0.00 [0.00, 0.10] | 2.34 | 4,418 |
| lta_per_record | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.40 [0.24, 0.56] | 0.42 [0.26, 0.58] | 0.00 [0.00, 0.10] | 2.33 | 4,410 |
| ers_rfc4998 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.33 [0.18, 0.48] | 0.35 [0.20, 0.52] | 0.00 [0.00, 0.10] | 0.03 | 6,783 |

### Timestamp authority lags by 2 or more years (30 scenarios)

Mean over scenarios, with a 95% bootstrap interval over scenarios. `unsafe` = share of years in the window after the first break in which a forged or rewritten claim was accepted. `frr` = mean share of genuine claims rejected in the window. `P(false accept)` = share of scenarios with at least one false-accept year in the 30-year window (Wilson 95% interval).

| scheme | unsafe, 10 y | unsafe, 30 y | frr, 10 y | frr, 30 y | P(false accept) | signing ops per record | evidence bytes, last year |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s0_lenient | 0.97 [0.90, 1.00] | 0.99 [0.96, 1.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [0.89, 1.00] | 1.00 | 79 |
| s0_strict | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.97 [0.90, 1.00] | 0.99 [0.96, 1.00] | 0.00 [0.00, 0.11] | 1.00 | 79 |
| s3_naive_resign | 0.57 [0.41, 0.73] | 0.60 [0.44, 0.77] | 0.12 [0.06, 0.18] | 0.05 [0.02, 0.08] | 0.63 [0.46, 0.78] | 2.37 | 7,080 |
| s3t_resign_timed | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.43 [0.27, 0.60] | 0.45 [0.27, 0.63] | 0.00 [0.00, 0.11] | 2.37 | 7,080 |
| lta_per_record | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.48 [0.30, 0.67] | 0.52 [0.35, 0.70] | 0.00 [0.00, 0.11] | 2.37 | 7,072 |
| ers_rfc4998 | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.43 [0.27, 0.60] | 0.48 [0.30, 0.65] | 0.00 [0.00, 0.11] | 0.03 | 9,298 |

Largest failure rate before the first break over all runs in this file: 0.0.

## B. Named scenarios (hand-written, 300 records, 10 claims per class, worst case over every break year as attack year)

`lead` = years before a break that the operator learns of it (negative = after). Cells show the 30-year window after the first break.

### `double-early`: ECDSA and ML-DSA both in year 4

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 1.00 | 1.00 | 1.00 | 1.00 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.90 | 1.00 | 1.00 | 1.00 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 1.00 | 1.00 | 1.00 | 1.00 |
| s3_naive_resign | 0.15 | 0.05 | 0.00 | 0.00 |
| s3t_resign_timed | 1.00 | 1.00 | 0.60 | 0.00 |
| lta_per_record | 1.00 | 1.00 | 0.60 | 0.00 |
| ers_rfc4998 | 1.00 | 1.00 | 0.00 | 0.00 |

### `early`: ECDSA breaks in year 8

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 1.00 | 1.00 | 1.00 | 1.00 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.90 | 1.00 | 1.00 | 1.00 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 1.00 | 1.00 | 1.00 | 1.00 |
| s3_naive_resign | 0.15 | 0.05 | 0.00 | 0.00 |
| s3t_resign_timed | 1.00 | 1.00 | 0.60 | 0.00 |
| lta_per_record | 1.00 | 1.00 | 0.60 | 0.00 |
| ers_rfc4998 | 1.00 | 1.00 | 0.00 | 0.00 |

### `hash-only`: SHA-256 collisions from year 10, no signature break

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 1.00 | 1.00 | 1.00 | 1.00 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.90 | 1.00 | 0.00 | 0.00 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 1.00 | 1.00 | 1.00 | 1.00 |
| s3_naive_resign | 0.15 | 0.05 | 0.00 | 0.00 |
| s3t_resign_timed | 1.00 | 1.00 | 0.60 | 0.00 |
| lta_per_record | 1.00 | 1.00 | 0.60 | 0.00 |
| ers_rfc4998 | 1.00 | 1.00 | 0.00 | 0.00 |

### `pq-first`: ML-DSA 12, ECDSA 25

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.57 | 0.57 | 0.57 | 0.57 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.47 | 0.57 | 0.57 | 0.57 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 0.57 | 0.57 | 0.57 | 0.57 |
| s3_naive_resign | 0.15 | 0.05 | 0.00 | 0.00 |
| s3t_resign_timed | 0.57 | 0.57 | 0.34 | 0.00 |
| lta_per_record | 0.57 | 0.57 | 0.34 | 0.00 |
| ers_rfc4998 | 0.57 | 0.57 | 0.00 | 0.00 |

### `pq-flaw`: ECDSA 12, ML-DSA 20

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 1.00 | 1.00 | 1.00 | 1.00 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.80 | 1.00 | 1.00 | 1.00 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 1.00 | 1.00 | 1.00 | 1.00 |
| s3_naive_resign | 0.31 | 0.11 | 0.00 | 0.00 |
| s3t_resign_timed | 1.00 | 1.00 | 0.60 | 0.00 |
| lta_per_record | 1.00 | 1.00 | 0.60 | 0.00 |
| ers_rfc4998 | 1.00 | 1.00 | 0.00 | 0.00 |

### `sig+hash`: SHA-256 collisions from year 8, ECDSA 15

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 1.00 | 1.00 | 1.00 | 1.00 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.80 | 1.00 | 0.77 | 0.77 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 1.00 | 1.00 | 1.00 | 1.00 |
| s3_naive_resign | 0.31 | 0.11 | 0.00 | 0.00 |
| s3t_resign_timed | 1.00 | 1.00 | 0.60 | 0.00 |
| lta_per_record | 1.00 | 1.00 | 0.60 | 0.00 |
| ers_rfc4998 | 1.00 | 1.00 | 0.00 | 0.00 |

### `std`: ECDSA breaks in year 15

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 1.00 | 1.00 | 1.00 | 1.00 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.90 | 1.00 | 1.00 | 1.00 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 1.00 | 1.00 | 1.00 | 1.00 |
| s3_naive_resign | 0.15 | 0.05 | 0.00 | 0.00 |
| s3t_resign_timed | 1.00 | 1.00 | 0.60 | 0.00 |
| lta_per_record | 1.00 | 1.00 | 0.60 | 0.00 |
| ers_rfc4998 | 1.00 | 1.00 | 0.00 | 0.00 |

### `tsa-slow`: ECDSA 15; the timestamp authority adopts new algorithms 4 years after the operator

Share of years with a false accept:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 1.00 | 1.00 | 1.00 | 1.00 |
| s0_strict | 0.00 | 0.00 | 0.00 | 0.00 |
| s3_naive_resign | 0.90 | 1.00 | 1.00 | 1.00 |
| s3t_resign_timed | 0.00 | 0.00 | 0.00 | 0.00 |
| lta_per_record | 0.00 | 0.00 | 0.00 | 0.00 |
| ers_rfc4998 | 0.00 | 0.00 | 0.00 | 0.00 |

Mean share of genuine claims rejected:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 1.00 | 1.00 | 1.00 | 1.00 |
| s3_naive_resign | 0.15 | 0.05 | 0.00 | 0.00 |
| s3t_resign_timed | 1.00 | 1.00 | 0.60 | 0.00 |
| lta_per_record | 1.00 | 1.00 | 1.00 | 0.00 |
| ers_rfc4998 | 1.00 | 1.00 | 1.00 | 0.00 |

### Cost (scenario `std`, lead +2)

| scheme | signing ops per record | evidence bytes, first checked year | evidence bytes, year 50 | signing ops by algorithm | signing seconds (this machine) |
| --- | --- | --- | --- | --- | --- |
| s0_lenient | 1.0 | 79 | 79 | ecdsa-p256: 300 | ecdsa-p256: 0.0072 |
| s0_strict | 1.0 | 79 | 79 | ecdsa-p256: 300 | ecdsa-p256: 0.0076 |
| s3_naive_resign | 2.033 | 103 | 3,444 | ecdsa-p256: 300, ml-dsa-65: 310 | ecdsa-p256: 0.0073, ml-dsa-65: 2.7649 |
| s3t_resign_timed | 2.033 | 103 | 3,444 | ecdsa-p256: 300, ml-dsa-65: 310 | ecdsa-p256: 0.0082, ml-dsa-65: 2.7498 |
| lta_per_record | 2.033 | 103 | 3,438 | ecdsa-p256: 300, ml-dsa-65: 310 | ecdsa-p256: 0.0081, ml-dsa-65: 2.5578 |
| ers_rfc4998 | 0.017 | 1,199 | 4,865 | ecdsa-p256: 3, ml-dsa-65: 2 | ecdsa-p256: 0.0002, ml-dsa-65: 0.0192 |

## Primitive speed on the machine that produced these files

| algorithm | signature bytes | public key bytes | sign/s | verify/s |
| --- | --- | --- | --- | --- |
| ecdsa-p256 | 72 | 91 | 27685.7 | 15734.3 |
| ml-dsa-65 | 3309 | 1952 | 146.4 | 6982.7 |
| slh-dsa-sha2-128f | 17088 | 32 | 97.3 | 1540.3 |

Python 3.13.18, x86_64. CPU numbers from a shared 2-core cloud container with the PQClean builds that ship in the `pqcrypto` wheel; not tuned figures.
