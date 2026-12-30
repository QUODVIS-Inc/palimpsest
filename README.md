---
license: apache-2.0
pretty_name: Palimpsest
tags:
- post-quantum-cryptography
- long-term-preservation
- digital-signatures
- evidence-records
- harvest-now-decrypt-later
- benchmark
- simulation
- ai-agents
- tls
---

# Palimpsest — research preview

**A stress test for the post-quantum transition.** The cryptography protecting today's records and connections
may break while they still matter. Palimpsest runs archive schemes, agents (AI models or programs) that operate
an archive, and handshake configurations through every break year and every degraded network condition on a
grid, with real signatures, real encryption and real message sizes, and reports when each one stops being safe
and what it cost.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25158851.svg)](https://doi.org/10.5281/zenodo.25158851)

Source, issues and submissions: GitHub `https://github.com/QUODVIS-Inc/palimpsest`. The Hugging Face dataset
`quodvis/palimpsest` carries the same content, updated with each release. Detailed documentation:
[`docs/REFERENCE.md`](docs/REFERENCE.md).

> **Research preview.** Not for procurement, compliance or clinical decisions. Breaks are simulated (the year is
> a test condition, not a forecast), the networks are modelled, the adversary and the domain numbers are the
> maintainer's, and nothing here has been reviewed by a cryptographer or certified against a standard.

> **What this benchmark has been shown not to do.** An external review of 1.1.0 prompted three registered
> tests of its central claims. Two came out against it. A transparent per-record calculation, given the same
> inputs and no simulator, reproduces the confidentiality track's answer in 1,919 of 1,920 conditions; and
> always choosing the hybrid is provably dominant on exposure, so the agent leaderboard measures whether a
> model can state one constant rather than whether it can decide well. Both are set out, with the evidence,
> in [`docs/FINDINGS.md`](docs/FINDINGS.md). They are left at the front of the README on purpose: a
> benchmark that only publishes the results that flatter it is not measuring anything.

## Three tracks, one engine

Mosca's rule for post-quantum migration: if **X** (how long data must stay protected) plus **Y** (how long
migration takes) exceeds **Z** (time until the cryptography breaks), the data is at risk. Palimpsest runs that
question year by year, and asks the same kind of question of the network.

| Track | Question | Fails when | Real parts |
| --- | --- | --- | --- |
| **Integrity** | Can a third party still accept genuine records and reject forged or rewritten ones? | A forgery is accepted, or genuine records can no longer be verified | ECDSA P-256, ML-DSA-65, SLH-DSA, SHA-256, RFC 4998 evidence records, RFC 3161 tokens |
| **Confidentiality** | Does ciphertext recorded today ("harvest now, decrypt later") stay secret while the content is sensitive? | A record's plaintext is recovered while still sensitive, or the owner can no longer decrypt | X25519, ML-KEM-768 (FIPS 203), X-Wing, HKDF, AES-256-GCM |
| **Protocol** | Does a post-quantum handshake still complete over a degraded network, and stay post-quantum rather than falling back? | Handshakes need retransmission, take extra round trips, fail, or are downgraded | Measured key, ciphertext and signature sizes from the same implementations |

Every track is the same shape — conditions crossed on a grid, an outcome measured in each, a threshold as the
headline — and that shape lives in one module (`palimpsest/core.py`), so the design decisions that make the
results trustworthy are made once:

| Borrowed from | There | Here |
| --- | --- | --- |
| ImageNet-C | every corruption at every severity | every break year 2028-2056 × family × warning × capacity × adversary; every loss rate × round-trip time × MTU × peer |
| Federal Reserve stress tests | named scenarios, "not forecasts" | four or five supervisory scenarios per track |
| Mosca's inequality | X + Y > Z | headline **safe from**: the earliest *tested* break year such that no later tested year fails in any condition. Both stress grids step in two-year rungs, so untested years between rungs are not claims and nothing is extrapolated past the last rung; the simulator matches Mosca's closed form where one exists (94 tests) |
| Global Risk Institute survey | expert odds of a quantum computer | the only probability used anywhere, and only as a secondary number |
| CAGE Challenge (cyber defence) | blue agents against scripted red agents | agents operate the archive against four adversaries, one of which adapts to them |
| Variance-based sensitivity analysis | first-order Sobol indices | which factor decided the outcome, printed next to every table |
| Falsification testing (automated driving) | search for conditions where a system fails | per-entry search beyond the grid for the condition of highest **regret** against the best reference |
| PQC readiness assessments | mean time to crypto-swap | years from learning of a break to the last record moved |

## What it does not measure

* **Whether ML-KEM, ML-DSA or any algorithm is actually secure.** Published estimates are recorded with their
  cost models in [`ESTIMATES.md`](ESTIMATES.md) and are never converted into a break year, a probability or a
  default — a test enforces that. What the literature decides here is which break families are worth running.
* **Resistance to side-channel or fault-injection attacks.** Those need physical measurement on a device.
  [`IMPLEMENTATIONS.md`](IMPLEMENTATIONS.md) covers only what can be checked by calling a library: known
  answers, malformed input, implicit rejection, authenticated encryption.
* **Attacks.** There is no attack leaderboard and no attack submissions; Palimpsest evaluates defences.
* Library speed, CBOM coverage of an organisation's code, or what a particular real network stack does.

## Results at a glance (1.0.0)

Full tables: [`STRESS.md`](STRESS.md), [`STRESS_INTEGRITY.md`](STRESS_INTEGRITY.md),
[`STRESS_PROTOCOL.md`](STRESS_PROTOCOL.md), [`WORST_CASE.md`](WORST_CASE.md),
[`LEADERBOARD_AGENTS.md`](LEADERBOARD_AGENTS.md), [`IMPLEMENTATIONS.md`](IMPLEMENTATIONS.md).

**Confidentiality, corporate books (`ledger-jp`, content sensitive for 10 years).** Safe from = earliest break
year from which no record is exposed in any condition, per adversary.

| Scheme | Quantum computer breaks X25519 | and 25% of transfers fall back to X25519 | Flaw breaks ML-KEM-768 |
| --- | --- | --- | --- |
| Hybrid X25519 + ML-KEM from the start (`c3_xwing_combiner`) | any year | 2050 | any year |
| ML-KEM-768 alone (`c2_mlkem`) | any year | 2050 | 2050 |
| X25519, move new records in 2031 per NIST IR 8547 (`c4_policy_migrate`) | 2040 (= 2030 + 10) | 2050 | any year |
| X25519 only (`c0_x25519`) | 2050 (= last record 2040 + 10) | 2050 | any year |

Re-wrapping stored data cannot protect copies already recorded in transit, so only what was encrypted before the
break matters: the numbers are Mosca's X + Y. **A peer without post-quantum support undoes the hybrid.** The
tables give every sensitivity period from 1 to 100 years, and a harm measure that needs no cut-off at all.

**Integrity.** The schemes that bind every renewal to a trusted time accept no forgery in any of the 540
conditions; whether they keep genuine records depends almost entirely on the warning (73-99% of the variance).
Warned five years ahead they keep 100% / 95% / 79%; learning of the break when it happens or later, about 0%.

**Protocol.** Handshake sizes are measured, not assumed: a full post-quantum handshake is 18 KB in 35 packets
against 2.4 KB in 6, and needs three extra round trips because the server's flight does not fit in the initial
congestion window. A lost packet costs about a second whatever the link (the retransmission timer has a
one-second floor), so the cost shows up as *how often a handshake gets through with no retransmission at all*:
at 3% loss, 88% for classical against 52% for full post-quantum and 26% with a hash-based certificate
signature. Suppressing the certificate chain recovers nearly all of it. These are the figures in
`STRESS_PROTOCOL.md`, which is the table of record; the prose here is checked against it in CI.

**What decides the outcome**: confidentiality, the scenario (break year and which algorithm, about 50%) against
the scheme itself (4%); integrity, the warning lead (73-99%); protocol, whether the peer supports post-quantum
at all, more than any network condition.

**Beyond the grid** ([`WORST_CASE.md`](WORST_CASE.md)): a search over a wider threat model found, for every
reference scheme except the hybrid, a condition in which it does worse than some other scheme. For the hybrid it
found none, in any pack. This is evidence, not a proof.

**Agents.** Three open-weight models were run locally on two CPU cores, with no API access, on the supervisory
scenarios of every pack (450 decisions each). Mean exposed share, lower is better: `hybrid-from-start` baseline
0.19, **Qwen2.5-1.5B 0.22**, `follow-policy` 0.30, `react-on-warning` 0.47, **SmolLM2-1.7B 0.68**, do-nothing
baseline 0.70, **Qwen2.5-0.5B 0.71**. Size is not the whole story and compliance is not judgement: the 0.5B
model emits 156 actions the harness rejects, and SmolLM2 at 1.7B emits none that it rejects and still picks plain
X25519 — the option a quantum computer breaks — in 391 of 450 decisions. Rerunning the 0.5B with decoding
**constrained to the action schema** (`--llm-format schema`) removed every invalid action and moved its score
not at all (0.71 either way): forced to choose, it chose X25519 in 429 of 450 decisions, which is what the
fallback had been choosing for it. The methodological fix confirmed the earlier reading rather than overturning
it — worth stating because it could have gone the other way. The largest model tried here is about 2B, because a 3.8B model needed two minutes per decision on
two cores; larger models are what external submissions are for.

## Quick start

Times below are for two CPU cores, which is what the maintainer has; they divide roughly by the number of
cores you give them. Add `--quick` to either stress command for a coarser grid that finishes in a couple of
minutes — for a first look only, since the published numbers use the full grid.

```bash
pip install -e ".[test]"
python -m pytest -q                                    # all tests, about 90 seconds
python -m palimpsest.stress [--quick]                  # confidentiality stress sets -> STRESS.md (20 min, or 90 s)
python -m palimpsest.stress_integrity [--quick]        # integrity stress sets -> STRESS_INTEGRITY.md (40 min, or 2 min)
python -m palimpsest.protocol                          # protocol stress sets -> STRESS_PROTOCOL.md (seconds)
python -m palimpsest.implcheck                         # implementation checks -> IMPLEMENTATIONS.md
python scripts/worst_case.py                           # search beyond the grids -> WORST_CASE.md (about 20 min)
bash scripts/reproduce.sh [--quick]                    # everything above, then record provenance
# evaluate your own entry and get a report card (scores, placement, diagnosis, suggestions, limits)
python -m palimpsest.evaluate scheme  --track confidentiality --plugin examples.conf_submission:MlKemThenHybrid --stress --search 80
python -m palimpsest.evaluate agent   --agent llm --llm-model <model> --llm-base-url http://127.0.0.1:8080/v1 --pack ledger-jp --llm-format schema
python -m palimpsest.evaluate config  --track protocol --plugin examples.protocol_submission:ShortChain
```

## What to submit

| Kind | Track | What it is | Interface | Leaderboard |
| --- | --- | --- | --- | --- |
| **scheme** | integrity | Code that is the archive's behaviour: sign, renew, verify | `palimpsest.api` | `STRESS_INTEGRITY.md` |
| **scheme** | confidentiality | Code that is the archive's behaviour: wrap, re-wrap | `palimpsest.conf.ConfScheme` | `STRESS.md` |
| **agent** | confidentiality | A decision maker operating an archive year by year (an AI model, a rule engine) | `act(observation) -> action` | `LEADERBOARD_AGENTS.md` |
| **config** | protocol | A handshake configuration, and what it does with a peer that cannot do post-quantum | `palimpsest.protocol.HandshakeConfig` | `STRESS_PROTOCOL.md` |

Kinds never share a leaderboard, and the registry (`palimpsest/tracks.py`) is what this table is generated from.
If an AI model writes the code, submit the code as a scheme. Every evaluation writes `REPORT.md` and
`report.json`: scores with intervals, placement with paired tests, diagnosis tied to `WEAKNESSES.md`,
suggestions, the evidence scenarios and the limits. To submit, open the matching issue form on GitHub
(`CONTRIBUTING.md`).

## Files

| File | Contents |
| --- | --- |
| `STRESS.md`, `STRESS_INTEGRITY.md`, `STRESS_PROTOCOL.md` | Main results, one per track |
| `WORST_CASE.md` | Worst condition found for each entry beyond the grids |
| `IMPLEMENTATIONS.md`, `ESTIMATES.md` | Implementation checks; published security estimates and what is done with them |
| `LEADERBOARD_AGENTS.md`, `leaderboard/` | Agent entries with reports and full decision logs; summaries as JSON |
| `WEAKNESSES.md` | Eight failure patterns (W1-W8) with conditions and what helps |
| `QUALITY.md`, `docs/legacy/SENSITIVITY.md` | Self-audit, mutation testing, sensitivity and power |
| `docs/legacy/` | Results from versions 0.3-0.6, when break years came from the maintainer's priors; kept for continuity, superseded by the stress sets |
| `docs/REFERENCE.md` | Model, schemes, sets, metrics, conformance, related work |
| `palimpsest/core.py`, `palimpsest/tracks.py` | The shared engine, and the registry of what can be submitted |

## Limitations

* Breaks are simulated; adversaries follow fixed rules (four in the confidentiality track, one of which adapts);
  "no failure" means none was found under those rules.
* The protocol track's sizes are measured but its network is a model: independent loss, one bottleneck, no
  middlebox, no QUIC, no resumption. Measure a real stack on a testbed before any deployment conclusion.
* The grids, the bounds of the search, the adversary catalogue and the packs' traffic numbers are the
  maintainer's choices. Sensitivity periods no longer have to be: results are given for every period from 1 to
  100 years and as a decaying-value harm measure.
* All reference entries, the adversaries and the verifier were written by one person; no external review yet.
* More in `docs/REFERENCE.md#limitations`.

## Citation

Archived on Zenodo. All versions: DOI [10.5281/zenodo.25158851](https://doi.org/10.5281/zenodo.25158851) (resolves to the latest); version 1.1.0: DOI [10.5281/zenodo.25198723](https://doi.org/10.5281/zenodo.25198723); version 1.0.0: DOI [10.5281/zenodo.25187282](https://doi.org/10.5281/zenodo.25187282); version 0.9.0: DOI [10.5281/zenodo.25186017](https://doi.org/10.5281/zenodo.25186017); version 0.8.0: DOI [10.5281/zenodo.25167047](https://doi.org/10.5281/zenodo.25167047); version 0.7.0: DOI [10.5281/zenodo.25165020](https://doi.org/10.5281/zenodo.25165020); version 0.6.1: DOI [10.5281/zenodo.25162970](https://doi.org/10.5281/zenodo.25162970); version 0.6.0: DOI [10.5281/zenodo.25158852](https://doi.org/10.5281/zenodo.25158852). See `CITATION.cff` (GitHub shows a "Cite this repository" button). Cite the version you used.

## License

Apache-2.0 (code). Results files are CC BY 4.0.


## ERS renewal granularity: real-corpus research extension (2026-12-31)

The [ERS renewal corpus evaluation](research/ers-renewal-20261231/README.md) adds an executable RFC 4998 Bouncy Castle comparator, a custom Merkle/RFC 3161 control, verified real-file closure traces from 6,541 file instances, and separate scheduling-model baselines. See the [results and limitations](research/ers-renewal-20261231/REPORT.md) and [reproducibility archive](research/ers-renewal-20261231/reproducibility.zip). This is an experimental evaluation, not a standards certification or a claim of production post-quantum security.
