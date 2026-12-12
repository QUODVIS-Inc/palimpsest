# Changelog

## 0.2.0
Results of 0.1.0 are not comparable with this version (scenarios, schemes and metrics changed).

* **Hash functions.** Scenarios can break SHA-256 (adversary makes colliding records). The operator can renew with SHA3-512. Every scheme hashes records through `ctx.rh`, so a collision lets the adversary swap content under old evidence. Inner Merkle/tree nodes are still not attacked.
* **External timestamp authority.** New `tsa_lag` parameter: the TSA adopts a new signature algorithm that many years after the operator.
* **Schemes.** `s1_ers_agg` is replaced by `ers_rfc4998` (reduced hash trees with sorted groups, timestamp renewal and hash-tree renewal, verification in the order of RFC 4998 section 5.3, TSA-issued tokens) and `lta_per_record` (per-record document timestamps by a TSA, PAdES-LTA style). `s0_lenient`, `s0_strict`, `s3_naive_resign`, `s3t_resign_timed` stay, now hash-aware. None of these is byte-compatible with a standard format or has been tested against another implementation.
* **Scenarios.** Named set grows from 5 to 8 (`hash-only`, `sig+hash`, `tsa-slow`). New seeded random generator (`palimpsest/scenarios.py`): a public development set (seed 2026, 60 scenarios) and a held-out set whose seed is kept private; only its SHA-256 is published (`HELDOUT_COMMITMENT`).
* **Metrics.** Measured relative to the first break in 10-year and 30-year windows (false-accept share, false-reject share), time to first failure, signing operations per record, evidence bytes. Intervals: bootstrap over scenarios, Wilson for proportions. Pre-break sanity (`pre_far`, `pre_frr`) is reported.
* **Submission interface.** `palimpsest/api.py` documents the scheme interface; `--plugin module:Class` runs an external scheme; `python -m palimpsest.api module:Class` is a contract smoke test.
* 29 tests (was 15).

## 0.1.0 (preview)
* First public preview: 5 reference schemes, 5 scenarios, 4 advisory leads, deterministic scoring, 15 tests.
