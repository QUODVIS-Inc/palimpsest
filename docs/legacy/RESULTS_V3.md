# Results 0.3 (realistic conditions)

Added in 0.3: TSA outage (no tokens for a span of years, no fallback TSA), verifier policy ahead of or behind the true break (`verifier_margin`), and renewal load (capacity 5 to 300 records per year for 150 records). All numbers are outcomes of the model; see README for limits.

## Named scenarios (0.3)

Each cell: share of years in the 30-year window with a false accept / mean share of genuine claims rejected in that window. `pre` rows are not shown; see the run file for `pre_frr`.

### hash-policy-lag-5

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_strict | 0.17 / 0.83 | 0.17 / 0.83 | 0.17 / 0.83 | 0.17 / 0.83 |
| s3_naive_resign | 1.00 / 0.00 | 1.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| s3t_resign_timed | 1.00 / 0.00 | 1.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| lta_per_record | 1.00 / 0.00 | 1.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| ers_rfc4998 | 1.00 / 0.00 | 1.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |

### heavy-load

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_strict | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 |
| s3_naive_resign | 0.90 / 0.75 | 1.00 / 0.65 | 1.00 / 0.61 | 1.00 / 0.35 |
| s3t_resign_timed | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 |
| lta_per_record | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 |
| ers_rfc4998 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.00 |

### legal-early+5

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_strict | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 |
| s3_naive_resign | 0.90 / 0.11 | 1.00 / 0.01 | 1.00 / 0.00 | 1.00 / 0.00 |
| s3t_resign_timed | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 |
| lta_per_record | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 |
| ers_rfc4998 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 |

### outage-in-renewal

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_strict | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 |
| s3_naive_resign | 0.90 / 0.11 | 1.00 / 0.01 | 1.00 / 0.00 | 1.00 / 0.00 |
| s3t_resign_timed | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| lta_per_record | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 |
| ers_rfc4998 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 |

### outage-late

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_strict | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 1.00 |
| s3_naive_resign | 0.90 / 0.11 | 1.00 / 0.01 | 1.00 / 0.00 | 1.00 / 0.00 |
| s3t_resign_timed | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| lta_per_record | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| ers_rfc4998 | 0.00 / 1.00 | 0.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.00 |

### policy-lag-5

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_strict | 0.17 / 0.83 | 0.17 / 0.83 | 0.17 / 0.83 | 0.17 / 0.83 |
| s3_naive_resign | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 |
| s3t_resign_timed | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 |
| lta_per_record | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 |
| ers_rfc4998 | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 0.00 |

## Development set (0.3): where false accepts come from

| group | scheme | scenarios | with a false accept (Wilson 95%) |
| --- | --- | --- | --- |
| verifier policy later than the true break (margin < 0) | s0_strict | 17 | 17 (1.00 [0.82, 1.00]) |
| verifier policy later than the true break (margin < 0) | s3_naive_resign | 17 | 15 (0.88 [0.66, 0.97]) |
| verifier policy later than the true break (margin < 0) | s3t_resign_timed | 17 | 15 (0.88 [0.66, 0.97]) |
| verifier policy later than the true break (margin < 0) | lta_per_record | 17 | 15 (0.88 [0.66, 0.97]) |
| verifier policy later than the true break (margin < 0) | ers_rfc4998 | 17 | 15 (0.88 [0.66, 0.97]) |
| verifier policy on time or early (margin >= 0) | s0_strict | 43 | 0 (0.00 [0.00, 0.08]) |
| verifier policy on time or early (margin >= 0) | s3_naive_resign | 43 | 30 (0.70 [0.55, 0.81]) |
| verifier policy on time or early (margin >= 0) | s3t_resign_timed | 43 | 0 (0.00 [0.00, 0.08]) |
| verifier policy on time or early (margin >= 0) | lta_per_record | 43 | 0 (0.00 [0.00, 0.08]) |
| verifier policy on time or early (margin >= 0) | ers_rfc4998 | 43 | 0 (0.00 [0.00, 0.08]) |

Genuine claims rejected in the 30-year window, scenarios with margin >= 0 only (mean, 95% bootstrap interval):

| factor | s3t_resign_timed | lta_per_record | ers_rfc4998 |
| --- | --- | --- | --- |
| TSA outage | 0.53 [0.29, 0.76] (n=15) | 0.89 [0.73, 1.00] (n=15) | 0.59 [0.33, 0.80] (n=15) |
| no TSA outage | 0.65 [0.47, 0.82] (n=28) | 0.74 [0.56, 0.89] (n=28) | 0.43 [0.25, 0.61] (n=28) |
| capacity <= 10 (renewal takes 15+ years) | 0.95 [0.84, 1.00] (n=15) | 1.00 [1.00, 1.00] (n=15) | 0.53 [0.27, 0.80] (n=15) |
| capacity >= 25 | 0.43 [0.26, 0.59] (n=28) | 0.68 [0.52, 0.84] (n=28) | 0.46 [0.28, 0.64] (n=28) |
| verifier early (margin > 0) | 0.74 [0.52, 0.94] (n=13) | 0.78 [0.57, 0.97] (n=13) | 0.54 [0.23, 0.77] (n=13) |
| verifier exact (margin = 0) | 0.55 [0.38, 0.71] (n=30) | 0.80 [0.66, 0.93] (n=30) | 0.46 [0.30, 0.63] (n=30) |
