# Results (v0.1.0)

Archive of 300 synthetic records (years 0-2), horizon 50 years, capacity 100 record-operations per year, 10 claims per class per year, seed 1.
`lead` = years before a break that the operator learns of it (negative = after).

## Scenario `double-early`

False-accept years (a forged or rewritten claim was accepted):

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 47 | 47 | 47 | 47 |
| s0_strict | 0 | 0 | 0 | 0 |
| s1_ers_agg | 0 | 0 | 0 | 0 |
| s3_naive_resign | 44 | 47 | 47 | 47 |
| s3t_resign_timed | 0 | 0 | 0 | 0 |

Mean share of genuine claims rejected over the checked years:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 0.98 | 0.98 | 0.98 | 0.98 |
| s1_ers_agg | 0.98 | 0.98 | 0.00 | 0.00 |
| s3_naive_resign | 0.10 | 0.03 | 0.00 | 0.00 |
| s3t_resign_timed | 0.98 | 0.98 | 0.59 | 0.00 |

Evidence bytes for one record at year 50:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 79 | 79 | 79 | 79 |
| s0_strict | 78 | 79 | 79 | 79 |
| s1_ers_agg | 17,569 | 17,570 | 51,811 | 34,594 |
| s3_naive_resign | 17,219 | 17,219 | 17,219 | 17,219 |
| s3t_resign_timed | 17,219 | 17,219 | 17,219 | 17,219 |

## Scenario `early`

False-accept years (a forged or rewritten claim was accepted):

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 43 | 43 | 43 | 43 |
| s0_strict | 0 | 0 | 0 | 0 |
| s1_ers_agg | 0 | 0 | 0 | 0 |
| s3_naive_resign | 40 | 43 | 43 | 43 |
| s3t_resign_timed | 0 | 0 | 0 | 0 |

Mean share of genuine claims rejected over the checked years:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 0.90 | 0.90 | 0.90 | 0.90 |
| s1_ers_agg | 0.90 | 0.90 | 0.00 | 0.00 |
| s3_naive_resign | 0.10 | 0.03 | 0.00 | 0.00 |
| s3t_resign_timed | 0.90 | 0.90 | 0.54 | 0.00 |

Evidence bytes for one record at year 50:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 79 | 79 | 79 | 79 |
| s0_strict | 79 | 79 | 79 | 79 |
| s1_ers_agg | 3,783 | 3,783 | 7,213 | 7,020 |
| s3_naive_resign | 3,432 | 3,432 | 3,432 | 3,432 |
| s3t_resign_timed | 3,432 | 3,431 | 3,432 | 3,432 |

## Scenario `pq-first`

False-accept years (a forged or rewritten claim was accepted):

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 26 | 26 | 26 | 26 |
| s0_strict | 0 | 0 | 0 | 0 |
| s1_ers_agg | 0 | 0 | 0 | 0 |
| s3_naive_resign | 23 | 26 | 26 | 26 |
| s3t_resign_timed | 0 | 0 | 0 | 0 |

Mean share of genuine claims rejected over the checked years:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 0.54 | 0.54 | 0.54 | 0.54 |
| s1_ers_agg | 0.54 | 0.54 | 0.00 | 0.00 |
| s3_naive_resign | 0.10 | 0.03 | 0.00 | 0.00 |
| s3t_resign_timed | 0.54 | 0.54 | 0.33 | 0.00 |

Evidence bytes for one record at year 50:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 79 | 79 | 79 | 79 |
| s0_strict | 79 | 79 | 79 | 79 |
| s1_ers_agg | 17,570 | 17,571 | 17,571 | 17,571 |
| s3_naive_resign | 17,219 | 17,219 | 17,218 | 17,219 |
| s3t_resign_timed | 17,220 | 17,219 | 17,219 | 17,219 |

## Scenario `pq-flaw`

False-accept years (a forged or rewritten claim was accepted):

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 39 | 39 | 39 | 39 |
| s0_strict | 0 | 0 | 0 | 0 |
| s1_ers_agg | 0 | 0 | 0 | 0 |
| s3_naive_resign | 33 | 39 | 39 | 39 |
| s3t_resign_timed | 0 | 0 | 0 | 0 |

Mean share of genuine claims rejected over the checked years:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 0.81 | 0.81 | 0.81 | 0.81 |
| s1_ers_agg | 0.81 | 0.81 | 0.00 | 0.00 |
| s3_naive_resign | 0.19 | 0.07 | 0.00 | 0.00 |
| s3t_resign_timed | 0.81 | 0.81 | 0.49 | 0.00 |

Evidence bytes for one record at year 50:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 79 | 79 | 79 | 79 |
| s0_strict | 79 | 79 | 79 | 79 |
| s1_ers_agg | 21,001 | 21,000 | 24,430 | 41,454 |
| s3_naive_resign | 20,554 | 20,554 | 20,554 | 20,554 |
| s3t_resign_timed | 20,554 | 20,554 | 20,554 | 20,554 |

## Scenario `std`

False-accept years (a forged or rewritten claim was accepted):

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 36 | 36 | 36 | 36 |
| s0_strict | 0 | 0 | 0 | 0 |
| s1_ers_agg | 0 | 0 | 0 | 0 |
| s3_naive_resign | 33 | 36 | 36 | 36 |
| s3t_resign_timed | 0 | 0 | 0 | 0 |

Mean share of genuine claims rejected over the checked years:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 0.00 | 0.00 | 0.00 | 0.00 |
| s0_strict | 0.75 | 0.75 | 0.75 | 0.75 |
| s1_ers_agg | 0.75 | 0.75 | 0.00 | 0.00 |
| s3_naive_resign | 0.10 | 0.03 | 0.00 | 0.00 |
| s3t_resign_timed | 0.75 | 0.75 | 0.45 | 0.00 |

Evidence bytes for one record at year 50:

| scheme | lead -3 | lead +0 | lead +2 | lead +10 |
| --- | --- | --- | --- | --- |
| s0_lenient | 79 | 79 | 79 | 79 |
| s0_strict | 79 | 79 | 79 | 79 |
| s1_ers_agg | 3,782 | 3,784 | 7,213 | 7,213 |
| s3_naive_resign | 3,432 | 3,432 | 3,432 | 3,432 |
| s3t_resign_timed | 3,432 | 3,432 | 3,432 | 3,432 |

## Operator signing work (scenario `std`, lead +2)

| scheme | signing operations | signing seconds (this machine) |
| --- | --- | --- |
| s0_lenient | ecdsa-p256: 300 | ecdsa-p256: 0.0071 |
| s0_strict | ecdsa-p256: 300 | ecdsa-p256: 0.0066 |
| s1_ers_agg | ecdsa-p256: 3, ml-dsa-65: 2 | ecdsa-p256: 0.0002, ml-dsa-65: 0.0139 |
| s3_naive_resign | ecdsa-p256: 300, ml-dsa-65: 310 | ecdsa-p256: 0.0064, ml-dsa-65: 2.1898 |
| s3t_resign_timed | ecdsa-p256: 300, ml-dsa-65: 310 | ecdsa-p256: 0.0064, ml-dsa-65: 2.1707 |

## Primitive speed on the machine that produced these files

| algorithm | signature bytes | public key bytes | sign/s | verify/s |
| --- | --- | --- | --- | --- |
| ecdsa-p256 | 72 | 91 | 27685.7 | 15734.3 |
| ml-dsa-65 | 3309 | 1952 | 146.4 | 6982.7 |
| slh-dsa-sha2-128f | 17088 | 32 | 97.3 | 1540.3 |

Python 3.13.18, x86_64. These are CPU numbers from a shared 2-core cloud container with the PQClean builds that ship in the `pqcrypto` wheel. They are not tuned figures.
