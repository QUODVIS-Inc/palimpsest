# Results with policy dates (0.3.2)

Year 0 is 2026. The verifier rejects ECDSA from the calendar year given by each policy profile, whatever the real break year; the operator moves to ML-DSA one year before that date. The real break year runs over 2031, 2033, 2035, 2037, 2039, 2041, 2043, 2045, 2047, 2049 (10 values, an author's grid, not a forecast). All numbers describe the model.

Policy profiles and where the dates come from:

* `nist-deprecate-2031` (rejects ECDSA from 2031): NIST IR 8547 final (2026-10-27): quantum-vulnerable signatures deprecated after 2030; EU roadmap: high-risk use cases migrated by end of 2030
* `bsi-2032` (rejects ECDSA from 2032): BSI TR-02102-1 2026-01: classical public-key methods not to be used alone after end of 2031
* `nist-disallow-2036` (rejects ECDSA from 2036): NIST IR 8547 final: disallowed after 2035; EU roadmap: medium-risk use cases migrated by end of 2035
* `uk-jp-2035` (rejects ECDSA from 2035): UK NCSC timelines (2025-03): migration of all systems, services and products by 2035; Japan NCO interim report (2025-11-20): migrate government systems by about 2035, earlier for long-lived sensitive information
* `exact` (deprecates in the year of the break): control: the verifier deprecates in the year of the true break (margin 0)

Published milestones and the profile each was mapped to ("by end of X" means rejection from X+1; "by X" or "about X" means from X):

| jurisdiction | published milestone | profile |
| --- | --- | --- |
| US NIST | IR 8547 final: quantum-vulnerable signatures deprecated after 2030 | `nist-deprecate-2031` |
| US NIST | IR 8547 final: disallowed after 2035 | `nist-disallow-2036` |
| EU | coordinated roadmap: high-risk use cases by end of 2030 | `nist-deprecate-2031` |
| EU | coordinated roadmap: medium-risk use cases by end of 2035 | `nist-disallow-2036` |
| Germany BSI | TR-02102-1: classical public-key methods not alone after end of 2031 | `bsi-2032` |
| Australia ASD | ISM and planning guidance: cease traditional asymmetric cryptography (incl. ECDSA) by end of 2030 | `nist-deprecate-2031` |
| Canada Cyber Centre | ITSM.40.001: high-priority systems migrated by end of 2031 | `bsi-2032` |
| Canada Cyber Centre | ITSM.40.001: remaining systems migrated by end of 2035 | `nist-disallow-2036` |
| UK NCSC | highest-priority migration activities by 2031 | `nist-deprecate-2031` |
| UK NCSC | complete migration of all systems, services and products by 2035 | `uk-jp-2035` |
| Japan NCO | government systems to PQC by about 2035 (interim report, roadmap due in fiscal 2026) | `uk-jp-2035` |

Looked at and not mapped to a verifier date: France ANSSI; Japan MHLW guideline 6.0. See the README for why.

## Advisory lead +0

| policy | scheme | scenarios with a false accept | genuine claims rejected before the break (mean) | genuine claims rejected in the 30 years after the break (mean) |
| --- | --- | --- | --- | --- |
| nist-deprecate-2031 | s0_strict | 0/10 [0.00, 0.28] | 0.90 | 1.00 |
| nist-deprecate-2031 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| nist-deprecate-2031 | s3t_resign_timed | 0/10 [0.00, 0.28] | 0.36 | 0.40 |
| nist-deprecate-2031 | lta_per_record | 0/10 [0.00, 0.28] | 0.36 | 0.40 |
| nist-deprecate-2031 | ers_rfc4998 | 0/10 [0.00, 0.28] | 0.00 | 0.00 |
| bsi-2032 | s0_strict | 1/10 [0.02, 0.40] | 0.90 | 1.00 |
| bsi-2032 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| bsi-2032 | s3t_resign_timed | 1/10 [0.02, 0.40] | 0.36 | 0.40 |
| bsi-2032 | lta_per_record | 1/10 [0.02, 0.40] | 0.36 | 0.40 |
| bsi-2032 | ers_rfc4998 | 1/10 [0.02, 0.40] | 0.00 | 0.00 |
| nist-disallow-2036 | s0_strict | 3/10 [0.11, 0.60] | 0.70 | 0.97 |
| nist-disallow-2036 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| nist-disallow-2036 | s3t_resign_timed | 3/10 [0.11, 0.60] | 0.28 | 0.32 |
| nist-disallow-2036 | lta_per_record | 3/10 [0.11, 0.60] | 0.28 | 0.32 |
| nist-disallow-2036 | ers_rfc4998 | 3/10 [0.11, 0.60] | 0.00 | 0.00 |
| uk-jp-2035 | s0_strict | 2/10 [0.06, 0.51] | 0.70 | 0.98 |
| uk-jp-2035 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| uk-jp-2035 | s3t_resign_timed | 2/10 [0.06, 0.51] | 0.28 | 0.32 |
| uk-jp-2035 | lta_per_record | 2/10 [0.06, 0.51] | 0.28 | 0.32 |
| uk-jp-2035 | ers_rfc4998 | 2/10 [0.06, 0.51] | 0.00 | 0.00 |
| exact | s0_strict | 0/10 [0.00, 0.28] | 0.00 | 1.00 |
| exact | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.01 |
| exact | s3t_resign_timed | 0/10 [0.00, 0.28] | 0.00 | 1.00 |
| exact | lta_per_record | 0/10 [0.00, 0.28] | 0.00 | 1.00 |
| exact | ers_rfc4998 | 0/10 [0.00, 0.28] | 0.00 | 1.00 |

## Advisory lead +2

| policy | scheme | scenarios with a false accept | genuine claims rejected before the break (mean) | genuine claims rejected in the 30 years after the break (mean) |
| --- | --- | --- | --- | --- |
| nist-deprecate-2031 | s0_strict | 0/10 [0.00, 0.28] | 0.90 | 1.00 |
| nist-deprecate-2031 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| nist-deprecate-2031 | s3t_resign_timed | 0/10 [0.00, 0.28] | 0.36 | 0.36 |
| nist-deprecate-2031 | lta_per_record | 0/10 [0.00, 0.28] | 0.36 | 0.36 |
| nist-deprecate-2031 | ers_rfc4998 | 0/10 [0.00, 0.28] | 0.00 | 0.00 |
| bsi-2032 | s0_strict | 1/10 [0.02, 0.40] | 0.90 | 1.00 |
| bsi-2032 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| bsi-2032 | s3t_resign_timed | 1/10 [0.02, 0.40] | 0.36 | 0.36 |
| bsi-2032 | lta_per_record | 1/10 [0.02, 0.40] | 0.36 | 0.36 |
| bsi-2032 | ers_rfc4998 | 1/10 [0.02, 0.40] | 0.00 | 0.00 |
| nist-disallow-2036 | s0_strict | 3/10 [0.11, 0.60] | 0.70 | 0.97 |
| nist-disallow-2036 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| nist-disallow-2036 | s3t_resign_timed | 3/10 [0.11, 0.60] | 0.28 | 0.28 |
| nist-disallow-2036 | lta_per_record | 3/10 [0.11, 0.60] | 0.28 | 0.28 |
| nist-disallow-2036 | ers_rfc4998 | 3/10 [0.11, 0.60] | 0.00 | 0.00 |
| uk-jp-2035 | s0_strict | 2/10 [0.06, 0.51] | 0.70 | 0.98 |
| uk-jp-2035 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| uk-jp-2035 | s3t_resign_timed | 2/10 [0.06, 0.51] | 0.28 | 0.28 |
| uk-jp-2035 | lta_per_record | 2/10 [0.06, 0.51] | 0.28 | 0.28 |
| uk-jp-2035 | ers_rfc4998 | 2/10 [0.06, 0.51] | 0.00 | 0.00 |
| exact | s0_strict | 0/10 [0.00, 0.28] | 0.00 | 1.00 |
| exact | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| exact | s3t_resign_timed | 0/10 [0.00, 0.28] | 0.00 | 0.00 |
| exact | lta_per_record | 0/10 [0.00, 0.28] | 0.00 | 0.00 |
| exact | ers_rfc4998 | 0/10 [0.00, 0.28] | 0.00 | 0.00 |

## Advisory lead +10

| policy | scheme | scenarios with a false accept | genuine claims rejected before the break (mean) | genuine claims rejected in the 30 years after the break (mean) |
| --- | --- | --- | --- | --- |
| nist-deprecate-2031 | s0_strict | 0/10 [0.00, 0.28] | 0.90 | 1.00 |
| nist-deprecate-2031 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| nist-deprecate-2031 | s3t_resign_timed | 0/10 [0.00, 0.28] | 0.20 | 0.20 |
| nist-deprecate-2031 | lta_per_record | 0/10 [0.00, 0.28] | 0.20 | 0.20 |
| nist-deprecate-2031 | ers_rfc4998 | 0/10 [0.00, 0.28] | 0.00 | 0.00 |
| bsi-2032 | s0_strict | 1/10 [0.02, 0.40] | 0.90 | 1.00 |
| bsi-2032 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| bsi-2032 | s3t_resign_timed | 1/10 [0.02, 0.40] | 0.20 | 0.20 |
| bsi-2032 | lta_per_record | 1/10 [0.02, 0.40] | 0.20 | 0.20 |
| bsi-2032 | ers_rfc4998 | 1/10 [0.02, 0.40] | 0.00 | 0.00 |
| nist-disallow-2036 | s0_strict | 3/10 [0.11, 0.60] | 0.70 | 0.97 |
| nist-disallow-2036 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| nist-disallow-2036 | s3t_resign_timed | 3/10 [0.11, 0.60] | 0.12 | 0.12 |
| nist-disallow-2036 | lta_per_record | 3/10 [0.11, 0.60] | 0.12 | 0.12 |
| nist-disallow-2036 | ers_rfc4998 | 3/10 [0.11, 0.60] | 0.00 | 0.00 |
| uk-jp-2035 | s0_strict | 2/10 [0.06, 0.51] | 0.70 | 0.98 |
| uk-jp-2035 | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| uk-jp-2035 | s3t_resign_timed | 2/10 [0.06, 0.51] | 0.12 | 0.12 |
| uk-jp-2035 | lta_per_record | 2/10 [0.06, 0.51] | 0.12 | 0.12 |
| uk-jp-2035 | ers_rfc4998 | 2/10 [0.06, 0.51] | 0.00 | 0.00 |
| exact | s0_strict | 0/10 [0.00, 0.28] | 0.00 | 1.00 |
| exact | s3_naive_resign | 10/10 [0.72, 1.00] | 0.00 | 0.00 |
| exact | s3t_resign_timed | 0/10 [0.00, 0.28] | 0.00 | 0.00 |
| exact | lta_per_record | 0/10 [0.00, 0.28] | 0.00 | 0.00 |
| exact | ers_rfc4998 | 0/10 [0.00, 0.28] | 0.00 | 0.00 |

## By how the policy date sits against the break

Scenarios of all four dated profiles, split by whether the policy date is earlier than the real break year (verifier early) or not (verifier late).

| scheme | lead | verifier early: false accepts | verifier early: rejected before break | verifier late or equal: false accepts | verifier late or equal: rejected after break |
| --- | --- | --- | --- | --- | --- |
| s0_strict | +0 | 0/32 [0.00, 0.11] | 1.00 | 6/8 [0.41, 0.93] | 0.93 |
| s0_strict | +2 | 0/32 [0.00, 0.11] | 1.00 | 6/8 [0.41, 0.93] | 0.93 |
| s0_strict | +10 | 0/32 [0.00, 0.11] | 1.00 | 6/8 [0.41, 0.93] | 0.93 |
| s3_naive_resign | +0 | 32/32 [0.89, 1.00] | 0.00 | 8/8 [0.68, 1.00] | 0.00 |
| s3_naive_resign | +2 | 32/32 [0.89, 1.00] | 0.00 | 8/8 [0.68, 1.00] | 0.00 |
| s3_naive_resign | +10 | 32/32 [0.89, 1.00] | 0.00 | 8/8 [0.68, 1.00] | 0.00 |
| s3t_resign_timed | +0 | 0/32 [0.00, 0.11] | 0.40 | 6/8 [0.41, 0.93] | 0.20 |
| s3t_resign_timed | +2 | 0/32 [0.00, 0.11] | 0.40 | 6/8 [0.41, 0.93] | 0.00 |
| s3t_resign_timed | +10 | 0/32 [0.00, 0.11] | 0.20 | 6/8 [0.41, 0.93] | 0.00 |
| lta_per_record | +0 | 0/32 [0.00, 0.11] | 0.40 | 6/8 [0.41, 0.93] | 0.20 |
| lta_per_record | +2 | 0/32 [0.00, 0.11] | 0.40 | 6/8 [0.41, 0.93] | 0.00 |
| lta_per_record | +10 | 0/32 [0.00, 0.11] | 0.20 | 6/8 [0.41, 0.93] | 0.00 |
| ers_rfc4998 | +0 | 0/32 [0.00, 0.11] | 0.00 | 6/8 [0.41, 0.93] | 0.00 |
| ers_rfc4998 | +2 | 0/32 [0.00, 0.11] | 0.00 | 6/8 [0.41, 0.93] | 0.00 |
| ers_rfc4998 | +10 | 0/32 [0.00, 0.11] | 0.00 | 6/8 [0.41, 0.93] | 0.00 |
