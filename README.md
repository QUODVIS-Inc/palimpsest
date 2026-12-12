---
license: apache-2.0
pretty_name: Palimpsest
tags:
- post-quantum-cryptography
- long-term-preservation
- digital-signatures
- simulation
- evidence-records
- healthcare
---

# Palimpsest — v0.2.2 (preview)

A palimpsest is a manuscript scraped clean and written over. That is the attack this testbed is built around: once a signature algorithm or hash function breaks, stored records can be rewritten and then protected again by whoever re-signs them.

A small, deterministic **simulation testbed** (a benchmark in the making) for one question:

> A record was archived in year 0. A signature algorithm or the record hash breaks in year *B*, and the archive operator hears about it *L* years earlier or later. In year *t*, can a third party who sees only the stored evidence and public keys still **accept the genuine record and reject a forged or rewritten one**, and what did keeping that promise cost?

日本語の要約: 診療記録のように数十年保存する記録を想定し、署名アルゴリズムやハッシュ関数が破られる年を仮定したタイムラインの下で、保存方式を動かして「第三者が正しい記録を受理し、偽造・書き換えを拒否できるか」と「そのための署名作業量・証拠サイズ」を測るシミュレーションです。量子計算機がいつ実現するかは主張しません。破りの年は入力として与える仮定です。実際の医療記録は一切使いません。

## Status: read this first

This is a **v0.2.2 preview** of a testbed, not yet a benchmark in the usual sense.

| Question a reviewer would ask | Answer today |
| --- | --- |
| Is the scoring independent of the scheme authors? | No. The adversary, the verifier rules and all reference schemes were written by one person. Tests check the model against the author's expectations. |
| Do the baselines include standard implementations? | Partly. `ers_rfc4998` follows the structure and verification order of RFC 4998 (read from the RFC text); its hash-tree logic is checked against 44 real evidence records (see *Conformance*). `lta_per_record` imitates PAdES-LTA document timestamps. Neither is byte-compatible with a standard format (no ASN.1 encoding of whole records), and no other implementation was run against the schemes. |
| Is the result a finding or a consequence of the rules? | Largely a consequence. Schemes whose verifier binds renewal to time are safe in this model because the model gives the adversary no way around that rule. See *What the numbers say*. |
| Has a cryptographer or a preservation-service practitioner reviewed it? | No. Reviews and issues are very welcome. |
| Are there third-party submissions or a held-out set in use? | The mechanism exists, including a sandboxed runner and a leaderboard (below). No submission has been received and no held-out run has been published. |

Close prior work, which this does not replace: RFC 4998 / RFC 6283 (evidence record syntax), ETSI TS 119 511 / 119 512 (preservation service requirements and protocols), BSI TR-03125, IETF individual drafts on post-quantum evidence records, and the ELSA long-term storage evaluation (which uses an electronic-health-record scenario). What this adds is a runnable comparison under an explicit break timeline with a third-party verifier and measured costs. It is not the first of anything.

## What it is, and what it is not

| It is | It is not |
| --- | --- |
| A simulator of archive protocol logic under an assumed break timeline | A security proof for any scheme |
| Real signatures (ECDSA P-256, ML-DSA-65, SLH-DSA-SHA2-128f) in every check | A statement about when quantum computers will exist |
| A comparison of schemes under the same attacker and verifier | A performance benchmark of the cryptographic libraries |
| Fully synthetic data | Built from any real medical record |
| A conformance test for ETSI/eIDAS or RFC 4998 | — it checks none of those |

Two kinds of numbers are kept apart: **security outcomes** come from the simulation (the break is an assumption), **cost numbers** (signing operations, signing seconds, evidence bytes) are measured on real implementations.

## Quick start

```bash
pip install -e .[test]
python -m pytest -q                                                       # 39 tests, about 25 s
python -m palimpsest.runner --set named --out results/named.json          # 8 scenarios x 4 leads x 6 schemes, about 5 min on 2 cores
python -m palimpsest.runner --set dev --n 150 --k 5 --out results/dev.json  # 60 random scenarios, about 3 min
python -m palimpsest.report results/named.json results/dev.json results/primitives.json RESULTS.md
python -m palimpsest.primitives                                           # speed/size of the primitives on your machine
pip install asn1crypto && python conformance/ers_vectors.py <clone of BSI ERVerifyTool>   # real evidence records
```

Python 3.10+. Dependencies: `cryptography`, `pqcrypto` (PQClean builds of ML-DSA and SLH-DSA).

## Model

* An archive holds N synthetic records created in years 0, 1 and 2. Horizon: 50 years.
* **Break timeline** (input): the year from which a forger exists for each signature algorithm, and the year from which SHA-256 collisions can be produced.
* **Adversary**: from a break year on it holds the private keys of that algorithm (key recovery, all parties including the timestamp authority) and, after a hash break, can make colliding records. It overwrites stored data of year 0 at the earliest break (or at each break year in the named set) and can also present forged evidence directly. It never holds a key of an unbroken algorithm. Collisions are modelled for the record hash only; inner nodes of hash trees are not attacked.
* **Advisory lead L** (input): the operator learns of a break L years before it happens. Negative L means afterwards.
* **Timestamp authority (TSA)**: for `ers_rfc4998` and `lta_per_record`, tokens come from a separate party that adopts a new algorithm `tsa_lag` years after the operator.
* **Verifier**: sees only the claim, the evidence, public keys and its deprecation policy (margin 0 in v0.2: an algorithm is deprecated from its true break year).
* **Capacity**: per-record operations per year for per-record schemes (a scaled-down stand-in for archive size).

Order within a year: breaks take effect → adversary overwrites stored year-0 data → operator ingests → operator maintenance (renewal) → verification.

## Schemes

| id | idea |
| --- | --- |
| `s0_lenient` | One ECDSA signature by the hospital per record. The verifier accepts any valid signature. |
| `s0_strict` | Same, but the verifier rejects once the algorithm or hash is deprecated. |
| `s3_naive_resign` | Per-record re-signing by the operator with the newest algorithm and hash. The new layer carries no time. |
| `s3t_resign_timed` | Same, but each layer carries the year; the verifier requires every renewal to precede deprecation of the previous layer's algorithm and hash. |
| `lta_per_record` | PAdES-LTA style: like `s3t_resign_timed`, but renewals are document timestamps from a TSA. |
| `ers_rfc4998` | Archive timestamp chains after RFC 4998: reduced hash trees, timestamp renewal batched over many records, hash-tree renewal into a new chain, verification in the order of section 5.3. |

To add your own, see `palimpsest/api.py`:

```bash
python -m palimpsest.api mymodule:MyScheme                   # contract smoke test
python -m palimpsest.runner --set dev --plugin mymodule:MyScheme
```

## Conformance

`conformance/ers_vectors.py` runs the reduced-hash-tree verification of `palimpsest.ers` over DER evidence records from the BSI ERVerifyTool test set (Apache-2.0; clone it, it is not copied here). It parses each record, recomputes the root from the partial hash trees and compares it with the message imprint in the RFC 3161 timestamp token, and checks that a renewal timestamp covers the hash of the previous token. Result: 44 valid records pass (11 with multi-level trees), the 2 records with a corrupt hash tree fail. Running it found a real bug in v0.2.0 (see `CHANGELOG.md`). It does not check the data object's own hash, timestamp signatures, certificate chains or links between hash-tree renewals, so it is evidence for the tree logic only.

## Running someone else's scheme

```bash
python -m palimpsest.runner --set dev --n 150 --k 5 --plugin mymodule:MyScheme --sandbox path/to/folder --out results/mine.json
python -m palimpsest.leaderboard results/dev.json results/mine.json -o LEADERBOARD.md
```

`--sandbox` runs the submitted class in a separate Linux process with no network, with only the system's `/usr`, this package and the submission folder visible (read-only) plus a small scratch disk, no capabilities, a memory limit and a time limit per call (`PALIMPSEST_CALL_TIMEOUT`, default 300 s). Only plain data (bytes, numbers, strings, lists, dicts) crosses the pipe, nothing is unpickled. Signing, verification and hashing are done by the harness, which holds the keys. `verify` runs in a second fresh process that never sees the operator's state. A submission that crashes, times out or sends malformed data fails that cell; it is listed last in the leaderboard, not ranked. Needs Linux with unprivileged user namespaces (`unshare`, `setpriv`); tests skip otherwise.

What this does not give you: protection from kernel bugs, a cap on the number of processes a submission starts, or protection from timing side channels. Read code before you run it on a machine that holds secrets, and run held-out evaluations on a machine that holds none (the held-out seed must never be on disk where a submission can read it; inside the sandbox it is not mounted). `LEADERBOARD.md` ranks the reference schemes on the development set; the held-out run has not been done.

## Scenario sets

* **Named** (hand-written, 8 scenarios × advisory leads −3, 0, +2, +10): `std` (ECDSA 15), `early` (ECDSA 8), `pq-first` (ML-DSA 12, ECDSA 25), `pq-flaw` (ECDSA 12, ML-DSA 20), `double-early` (both at 4), `hash-only` (SHA-256 collisions from 10), `sig+hash` (collisions from 8, ECDSA 15), `tsa-slow` (ECDSA 15, TSA 4 years behind).
* **Development set**: 60 seeded random scenarios (`palimpsest/scenarios.py`, seed 2026). Everyone can run and tune against it.
* **Held-out set**: the maintainers keep a secret seed string. Its SHA-256 is published as `HELDOUT_COMMITMENT` in `palimpsest/scenarios.py`: `869d60619a988208c777f7e7e08b319f834a91b2b20163c9ec410fcf57bf6a40`. When results from the held-out set are published, the seed is revealed so that anyone can check the hash and regenerate the scenarios (`--set heldout --heldout-seed <string>`). A submitter sends code, the maintainers run it. `--sandbox` isolates submitted code (see *Running someone else's scheme*), but it is not a guarantee: read the code and run it on a machine without secrets.

## Metrics

All are measured **relative to the first break** in a scenario, so they do not depend on the 50-year horizon.

* `unsafe` (10 and 30 year windows): share of years after the first break in which a forged or rewritten claim was accepted.
* `frr` (10 and 30 year windows): mean share of genuine claims rejected.
* `ttf`, `ttu`: years from the first break to the first false accept / to the first year in which at least half of the genuine claims fail.
* `P(false accept)`: share of scenarios with any false-accept year in the 30-year window.
* Signing operations per record, signing seconds, evidence bytes (first checked year and year 50).
* `pre_far`, `pre_frr`: failures before the first break. They must be zero; the runs report them.

Aggregates over scenarios carry 95% bootstrap intervals (Wilson for proportions). Everything is in `RESULTS.md`, generated by `palimpsest.report` from the run files. The raw run files (`results/v0_2_named.json`, `results/v0_2_dev.json`) are not in this repository copy yet; regenerate them with the commands above (outcomes are deterministic, timings are not).

## What the numbers say

Statements about the model, not about the real world. Numbers: development set, 60 scenarios (`RESULTS.md` has the intervals).

1. A scheme that keeps only the original signature is either unsafe (`s0_lenient`: false accepts in 99% of post-break years) or unavailable (`s0_strict`: 99% of genuine claims rejected).
2. Re-signing without time information (`s3_naive_resign`) accepted a rewritten record in 65% of scenarios (95% interval 52–76%), also when the trigger was a hash collision, because the new layer certifies whatever sits in storage. If the operator renews before the break, the rewrite fails; if after, it succeeds.
3. The three schemes whose verifier ties each renewal to the previous layer's deprecation (`s3t_resign_timed`, `lta_per_record`, `ers_rfc4998`) had no false accepts in any development or named scenario against this adversary. "None found" is not a proof.
4. They differ in cost and availability, not safety. Signing operations per record: about 2.4 for the per-record schemes, 0.03 for the aggregated `ers_rfc4998`. With the per-record schemes and capacity 100 for 300 records, renewal takes three years, so with lead +2 about 60% of genuine claims fail in the window after the break; the aggregated scheme, with the same lead, has none (`std`, lead +2). With a late warning (lead ≤ 0), all three fail about 95–98% of genuine claims in the 30-year window.
5. A TSA that adopts new algorithms late hurts the TSA-based schemes: in `tsa-slow` with lead +2, `lta_per_record` and `ers_rfc4998` reject all genuine claims after the break, `s3t_resign_timed` (operator signs itself) about 60%. In the random set the difference is within the intervals.

## Limitations

* Hash breaks are modelled only for the record hash. Inner nodes of Merkle/reduced hash trees are not attacked.
* One adversary strategy per scheme (best effort with recovered keys, collisions and storage write). "No false accepts" means none found.
* The verifier knows break years exactly (margin 0). Real verifiers rely on deprecation policy that lags or leads.
* TSA outage, key compromise of a single TSA only, certificate revocation, storage loss and bit rot are not modelled. Offline verification after a hospital closes and partial migration are planned, not implemented.
* The archive is small (150–300 records). Signing seconds are measured; projections to millions of records are arithmetic, not measurement.
* Speeds come from the PQClean builds in the `pqcrypto` wheel on a shared cloud CPU. ML-DSA signing was about 146 per second there, far below published optimized figures. Use `python -m palimpsest.primitives` on your own machine.
* The development set draws ECDSA breaks in years 6–20 and one attack per scenario at the earliest break; scenario priors are the author's choice, not a forecast.
* Implementation bugs and side channels of the cryptographic libraries are out of scope.
* No real medical records, retention periods or legal requirements are encoded.

## Data card

All records are synthetic byte strings (`SYNTHETIC-RECORD|id|year|` plus seeded random bytes). Keys are generated at run time. No personal data, no secrets, no third-party datasets. Seeds are fixed; boolean outcomes are reproducible, while signature bytes and timings vary between runs.

## Versioning

`0.x` may change scenarios and metrics; results are tagged with the version and are only comparable within a version. Changes are listed in `CHANGELOG.md`.

## License

Apache-2.0 (code). Results files are CC BY 4.0.
