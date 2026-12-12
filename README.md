---
license: apache-2.0
pretty_name: Palimpsest
tags:
- benchmark
- post-quantum-cryptography
- long-term-archiving
- digital-signatures
- healthcare
---

# Palimpsest (v0.1.0 preview)

A palimpsest is a manuscript scraped clean and written over. That is the attack this benchmark is built around: once a signature algorithm breaks, stored records can be rewritten and then protected again by whoever re-signs them.

A small, deterministic benchmark for one question:

> A record was archived in year 0. Some signature algorithm is broken in year B, and the archive operator hears about it L years earlier or later. In year t, can a third party who sees only the stored evidence and public keys still accept the genuine record and reject a forged or rewritten one, and what did keeping that promise cost?

日本語の要約: 診療記録のように数十年保存する記録を想定し、署名アルゴリズムが破られる年を仮定したタイムラインの下で、保存方式を動かして、第三者が正しい記録を受理し、偽造・書き換えを拒否できるかと、そのための署名作業量・証拠サイズを測るベンチマークです。量子計算機がいつ実現するかは主張しません。破りの年は入力として与える仮定です。実際の医療記録は一切使いません。

This is a **preview**. The scoring code is covered by tests, but the scenario set is small. Versions are tagged; results are only comparable within a version. See Limitations below.

## What it is, and what it is not

| It is | It is not |
| --- | --- |
| A simulator of archive protocol logic under an assumed break timeline | A security proof for any scheme |
| Real signatures (ECDSA P-256, ML-DSA-65, SLH-DSA-SHA2-128f) in every check | A statement about when quantum computers will exist |
| A comparison of schemes under the same attacker and verifier | A performance benchmark of the cryptographic libraries |
| Fully synthetic data | Built from any real medical record |

Two kinds of numbers are kept apart: **security outcomes** come from the simulation (the break is an assumption), **cost numbers** (signing operations, signing seconds, evidence bytes) are measured on real implementations.

## Quick start

The code is in this repository (`palimpsest/`, `tests/`). Python 3.10 or newer; dependencies are `cryptography` and `pqcrypto` (PQClean builds of ML-DSA and SLH-DSA).

```bash
hf download quodvis/palimpsest --repo-type dataset --local-dir palimpsest-bench
cd palimpsest-bench
pip install -e .[test]
python -m pytest -q                                  # 15 tests, about 10 s
python -m palimpsest.runner --out results/run.json   # full matrix, about 3 min on 2 cores
python -m palimpsest.primitives > results/primitives.json
python -m palimpsest.report results/run.json results/primitives.json results/RESULTS.md
```

The tables in `RESULTS.md` come from the default settings of this run (seed 1, 300 records, capacity 100 per year).

## Setup

* An archive holds N synthetic records created in years 0, 1 and 2. Horizon: 50 years.
* **Break timeline** (input): the year from which a forger exists for each algorithm.
* **Adversary**: from the break year on it holds the private keys of that algorithm (key recovery), for every party. It never holds a key of an unbroken algorithm. It may also overwrite stored data of year 0 (storage-write capability) at the first moment it holds a key. It can also present forged evidence directly.
* **Advisory lead L** (input): the operator learns of a break L years before it happens. Negative L means it learns afterwards.
* **Verifier**: sees only the claimed record, the claimed year, the evidence and public keys. It deprecates an algorithm from its break year (margin 0 in v0.1).
* **Capacity** (input): record operations the operator can perform per year. It models a large archive in a scaled-down run.

Order within a year: breaks take effect, then the adversary may overwrite stored year-0 data, then the operator ingests, then the operator maintains (renewal), then verification runs.

## Schemes (reference implementations)

| id | idea |
| --- | --- |
| s0_lenient | One ECDSA signature by the hospital per record. Verifier accepts any valid signature. |
| s0_strict | Same, but the verifier rejects once ECDSA is deprecated. |
| s1_ers_agg | Timestamp renewal over Merkle aggregates, in the spirit of RFC 4998 (one signature per renewal). Verifier requires each renewal to precede the deprecation of the previous algorithm. Written from the author's understanding of the RFC; not checked against it line by line. |
| s3_naive_resign | Per-record re-signing by the custodian with the newest algorithm. The new layer carries no time. |
| s3t_resign_timed | Same, but each layer carries the year and the verifier applies the s1 renewal-before-deprecation rule. |

To add a scheme, implement the methods listed at the top of `palimpsest/schemes.py` and register it in `SCHEMES`. Contributions are welcome through the Community tab.

## Scenarios

| id | break years | what it probes |
| --- | --- | --- |
| std | ECDSA 15 | the ordinary case |
| early | ECDSA 8 | less time to react |
| pq-first | ML-DSA 12, ECDSA 25 | a post-quantum algorithm fails first |
| pq-flaw | ECDSA 12, ML-DSA 20 | both fail, later |
| double-early | ECDSA 4, ML-DSA 4 | both fail almost at once, early |

Advisory leads in the default run: -3, 0, +2, +10 years.

## Metrics (per year, then aggregated)

* **False-accept years**: years in which the verifier accepts a forged presentation or a rewritten year-0 record (worst case over attack years).
* **Mean FRR**: share of genuine year-1/2 claims the verifier rejects, averaged over years.
* **Evidence bytes** for one record at year 50.
* **Signing operations and seconds** by the operator (includes re-protection of the attacker-rewritten records).

The full tables are in `RESULTS.md` in this repository.

## What the v0.1 tables show

These are statements about the model, not about the real world.

1. A scheme that keeps only the original signature is either unsafe (s0_lenient: accepts forgeries in every year after the break) or unavailable (s0_strict: rejects every genuine record after the break).
2. Re-signing without time information (s3_naive_resign) accepts rewritten records for the whole period after the break, whatever the advisory lead, because the new signature certifies whatever was in storage.
3. Schemes with a renewal-before-deprecation rule (s1_ers_agg, s3t_resign_timed) had no false accepts in any scenario. They pay in availability when renewal is late: with lead 0 or earlier, the mean FRR of s1_ers_agg was 0.54 to 0.98 across scenarios, i.e. most genuine claims fail after the break.
4. The per-record variant needs one signature per record per renewal. With capacity below N it spans several years, and records handled after the deadline fail (s3t_resign_timed, std, lead +2: mean FRR 0.45 at capacity 100, 0.75 at 30, 0.00 at 300).

## Limitations

* Hash functions are assumed secure. Hash breaks are not modelled in v0.1.
* One adversary strategy per scheme (best-effort with recovered keys and storage write). A cleverer attacker could do worse to any scheme; no false accepts means none found, not a proof.
* The verifier knows break years exactly (margin 0). Real verifiers rely on deprecation policy.
* Trusted time is modelled implicitly by the custodian's signed years. No external timestamp authority, no network, no key custody failures, no storage loss or bit rot.
* The archive is small (default 300 records) and the operator capacity is a scaled number. Signing seconds are measured; projections to millions of records are arithmetic, not measurement.
* Speeds come from the PQClean builds in the pqcrypto wheel on a shared cloud CPU. ML-DSA signing was roughly 146 per second there, well below published optimized figures. Measure on your own machine.
* Implementation bugs and side channels of the cryptographic libraries are out of scope.
* No real medical records, retention periods, or legal requirements are encoded. Record types and retention years are not modelled.

## Data card

All records are synthetic byte strings (a fixed prefix plus seeded random bytes). Keys are generated at run time. No personal data, no secrets, no third-party datasets. Seeds are fixed; boolean outcomes are reproducible, while signature bytes and timings vary between runs.

## Versioning

0.x may change scenarios and metrics; results are tagged with the version. A scenario or metric change bumps the minor version and is listed in `CHANGELOG.md`. Corrections to the scoring code are announced there as well.

## License

Apache-2.0 (code). Results files are CC BY 4.0.
