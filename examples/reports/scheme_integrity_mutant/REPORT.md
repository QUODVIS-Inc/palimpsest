# Palimpsest report: `mutants:M1NoDeprecationCheck`

* Submission type: **scheme** (leaderboard: integrity schemes)
* Track: integrity; set: dev; 60 scenarios
* Palimpsest 0.6.0, report format 1; implementations {'ml-kem-768': 'pqclean', 'ml-dsa-65': 'pqclean'}

## Scores

| metric | value |
| --- | --- |
| P(false accept), 30 years | 0.72 [0.59, 0.81] |
| false-reject rate, 30 years | 0.00 [0.00, 0.00] |
| signing operations / record | 2.36 |
| evidence bytes / record | 7,524 |

## Placement: 6 of 7 (with the reference entries)

| entry | P(false accept) | false-reject rate (30 y) | ops / record |
| --- | --- | --- | --- |
| ers_rfc4998 | 0.00 [0.00, 0.06] | 0.37 [0.25, 0.50] | 0.03 |
| s3t_resign_timed | 0.00 [0.00, 0.06] | 0.38 [0.26, 0.51] | 2.36 |
| lta_per_record | 0.00 [0.00, 0.06] | 0.41 [0.30, 0.54] | 2.36 |
| s0_strict | 0.00 [0.00, 0.06] | 0.99 [0.97, 1.00] | 1.00 |
| s3_naive_resign | 0.65 [0.52, 0.76] | 0.05 [0.03, 0.08] | 2.36 |
| **m1_no_dep_check** | 0.72 [0.59, 0.81] | 0.00 [0.00, 0.00] | 2.36 |
| s0_lenient | 1.00 [0.94, 1.00] | 0.00 [0.00, 0.00] | 1.00 |

Paired comparison with each reference (exact sign test over scenarios):

* vs `ers_rfc4998`: **worse** (false_accept: differ in 43, p = 2.27e-13; frr30: differ in 23, p = 2.38e-07)
* vs `s3t_resign_timed`: **worse** (false_accept: differ in 43, p = 2.27e-13; frr30: differ in 24, p = 1.19e-07)
* vs `lta_per_record`: **worse** (false_accept: differ in 43, p = 2.27e-13; frr30: differ in 27, p = 1.49e-08)
* vs `s3_naive_resign`: **better (on availability; safety tied)** (false_accept: differ in 4, p = 0.125; frr30: differ in 22, p = 4.77e-07)
* vs `s0_strict`: **worse** (false_accept: differ in 43, p = 2.27e-13; frr30: differ in 60, p = 1.73e-18)
* vs `s0_lenient`: **better** (false_accept: differ in 17, p = 1.53e-05; frr30: differ in 0, p = 1)

## Diagnosis and suggestions

### [critical] W1: Accepts forgeries where the strongest references (ers_rfc4998, s3t_resign_timed, lta_per_record, s0_strict) do not

* Evidence: 43 scenario(s), e.g. r2026-000 (lead 12): false accept 0 years after the first break
* Suggestion: Bind every renewal to a trusted time and have the verifier reject a layer whose algorithm was deprecated before the next layer was added (WEAKNESSES.md W1, RFC 4998 section 5.3).

### [cost] C1: Signing cost per record

* Evidence: 2.36 signing operations per record (cheapest reference 0.03)
* Suggestion: Aggregate renewals (one signature per hash tree root) if per-record cost matters.

## Evidence (scenarios behind the numbers)

**false accepts**: 10 shown
* `{"scenario": "r2026-000", "lead": 12, "breaks": {"ecdsa-p256": 11}, "hash_breaks": {}, "years_after_break_to_false_accept": 0, "first_break": 11, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-002", "lead": -2, "breaks": {"ecdsa-p256": 6}, "hash_breaks": {}, "years_after_break_to_false_accept": 0, "first_break": 6, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-005", "lead": 12, "breaks": {"ecdsa-p256": 17, "ml-dsa-65": 43}, "hash_breaks": {}, "years_after_break_to_false_accept": 0, "first_break": 17, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-007", "lead": 12, "breaks": {"ecdsa-p256": 13}, "hash_breaks": {"sha256": 31}, "years_after_break_to_false_accept": 0, "first_break": 13, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-010", "lead": 12, "breaks": {"ecdsa-p256": 18, "ml-dsa-65": 11}, "hash_breaks": {}, "years_after_break_to_false_accept": 7, "first_break": 11, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-015", "lead": 12, "breaks": {"ecdsa-p256": 6, "ml-dsa-65": 37}, "hash_breaks": {}, "years_after_break_to_false_accept": 0, "first_break": 6, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-016", "lead": 8, "breaks": {"ecdsa-p256": 10}, "hash_breaks": {}, "years_after_break_to_false_accept": 0, "first_break": 10, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-017", "lead": -4, "breaks": {}, "hash_breaks": {"sha256": 14}, "years_after_break_to_false_accept": 0, "first_break": 14, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-018", "lead": -2, "breaks": {}, "hash_breaks": {"sha256": 20}, "years_after_break_to_false_accept": 0, "first_break": 20, "strong_references_with_false_accept": []}`
* `{"scenario": "r2026-019", "lead": 0, "breaks": {}, "hash_breaks": {"sha256": 20}, "years_after_break_to_false_accept": 0, "first_break": 20, "strong_references_with_false_accept": []}`

**worst false rejects**: 0 shown

## Limits of this evaluation

* 60 scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger sets separate some ties that this one cannot.
* Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a security proof or a certification.
* One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found.
* Hash breaks are modelled for the record hash only; certificate revocation, storage loss and side channels are not modelled.
