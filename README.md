---
license: apache-2.0
pretty_name: Palimpsest
tags:
- post-quantum-cryptography
- long-term-preservation
- digital-signatures
- simulation
- evidence-records
---

# Palimpsest — v0.7.0 (preview)

A palimpsest is a manuscript scraped clean and written over. That is the attack this testbed is built around: once a signature algorithm or hash function breaks, stored records can be rewritten and then protected again by whoever re-signs them.

A small, deterministic **simulation testbed** (a benchmark in the making) for one question:

> A record was archived in year 0. A signature algorithm or the record hash breaks in year *B*, and the archive operator hears about it *L* years earlier or later. In year *t*, can a third party who sees only the stored evidence and public keys still **accept the genuine record and reject a forged or rewritten one**, and what did keeping that promise cost?

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25158851.svg)](https://doi.org/10.5281/zenodo.25158851)

**Where it lives.** Source, issues and pull requests: GitHub, `https://github.com/QUODVIS-Inc/palimpsest`
(canonical from 0.6.0). The Hugging Face dataset `quodvis/palimpsest` carries the same content and is updated
with each release.

## What it measures, in terms you already know (0.7.0)

**An executable Mosca inequality.** Mosca's rule for post-quantum migration says: if X (how long data must stay
secret) plus Y (how long migration takes) exceeds Z (time until a quantum computer breaks today's public-key
cryptography), the data is already at risk. The confidentiality track runs exactly that question year by year
with real encryption: X comes from the scenario pack, Y from what the scheme or agent does, Z from the scenario.
Where a closed form exists the simulator reproduces it exactly (`tests/test_mosca.py`, 94 cases).

**No guess about when anything breaks.** Since 0.7.0 the confidentiality track is reported on stress sets
(`palimpsest/stress.py`, `STRESS.md`) that are built the way established evaluations avoid the same problem:

| Borrowed from | What it does there | What it does here |
| --- | --- | --- |
| ImageNet-C (Hendrycks and Dietterich, 2019) | Every corruption at every severity; scores averaged over severities | Every break year 2028-2056 for three break families (quantum computer, ML-KEM flaw, both), three warning leads, two re-wrap capacities, two adversaries: 540 scenarios per pack |
| Federal Reserve stress tests | Published baseline and severely adverse scenarios, "not forecasts" | Four named supervisory scenarios (baseline, adverse, severely adverse, ML-KEM flaw) |
| Mosca's inequality | X + Y > Z, then worry | Headline **safe from**: the earliest break year from which nothing is exposed in any condition |
| Global Risk Institute Quantum Threat Timeline (26 experts) | Probability of a quantum computer within 10 / 15 years | The only probability used, and only as a secondary number: a published Weibull fit (Shaw 2026) for the quantum family |
| CAGE Challenge / CybORG (autonomous cyber defence) | A blue agent against scripted red agents; scripted baselines | The agent track: an agent operates the archive against scripted adversaries; scripted baseline agents |
| PQC readiness assessments | Mean time to crypto-swap (MTTC) | **Time to crypto-swap**: years from learning that a KEM in use will break to the last record moved |

What still comes from the maintainer: the domain numbers of the packs (how long content stays sensitive), the
grid itself (which years, leads, capacities and adversaries are tried) and the adversary's rules. The integrity
track and the older development sets still draw break years from the maintainer's priors; they are kept for
comparison and will move to the same design.

Not measured here: whether ML-KEM itself is secure, how fast libraries are, how much of an organisation's code
hard-codes its cryptography or is covered by a cryptographic bill of materials (CBOM), or how networks handle
larger handshakes. Those are other evaluations; this one compares archive schemes and operating decisions under
the same breaks.

## Status: read this first

> **Research preview.** Do not use these results for procurement, compliance or clinical decisions. Break years
> are simulated (the confidentiality track is reported over every break year with no prior since 0.7.0; the
> integrity track still uses the author's priors), and no scheme here has been reviewed by a
> cryptographer or certified against any standard. The medical pack is one example scenario: it encodes a
> statutory retention period and nothing else, and has not been validated for clinical use.

This is a **v0.7.0 preview** of a testbed, not yet a benchmark in the usual sense.

| Question a reviewer would ask | Answer today |
| --- | --- |
| Is the scoring independent of the scheme authors? | No. The adversary, the verifier rules and all reference schemes were written by one person. Tests check the model against the author's expectations. |
| Do the baselines include standard implementations? | Partly. `ers_rfc4998` follows the structure and verification order of RFC 4998 (read from the RFC text); its hash-tree logic is checked against 44 real evidence records and agrees with the BSI ERVerifyTool on 18 of 18 test files (see *Conformance*). `lta_per_record` imitates PAdES-LTA document timestamps. `ers_rfc4998` writes its evidence as a DER evidence record with RFC 3161 tokens, and the BSI ERVerifyTool reads it and agrees with the scheme's verdict (see *Conformance*); `lta_per_record` is not byte-compatible with any standard format, and no other implementation was run against it. |
| Is the result a finding or a consequence of the rules? | Largely a consequence. Schemes whose verifier binds renewal to time are safe in this model because the model gives the adversary no way around that rule. See *What the numbers say*. |
| Has a cryptographer or a preservation-service practitioner reviewed it? | No. Reviews and issues are very welcome. |
| Are there third-party submissions or a held-out set in use? | The mechanism exists, including a sandboxed runner, a report card for every submission and separate leaderboards for schemes and agents (below). No third-party submission has been received. One AI model has been evaluated by the maintainer: a small open-weight model run locally (`LEADERBOARD_AGENTS.md`). The 0.2 held-out set has been run on the six reference schemes and its seed is revealed (below, `LEADERBOARD_HELDOUT.md`); the 0.3 held-out set is sealed and has not been run. |

Close prior work, which this does not replace: RFC 4998 / RFC 6283 (evidence record syntax), ETSI TS 119 511 / 119 512 (preservation service requirements and protocols), BSI TR-03125, IETF individual drafts on post-quantum evidence records, and the ELSA long-term storage evaluation (which uses an electronic-health-record scenario). What this adds is a runnable comparison under an explicit break timeline with a third-party verifier and measured costs. It is not the first of anything.

## Two tracks (0.4.0)

| Track | Question | Adversary | Real cryptography | Simulated |
| --- | --- | --- | --- | --- |
| **Integrity** (since 0.1) | Does a third party still accept genuine records and reject rewritten ones after a signature algorithm or hash breaks? | Forges signatures with recovered keys, registers hash collisions, rewrites storage | ECDSA P-256, ML-DSA-65, SLH-DSA-SHA2-128f, SHA-256, SHA3-512, RFC 4998 / RFC 3161 DER | The year a primitive breaks |
| **Confidentiality** (new) | Does recorded ciphertext stay secret for as long as the content is sensitive ("harvest now, decrypt later")? | Records transfers, steals backups, decrypts once the KEM breaks | X25519, ML-KEM-768 (FIPS 203), X-Wing combiner (draft-connolly-cfrg-xwing-kem-11), HKDF, AES-256-GCM | The year a KEM breaks |

Both tracks run over **scenario packs** (`palimpsest/packs.py`) that fix the domain numbers: retention period
(with its legal source where one exists), sensitivity period, record volume and exposure. Packs so far:
`medical-jp` (medical records, Medical Practitioners Act art. 24: five years), `ledger-jp` (corporate books,
Corporation Tax Act: seven years, ten with a carried-forward loss) and `llm-ops` (model weights and agent audit
logs; no statutory period, all numbers assumed). Sensitivity periods are the author's assumptions and say so.
The integrity track does not read packs yet; its window is still the fixed 10 and 30 years.

## What to submit: a scheme or an agent (0.6.0)

Palimpsest evaluates two different kinds of thing. They use different commands, are scored by the same
environment, and are ranked on **separate leaderboards**, so a scheme never competes with an AI model.

| | **Scheme** | **Agent** |
| --- | --- | --- |
| What it is | Code that *is* the archive's behaviour: how records are signed, renewed, wrapped, verified | A decision maker that *operates* an archive: each year it reads an observation and chooses actions |
| Typical submitter | Protocol designer, preservation-service vendor, library author | AI model (any OpenAI-compatible chat model), rule engine, operations runbook written as code |
| Interface | `palimpsest.api` (integrity) or `palimpsest.conf.ConfScheme` (confidentiality) | `act(observation) -> action` (`palimpsest/agents.py`, agent API 1) |
| Tracks | Integrity and confidentiality | Confidentiality only (an integrity agent track is not built yet) |
| Command | `python -m palimpsest.evaluate scheme --track ... --plugin mod:Class` | `python -m palimpsest.evaluate agent --agent llm --llm-model M` or `--agent mod:Class` |
| Leaderboard | `LEADERBOARD*.md` (integrity), `RESULTS_CONF.md` (confidentiality) | `LEADERBOARD_AGENTS.md` |
| Compared with | Reference schemes | Scripted baseline agents, each equal to a reference scheme |
| Extra numbers | — | Decisions, invalid actions, tokens, time |

If your AI model *writes code* for a scheme, submit the code as a scheme (and say that a model wrote it).
If it *makes decisions* while the archive runs, submit it as an agent. The report says at its top which kind
was evaluated and which leaderboard it belongs to; entries named `agent:...` are always agents.

**Every evaluation produces a report card** (`REPORT.md` and `report.json`) with five parts:

1. *Scores* with 95% intervals.
2. *Placement* among the reference entries, with a paired sign test against each (ties are called ties).
3. *Diagnosis and suggestions*: each finding names its evidence and maps to `WEAKNESSES.md` (W1-W8) or to the
   confidentiality checks (K1 only-ML-KEM exposure, K2 harvested in transit, K3 backups, A1 availability,
   G1 invalid agent actions). Findings that do not separate you from the best reference are marked
   *minor (within noise)*.
4. *Evidence*: the scenarios behind the numbers (break years, warning lead, channel, years to failure).
5. *Limits* of the evaluation, including those specific to the submission type.

```bash
# schemes
python -m palimpsest.evaluate scheme --track confidentiality --plugin examples.conf_submission:MlKemThenHybrid
python -m palimpsest.evaluate scheme --track integrity --plugin mymod:MyScheme --sandbox /tmp/sbx
# agents
python -m palimpsest.evaluate agent --agent examples.agent_submission:Cautious --pack medical-jp
PALIMPSEST_LLM_API_KEY=... python -m palimpsest.evaluate agent --agent llm \
    --llm-model <model> --llm-base-url <https://.../v1> --pack ledger-jp --n-scenarios 20
```

**First AI model (0.6.1).** Qwen2.5-1.5B-Instruct (4-bit, llama.cpp on two CPU cores, no API) ran 900 decisions on the first 10 scenarios of each pack with no invalid action. It picked the hybrid KEM 95% of the time and is not distinguishable from the `hybrid-from-start` baseline on any pack; its few deviations (X25519 alone, or ML-KEM-768 alone even after ML-KEM-768's break was announced) raise its chance of any exposure. Decisions were not exactly reproducible at temperature 0 (outcomes were). Details, decision logs and the model file's hash are in `LEADERBOARD_AGENTS.md` and `leaderboard/agents/`. To run a local model yourself, start any OpenAI-compatible server (llama.cpp `llama-server`, vLLM, Ollama) and pass `--llm-base-url http://127.0.0.1:8080/v1`.

Example reports are in `examples/reports/`. To submit, open the matching issue template on GitHub (`CONTRIBUTING.md`). The agent only sees what an operator would know in that year
(announced advisories, the policy date, the archive's contents, its capacity); break years are hidden until
announced, and a test checks this. The LLM adapter uses temperature 0 and no chat history; the API key is read
only from the environment.

## What it is, and what it is not

| It is | It is not |
| --- | --- |
| A simulator of archive protocol logic under an assumed break timeline | A security proof for any scheme |
| Real signatures (ECDSA P-256, ML-DSA-65, SLH-DSA-SHA2-128f) and real KEMs (X25519, ML-KEM-768, X-Wing) in every check | A statement about when quantum computers will exist |
| A comparison of schemes under the same attacker and verifier | A performance benchmark of the cryptographic libraries |
| Fully synthetic data | Built from any real medical record |
| A conformance test for ETSI/eIDAS or RFC 4998 | — it checks none of those |

Two kinds of numbers are kept apart: **security outcomes** come from the simulation (the break is an assumption), **cost numbers** (signing operations, signing seconds, evidence bytes) are measured on real implementations.

## Quick start

```bash
pip install -e .[test]
python -m pytest -q                                                       # 82 tests, about 1 min
python -m palimpsest.runner --set named --out results/named.json          # 8 scenarios x 4 leads x 6 schemes, about 5 min on 2 cores
python -m palimpsest.runner --set dev --n 150 --k 5 --out results/dev.json  # 60 random scenarios, about 3 min
python -m palimpsest.runner --set named3 --n 150 --k 5 --out results/named3.json   # 0.3 realistic conditions, about 1 min
python -m palimpsest.runner --set dev3 --n 150 --k 5 --out results/dev3.json       # 60 scenarios with outages, policy offsets, load; about 3 min
python -m palimpsest.runner --set legal --n 150 --k 5 --out results/legal.json      # verifier policy from published dates (NIST, BSI, EU); about 6 min
python -m palimpsest.report_legal results/legal.json RESULTS_LEGAL.md
python -m palimpsest.report results/named.json results/dev.json results/primitives.json RESULTS.md
python -m palimpsest.primitives                                           # speed/size of the primitives on your machine
python -m palimpsest.conf --pack medical-jp --set dev --out results/conf_dev_medical-jp.json   # confidentiality track, seconds
python -m palimpsest.conf --pack medical-jp --set named --out results/conf_named_medical-jp.json
python -m palimpsest.report_conf results/conf_dev_*.json results/conf_named_*.json -o RESULTS_CONF.md
python -m palimpsest.schema results/*.json                                # check run files against the versioned format
python quality/audit.py                                                   # benchmark self-audit, see QUALITY.md
python quality/sensitivity.py priors && python quality/sensitivity.py scale && python quality/sensitivity.py report   # SENSITIVITY.md, about 1.5 h on 2 cores
python -I conformance/openssl_ts_check.py                                 # our RFC 3161 tokens checked by openssl ts -verify
python -I conformance/xwing_vectors.py <clone of draft-connolly-cfrg-xwing-kem>/spec/test-vectors.json
pip install asn1crypto && python conformance/ers_vectors.py <clone of BSI ERVerifyTool>   # real evidence records
python -I conformance/bsi_tool_compare.py <built clone of BSI ERVerifyTool>              # compare with the tool's verdicts (needs Java and Gradle)
python -I conformance/ers_der_check.py <built clone of BSI ERVerifyTool>   # DER evidence records made here, checked by the tool
python -I conformance/ers_scheme_check.py <built clone of BSI ERVerifyTool>                  # the scheme's own evidence, exported as DER, checked by the tool
```

Python 3.10+. Dependencies: `cryptography` 46 or later (X25519, AES-GCM, and OpenSSL's ML-KEM and ML-DSA), `pqcrypto` (PQClean builds of ML-DSA, SLH-DSA and ML-KEM), `kyber-py` (pure-Python ML-KEM, used for X-Wing as specified), `asn1crypto` (DER tokens and evidence records). The self-audit also needs `great_expectations`, `cleanlab[datalab]`, `scipy` and `pandas`.

## Independent implementations

The post-quantum primitives come from interchangeable code bases (`palimpsest/impls.py`): ML-KEM-768 from PQClean,
OpenSSL (through `cryptography`) or `kyber-py`; ML-DSA-65 from PQClean or OpenSSL. Choose with `--mlkem` / `--mldsa`
(or `PALIMPSEST_MLKEM` / `PALIMPSEST_MLDSA`). Checks:

* Cross-implementation tests (`tests/test_impls.py`): keys, ciphertexts and signatures made by one code base are
  accepted by the others, in every direction; the same ML-KEM seed gives the same key in OpenSSL and `kyber-py`.
* Outcomes do not depend on the implementation: the confidentiality development set (ledger-jp, 420 cells) gives
  identical outcomes with each of the three ML-KEM implementations, and the integrity development set (360 cells)
  gives identical outcomes with PQClean and OpenSSL ML-DSA. Only timings differ.
* X-Wing as specified (`c6_xwing_spec`, `palimpsest.impls.XWingSpec`): reproduces all three test vectors of
  draft-connolly-cfrg-xwing-kem (public key, ciphertext, shared secret) and gives the same outcomes as
  `c3_xwing_combiner`.
* The RFC 3161 tokens that the integrity track issues verify with `openssl ts -verify` (OpenSSL 3.0) and fail for
  changed data, a changed token or another TSA certificate: 32 of 32 expected verdicts
  (`conformance/openssl_ts_check.py`), in addition to the BSI ERVerifyTool checks below.

These are independent implementations of the primitives and of the evidence formats. The archive schemes
themselves are still all written here; no third-party scheme has been submitted.

## Sensitivity to the priors and larger sets

`SENSITIVITY.md` (from `quality/sensitivity.py`) changes each prior of the generators on its own and reruns.
Integrity: the time-bound schemes had no false accept under any of ten priors; only the order among the top three
moves. Confidentiality: starting with a hybrid KEM was best or tied for best under all 30 prior settings; below the top,
the order depends on the assumed quantum timeline. Larger sets: at 200 integrity scenarios, two of the three pairs
of time-bound schemes that the 60-scenario set could not separate are separated (`ers_rfc4998` and
`s3t_resign_timed` remain tied); at 500 confidentiality scenarios per pack the hybrid has significantly less
exposure than ML-KEM alone (p < 1e-6 in every pack).

## Confidentiality track

Every record is encrypted with AES-256-GCM under a fresh data key; the data key is wrapped for the archive with a
KEM. The adversary records a share of transfers when records are created and copies the archive in the backup
years of the scenario. From the year a KEM breaks it holds that KEM's decapsulation key and tries every copy:
real decapsulation, key derivation and decryption. A record counts as exposed if its plaintext is recovered before
it stops being sensitive (pack). Six reference schemes:

| Scheme | Data keys wrapped with | Migration |
| --- | --- | --- |
| `c0_x25519` | X25519 | never |
| `c1_x25519_rewrap` | X25519 | on warning of the X25519 break: new records X-Wing, stored ones re-wrapped (capacity-limited) |
| `c2_mlkem` | ML-KEM-768 | never |
| `c3_xwing_combiner` | X25519 + ML-KEM-768 with the X-Wing combiner (not interoperable X-Wing, see below) | never |
| `c4_policy_migrate` | X25519 | from a policy year (2030, 2035 or 2040): new records X-Wing, stored ones re-wrapped |
| `c5_mlkem_rewrap` | ML-KEM-768 | on warning of an ML-KEM break: re-wrap to X-Wing |
| `c6_xwing_spec` | X-Wing exactly as draft-connolly-cfrg-xwing-kem-11 (matches its test vectors) | never |

Metrics: exposed share (and by channel: transit, backup), probability of any exposure, owner availability
(the archive can still decrypt every record; catches broken re-wrapping), wrap bytes and KEM operations per record.
Scenarios: X25519 breaks in years 6–20 in 75% of scenarios (a quantum computer) and never in the rest; ML-KEM-768
breaks in 35% (years 8–45, cryptanalysis), independently. Results: `RESULTS_CONF.md`.

What it shows, within its assumptions: re-wrapping helps only copies taken after the re-wrap; everything recorded
in transit before migration stays exposed, which is why `c1` and `c4` lose to schemes that start with ML-KEM or a
hybrid. Hybrid and ML-KEM alone differ only when ML-KEM breaks first; the 60-scenario sets contain that too rarely to
separate them, the 500-scenario sets do (`SENSITIVITY.md`). The hybrid uses the draft's combiner and ciphertext layout but not its
key generation, so it is not X-Wing as specified and does not interoperate with X-Wing libraries; the scheme name
says "combiner" for that reason. `c6_xwing_spec` is X-Wing as specified; both give identical outcomes.

## Formats and versions

`palimpsest/schema.py` fixes three versions: the scheme interface (`API_VERSION = "1"`), the scenario description
(`palimpsest.scenario/1`) and the run file (`palimpsest.result/1`). Run files now carry `track`, `result_schema`,
`scenario_schema` and the full list of scenarios. Removing or renaming a field or changing a metric's meaning
raises the major number; adding fields does not. `python -m palimpsest.schema FILE...` validates run files,
including files from before 0.4.0 (treated as `palimpsest.result/0`).

## Benchmark quality

`QUALITY.md` reports a self-audit: data validity (Great Expectations), item analysis, redundancy (Cleanlab
Datalab), rank stability between development and held-out sets, paired tests between schemes, and mutation
testing with eight deliberately broken schemes (all eight detected on dev and dev3). It also lists what is
still weak: priors chosen by the author, effective sample sizes smaller than the scenario counts, and no
independent review.

## Related work (checked December 2026)

* Dilly and Martina, *A Post-Quantum Evidence Layer for Incremental Migration of Legacy Digital Signature Systems*,
  SBSeg 2026: closest to the integrity track (ML-DSA / SLH-DSA timestamps over Merkle roots, built on PreserveEU),
  with a signing / preservation / quantum-adversary timeline. Its measurements are descriptive and not packaged as
  a reusable benchmark.
* arXiv 2512.00110, post-quantum audit evidence for long-lived regulated systems (security models, migration
  patterns, case study); ePrint 2026/1467, Crypto-Agility Readiness Score over 43 repositories; a 2026 survey of
  post-quantum PKI benchmarking (Cryptography 10(1):11) that finds no standard evaluation framework.
* Post-quantum TLS performance frameworks (e.g. Montenegro et al., NICS Lab; arXiv 2603.11006) measure handshake
  cost of ML-KEM and hybrids; they do not model harvest-now-decrypt-later exposure over time.
* OpenSSF Model Signing (OMS) and CoSAI guidance on signing ML artefacts, and the MBOM-PQC preprint (2026), are
  the starting point for an `llm-ops` integrity pack (signed weights and provenance).

## Model

* An archive holds N synthetic records created in years 0, 1 and 2. Horizon: 50 years.
* **Break timeline** (input): the year from which a forger exists for each signature algorithm, and the year from which SHA-256 collisions can be produced.
* **Adversary**: from a break year on it holds the private keys of that algorithm (key recovery, all parties including the timestamp authority) and, after a hash break, can make colliding records. It overwrites stored data of year 0 at the earliest break (or at each break year in the named set) and can also present forged evidence directly. It never holds a key of an unbroken algorithm. Collisions are modelled for the record hash only; inner nodes of hash trees are not attacked.
* **Advisory lead L** (input): the operator learns of a break L years before it happens. Negative L means afterwards.
* **Timestamp authority (TSA)**: for `ers_rfc4998` and `lta_per_record`, tokens come from a separate party that adopts a new algorithm `tsa_lag` years after the operator.
* **Verifier**: sees only the claim, the evidence, public keys and its deprecation policy (margin 0 in v0.2: an algorithm is deprecated from its true break year).
* **Capacity**: per-record operations per year for per-record schemes (a scaled-down stand-in for archive size).
* **Realistic conditions (0.3)**: `tsa_outage` (the TSA issues no tokens in a span of years; there is no fallback TSA, so `lta_per_record` and `ers_rfc4998` cannot renew then; operator-signed schemes are unaffected), `verifier_margin` (the verifier's legal or policy deprecation date is that many years before the true break; negative means after it), and renewal load (capacity 5 to 300 records per year for 150 records, that is 30 down to 0.5 years of renewal work).

* **Policy dates (0.3.1, jurisdictions added in 0.3.2)**: `policy_dep` gives the verifier a calendar date from which it rejects an algorithm, whatever the real break year; `follow_policy` makes the operator move to ML-DSA one year before that date. Year 0 is 2026 (`palimpsest/legal.py`).

Order within a year: breaks take effect → adversary overwrites stored year-0 data → operator ingests → operator maintenance (renewal) → verification.

## Schemes

| id | idea |
| --- | --- |
| `s0_lenient` | One ECDSA signature by the hospital per record. The verifier accepts any valid signature. |
| `s0_strict` | Same, but the verifier rejects once the algorithm or hash is deprecated. |
| `s3_naive_resign` | Per-record re-signing by the operator with the newest algorithm and hash. The new layer carries no time. |
| `s3t_resign_timed` | Same, but each layer carries the year; the verifier requires every renewal to precede deprecation of the previous layer's algorithm and hash. |
| `lta_per_record` | PAdES-LTA style: like `s3t_resign_timed`, but renewals are document timestamps from a TSA. |
| `ers_rfc4998` | Archive timestamp chains after RFC 4998: reduced hash trees, timestamp renewal batched over many records, hash-tree renewal into a new chain, verification in the order of section 5.3. Tokens are DER (RFC 3161), record hashes are plain, and `Ers.evidence_record_der(rid)` exports a DER evidence record. |

To add your own, see `palimpsest/api.py`:

```bash
python -m palimpsest.api mymodule:MyScheme                   # contract smoke test
python -m palimpsest.runner --set dev --plugin mymodule:MyScheme
```

## Conformance

`conformance/ers_vectors.py` runs the reduced-hash-tree verification of `palimpsest.ers` over DER evidence records from the BSI ERVerifyTool test set (Apache-2.0; clone it, it is not copied here). It parses each record, recomputes the root from the partial hash trees and compares it with the message imprint in the RFC 3161 timestamp token, and checks that a renewal timestamp covers the hash of the previous token. Result: 44 valid records pass (11 with multi-level trees), the 2 records with a corrupt hash tree fail. Running it found a real bug in v0.2.0 (see `CHANGELOG.md`). It does not check the data object's own hash, timestamp signatures, certificate chains or links between hash-tree renewals, so it is evidence for the tree logic only. The ERVerifyTool program itself was also built and run (`conformance/bsi_tool_compare.py`, default RFC 4998 profile, `-data <xaip file>`) on the 18 XAIP test files that carry an evidence record: its verdict on the hash tree (flagged only for `xaip_nok_ers_wrong_intermediate_hash.xml`) agrees with `palimpsest.ers` on all 18. The tool also reported two other problems that palimpsest does not model (a mismatching AOID in `xaip_nok_ers_wrong_aoid.xml`, too many protected elements in `xaip_ok_sig_ok_v1_extra_pp_v2.xml`), and it could not check timestamp signatures or certificate paths offline. Since 0.3.3 the scheme emits DER. `ers_rfc4998` uses plain record hashes (no prefix), RFC 3161 timestamp tokens (CMS SignedData signed by a simulated authority; ECDSA tokens carry a self-signed certificate and an empty CRL, `palimpsest/der.py`), and the hash of the earlier chains is taken over the DER of the ArchiveTimeStampSequence. `conformance/ers_scheme_check.py` runs the scheme in a scenario with a hash break (two chains, SHA-256 then SHA3-512, 60 records), exports four records with `Ers.evidence_record_der` and gives them to the ERVerifyTool, once with the genuine content and once with changed content: in 8 of 8 cases the tool's hash-tree verdict equals `Ers.verify` (genuine consistent, changed inconsistent). `conformance/ers_der_check.py` builds records by hand for the cases the scheme does not produce on its own and gets 16 of 16 expected verdicts: valid trees, one and two hash-tree renewals and a timestamp renewal are accepted; changed data, a replaced tree entry, a renewal that hashes something else and a wrong link to the earlier chains are rejected. The tool's algorithm catalog (SHA-1 valid to 2015-12-31) is applied at the time of the next timestamp: a SHA-1 chain renewed into SHA-256 on 2012-06-01 or 2015-12-31 is suitable; renewed on 2016-01-01 or 2020-06-01, or only timestamp-renewed with SHA-1, it is not. That is the rule behind the policy-date results. Not covered: post-quantum tokens (the tool cannot read a token without a certificate, and no library here builds an ML-DSA certificate, so evidence that contains an ML-DSA token cannot be exported for the tool), certificate paths and revocation (the tool cannot check them offline), `lta_per_record`. Token dates are shifted into the past for the tool, which rejects a last timestamp dated after today. After the change from prefixed to plain record hashes every run set was run again: all outcome metrics are identical, only evidence sizes changed (tokens are now real DER).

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
* **Held-out set, 0.2** (60 scenarios, same generator as the development set): the seed string was `48119cc3ec818d941c1f3e71f2892ae1`. Its SHA-256 is `HELDOUT_COMMITMENT` in `palimpsest/scenarios.py` (`869d60619a988208c777f7e7e08b319f834a91b2b20163c9ec410fcf57bf6a40`), so anyone can check it and regenerate the scenarios with `--set heldout --heldout-seed <string>`. It has been run on the six reference schemes (`LEADERBOARD_HELDOUT.md`; the raw run file is not uploaded, regenerate it with the command above, outcomes are deterministic). A revealed set is a development set from now on.
* **Named 0.3** (`--set named3`): `outage-in-renewal`, `outage-late`, `heavy-load`, `legal-early+5`, `policy-lag-5`, `hash-policy-lag-5`, each at advisory leads -3, 0, +2, +10.
* **Development set 0.3** (`--set dev3`): 60 seeded scenarios (`generate_v3`, seed 2027) with TSA outages in about 40% of scenarios, verifier margin from -5 to +5 and capacity 5 to 300.
* **Held-out set, 0.3**: sealed. Only the SHA-256 of the seed string is published, `HELDOUT3_COMMITMENT = a03abd1d06a396ae5e323e3a4a26a36ce4bab344e3b25eb78cb45642ac240bb4`. It has not been run by anyone. A submitter sends code, the maintainers run it, `--sandbox` isolates it (see *Running someone else's scheme*) but is not a guarantee: read the code and run it on a machine without secrets.

* **Policy-date set 0.3.1/0.3.2** (`--set legal`, `palimpsest/legal.py`): verifier policy from published dates (see below) crossed with ten real break years (2031 to 2049, every second year, the author's grid) and advisory leads 0, +2, +10; 150 scenarios (five profiles including the control), plus a control profile `exact` (deprecation in the year of the break).

## Metrics

All are measured **relative to the first break** in a scenario, so they do not depend on the 50-year horizon.

* `unsafe` (10 and 30 year windows): share of years after the first break in which a forged or rewritten claim was accepted.
* `frr` (10 and 30 year windows): mean share of genuine claims rejected.
* `ttf`, `ttu`: years from the first break to the first false accept / to the first year in which at least half of the genuine claims fail.
* `P(false accept)`: share of scenarios with any false-accept year in the 30-year window.
* Signing operations per record, signing seconds, evidence bytes (first checked year and year 50).
* `pre_far`, `pre_frr`: failures before the first break. They must be zero; the runs report them.

Aggregates over scenarios carry 95% bootstrap intervals (Wilson for proportions). Everything for 0.2 is in `RESULTS.md` and for 0.3 in `RESULTS_V3.md`, generated by `palimpsest.report` from the run files. The raw run files (`results/v0_2_named.json`, `results/v0_2_dev.json`) are not in this repository copy yet; regenerate them with the commands above (outcomes are deterministic, timings are not).

## What the numbers say

Statements about the model, not about the real world. Numbers: development set, 60 scenarios (`RESULTS.md` has the intervals).

1. A scheme that keeps only the original signature is either unsafe (`s0_lenient`: false accepts in 99% of post-break years) or unavailable (`s0_strict`: 99% of genuine claims rejected).
2. Re-signing without time information (`s3_naive_resign`) accepted a rewritten record in 65% of scenarios (95% interval 52–76%), also when the trigger was a hash collision, because the new layer certifies whatever sits in storage. If the operator renews before the break, the rewrite fails; if after, it succeeds.
3. The three schemes whose verifier ties each renewal to the previous layer's deprecation (`s3t_resign_timed`, `lta_per_record`, `ers_rfc4998`) had no false accepts in any development or named scenario against this adversary. "None found" is not a proof.
4. They differ in cost and availability, not safety. Signing operations per record: about 2.4 for the per-record schemes, 0.03 for the aggregated `ers_rfc4998`. With the per-record schemes and capacity 100 for 300 records, renewal takes three years, so with lead +2 about 60% of genuine claims fail in the window after the break; the aggregated scheme, with the same lead, has none (`std`, lead +2). With a late warning (lead ≤ 0), all three fail about 95–98% of genuine claims in the 30-year window.
5. A TSA that adopts new algorithms late hurts the TSA-based schemes: in `tsa-slow` with lead +2, `lta_per_record` and `ers_rfc4998` reject all genuine claims after the break, `s3t_resign_timed` (operator signs itself) about 60%. In the random set the difference is within the intervals.

## What the 0.3 conditions show

Statements about the model (`RESULTS_V3.md`, `LEADERBOARD_V3_DEV.md`; 60 development scenarios unless noted).

1. **The verifier's policy date decides safety.** When the verifier deprecates an algorithm later than its true break (margin < 0), the time-bound schemes accept forgeries too: `s3t_resign_timed`, `lta_per_record` and `ers_rfc4998` each had a false accept in 15 of 17 such scenarios and in none of 43 scenarios with margin >= 0 (Wilson 95% upper bound 8%). The mechanism: the adversary rewrites the stored year-0 record at the break, the honest operator then renews the rewritten record, and the late policy still counts that renewal as in time. With margin 0, the same renewal comes too late. This is a consequence of the rule, not a flaw found in a standard.
2. **An early (legal) deprecation date costs availability.** With margin +5 and advisory lead 2, genuine claims are rejected for years before the break, because the verifier gives up before the operator has renewed (`pre_frr` in the run files; the named scenario `legal-early+5`).
3. **A TSA outage hurts the TSA-based schemes only when it overlaps the renewal window.** In `outage-in-renewal` with lead +2, `lta_per_record` and `ers_rfc4998` reject all genuine claims after the break, `s3t_resign_timed` none. In the random set the mean difference for the TSA-based schemes (about 0.15) is inside the intervals; no fallback TSA is modelled.
4. **Renewal load separates the schemes.** With capacity 5 or 10 for 150 records (15 to 30 years of renewal work) the per-record schemes reject 95-100% of genuine claims in the window on average over the random set and `ers_rfc4998` 53% (in the named `heavy-load`, capacity 5, `ers_rfc4998` rejects none at lead >= +2).
5. **Cost at scale is arithmetic, not measurement.** With the PQClean builds used here, about 3.8 ms per signing operation and 2.4 operations per record, per-record renewal costs about 2.5 CPU-hours per million records, so signing CPU is not the bottleneck; throughput limits of the party that issues tokens are. `ers_rfc4998` cost depends on the number of chains, not records, and was not measured beyond 300 records.

## What the policy dates show

Statements about the model (`RESULTS_LEGAL.md`). The dates are guidance and roadmaps, not statutes; none of them is a retention rule for medical records. They are the milestones published as of December 2026 by these bodies (the table in `RESULTS_LEGAL.md` lists each one and the profile it maps to):

| jurisdiction | milestones used | ECDSA rejected from |
| --- | --- | --- |
| US NIST (IR 8547 final, 2026-10-27) | deprecated after 2030; disallowed after 2035 | 2031; 2036 |
| EU (coordinated roadmap) | high-risk uses by end of 2030; medium-risk by end of 2035 | 2031; 2036 |
| Germany BSI (TR-02102-1, 2026-01) | classical public-key methods not alone after end of 2031 | 2032 |
| Australia ASD (ISM) | cease traditional asymmetric cryptography by end of 2030 | 2031 |
| Canada Cyber Centre (ITSM.40.001) | high-priority systems by end of 2031; the rest by end of 2035 | 2032; 2036 |
| UK NCSC (timelines, 2025-03) | highest priority by 2031; everything by 2035 | 2031; 2035 |
| Japan NCO (interim report, 2025-11-20) | government systems by about 2035; earlier for long-lived sensitive information; roadmap due in fiscal 2026 | 2035 |

Reading rule: "by end of X" becomes rejection from X+1, "by X" or "about X" from X. The dates are for the migration of an organisation's systems, not for a verifier of archived records; using them as the year a verifier stops accepting ECDSA is this testbed's mapping, not something any of the bodies states. Two were looked at and not mapped: France ANSSI (it targets products: certification obligations from 2027, no purchase of products without post-quantum cryptography after 2030, hybrid signatures recommended beyond 2030) and the Japanese medical information system security guideline 6.0 (no post-quantum date was found in the text consulted). Hybrid signatures, which ANSSI recommends and ASD does not recommend but allows, are not modelled.

Four distinct dates result (2031, 2032, 2035, 2036), crossed with ten real break years and three advisory leads (150 scenarios with the control).

1. **A fixed date is safe only if the real break comes after it.** For `s3t_resign_timed`, `lta_per_record` and `ers_rfc4998`, no false accept appeared in the 32 scenarios where the policy date precedes the break (upper bound 11%), a false accept appeared in all 6 where the break came first, and none in the 2 where both fall in the same year. The date makes the verifier behave like the 0.3 margin: early is safe, late is not.
2. **The price of an early date is paid by whoever must migrate before it.** The operator is assumed to start one year before the date, with capacity for 100 records a year and 150 records. With the 2031 date and lead 0 or +2, `s3t_resign_timed` and `lta_per_record` reject 36% of genuine claims from that date on; `ers_rfc4998` rejects none. With lead +10 the per-record figure is 20%. The 2035 date (UK, Japan) gives 28% at lead 0.
3. **The dates differ little in cost**, because the cost comes from the renewal workload, not from the date.
4. **`s0_strict` rejects everything after its date**, and `s3_naive_resign` accepts forgeries in every scenario, as before.

These depend on two assumptions that are the author's: the operator starts one year before the date, and the throughput is fixed. The 2031 to 2049 grid of break years is not a forecast, so the share of "break before the date" scenarios is set by the grid.

See `WEAKNESSES.md` for the catalog of weaknesses (conditions, numbers, what to check in a real implementation).

## Limitations

* Hash breaks are modelled only for the record hash. Inner nodes of Merkle/reduced hash trees are not attacked.
* One adversary strategy per scheme (best effort with recovered keys, collisions and storage write). "No false accepts" means none found.
* Policy dates are guidance and roadmaps for key establishment and signatures in general, not rules for medical record retention or for evidence records under eIDAS, ETSI or Japanese law. The set uses one signature algorithm (ECDSA) and one operator behaviour.
* The BSI ERVerifyTool reads the evidence of `ers_rfc4998` and agrees with the scheme on the hash-tree verdict (8 of 8, plus 16 of 16 hand-built records and 18 of 18 files of its own test set), see *Conformance*. It cannot check certificate paths or revocation offline, and evidence containing post-quantum tokens cannot be given to it. The other schemes were not run through it.
* Fallback TSAs, key compromise of a single TSA only, certificate revocation, storage loss and bit rot are not modelled. Offline verification after a hospital closes and partial migration are planned, not implemented.
* The archive is small (150–300 records). Signing seconds are measured; projections to millions of records are arithmetic, not measurement.
* Speeds come from the PQClean builds in the `pqcrypto` wheel on a shared cloud CPU. ML-DSA signing was about 146 per second there, far below published optimized figures. Use `python -m palimpsest.primitives` on your own machine.
* The development set draws ECDSA breaks in years 6–20 and one attack per scenario at the earliest break; scenario priors are the author's choice, not a forecast.
* Implementation bugs and side channels of the cryptographic libraries are out of scope.
* No real medical records are used. Retention periods are encoded only in the packs of the confidentiality track; the integrity track's `verifier_margin` is a single number standing in for a legal or policy deprecation date and does not encode ETSI, eIDAS or national rules.
* Confidentiality track: one archive key pair per KEM for the whole horizon (no key rotation), no authenticated KEM, no forward secrecy in transit (transfers use the archive's static key), and the cost of an attack is not modelled. Packs' sensitivity periods are assumptions.

## Data card

All records are synthetic byte strings (`SYNTHETIC-RECORD|id|year|` plus seeded random bytes). Keys are generated at run time. No personal data, no secrets, no third-party datasets. Seeds are fixed; boolean outcomes are reproducible, while signature bytes and timings vary between runs.

## Versioning

`0.x` may change scenarios and metrics; results are tagged with the version and are only comparable within a version. Changes are listed in `CHANGELOG.md`.

## Citation

Archived on Zenodo. All versions: DOI [10.5281/zenodo.25158851](https://doi.org/10.5281/zenodo.25158851) (resolves to the latest); version 0.7.0: DOI [10.5281/zenodo.25165020](https://doi.org/10.5281/zenodo.25165020); version 0.6.1: DOI [10.5281/zenodo.25162970](https://doi.org/10.5281/zenodo.25162970); version 0.6.0: DOI [10.5281/zenodo.25158852](https://doi.org/10.5281/zenodo.25158852). See `CITATION.cff` (GitHub shows a "Cite this repository" button). Cite the version you used.

## License

Apache-2.0 (code). Results files are CC BY 4.0.
