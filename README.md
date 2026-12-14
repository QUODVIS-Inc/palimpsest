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
---

# Palimpsest — v0.9.0 (research preview)

**A stress test for long-term archives facing the post-quantum transition.** Records must stay authentic and
secret for years or decades; the cryptography protecting them may break before that. Palimpsest runs archive
schemes, and agents (AI models or programs) that operate an archive, through every break year on a grid, with
real signatures and real encryption, and reports when each one stops being safe and what it cost.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25158851.svg)](https://doi.org/10.5281/zenodo.25158851)

Source, issues and submissions: GitHub `https://github.com/QUODVIS-Inc/palimpsest`. The Hugging Face dataset
`quodvis/palimpsest` carries the same content, updated with each release. Detailed documentation:
[`docs/REFERENCE.md`](docs/REFERENCE.md).

> **Research preview.** Not for procurement, compliance or clinical decisions. Breaks are simulated (the year is
> a test condition, not a forecast), the adversary and the domain numbers are the maintainer's, and nothing here
> has been reviewed by a cryptographer or certified against a standard.

## What it measures

Mosca's rule for post-quantum migration: if **X** (how long data must stay protected) plus **Y** (how long
migration takes) exceeds **Z** (time until the cryptography breaks), the data is at risk. Palimpsest runs that
question year by year, for two kinds of protection:

| Track | Question | Fails when | Real cryptography |
| --- | --- | --- | --- |
| **Integrity** | Can a third party still accept genuine records and reject forged or rewritten ones? | A forgery is accepted, or genuine records can no longer be verified | ECDSA P-256, ML-DSA-65, SLH-DSA, SHA-256, SHA3-512, RFC 4998 evidence records, RFC 3161 tokens |
| **Confidentiality** | Does ciphertext recorded today ("harvest now, decrypt later") stay secret while the content is sensitive? | A record's plaintext is recovered while still sensitive, or the owner can no longer decrypt | X25519, ML-KEM-768 (FIPS 203), X-Wing, HKDF, AES-256-GCM |

**Nothing assumes when a break happens.** Both tracks are reported on stress sets built the way established
evaluations handle the same problem:

| Borrowed from | There | Here |
| --- | --- | --- |
| ImageNet-C | every corruption at every severity | every break year 2028-2056 × break family × warning lead × capacity × adversary (1080 scenarios per confidentiality pack, 540 for integrity) |
| Federal Reserve stress tests | named scenarios, "not forecasts" | four supervisory scenarios per track (baseline, adverse, severely adverse, post-quantum flaw) |
| Mosca's inequality | X + Y > Z | headline **safe from**: earliest break year with no failure in any condition; the simulator equals Mosca's closed form where one exists (94 tests) |
| Global Risk Institute survey | expert odds of a quantum computer | the only probability used, as a secondary number (published fit) |
| CAGE Challenge (cyber defence) | blue agents against scripted red agents | agents operate the archive against scripted adversaries; scripted baseline agents |
| PQC readiness assessments | mean time to crypto-swap | time from learning of a break to the last record moved |
| Variance-based sensitivity analysis | first-order Sobol indices | which factor decides the outcome (break year? warning? the entry itself?) |
| Falsification testing (automated driving) | search for conditions where a system fails | per-entry search beyond the grid for the condition of highest **regret** against the best reference ([`WORST_CASE.md`](WORST_CASE.md)) |

Not measured: whether ML-KEM or ML-DSA themselves are secure, library speed, how much of an organisation's code
hard-codes cryptography (CBOM coverage), or how networks handle larger handshakes.

## Results at a glance (0.9.0)

Full tables: [`STRESS.md`](STRESS.md) (confidentiality), [`STRESS_INTEGRITY.md`](STRESS_INTEGRITY.md)
(integrity), [`WORST_CASE.md`](WORST_CASE.md) (search beyond the grids),
[`LEADERBOARD_AGENTS.md`](LEADERBOARD_AGENTS.md) (agents).

**Confidentiality, corporate books (`ledger-jp`, content sensitive for 10 years).** Safe from = earliest break
year from which no record is exposed in any condition, per adversary.

| Scheme | Quantum computer breaks X25519 | and 25% of transfers fall back to X25519 | Flaw breaks ML-KEM-768 |
| --- | --- | --- | --- |
| Hybrid X25519 + ML-KEM from the start (`c3_xwing_combiner`) | any year | 2050 | any year |
| ML-KEM-768 alone (`c2_mlkem`) | any year | 2050 | 2050 |
| X25519, move new records in 2031 per NIST IR 8547 (`c4_policy_migrate`) | 2040 (= 2030 + 10) | 2050 | any year |
| X25519 only (`c0_x25519`) | 2050 (= last record 2040 + 10) | 2050 | any year |

Re-wrapping stored data cannot protect copies already recorded in transit, so only what was encrypted before the
break matters: the numbers are Mosca's X + Y. **A peer without post-quantum support undoes the hybrid**: if the
transfer itself falls back to X25519, the archive's own choice no longer protects the copy the adversary took.
An adversary who times its backup copies with insider knowledge of the archive changes no "safe from" year here,
because transit copies dominate. The tables in `STRESS.md` give every sensitivity period from 1 to 100 years, and
a harm measure that needs no cut-off at all. For medical records (sensitive for 100 years) every scheme is
exposed for some break year in the grid.

**What decides the outcome** (share of variance explained by each factor alone): the break year and which
algorithm breaks, about 50% together; the scheme itself 4%; the warning lead and the re-wrap capacity about 0%.
In the integrity track it is the reverse: the warning lead explains 73-99% of whether genuine records survive.

**Beyond the grid** ([`WORST_CASE.md`](WORST_CASE.md)): a search over a wider threat model found, for every other
reference scheme, a condition in which it does worse than some other scheme (regret 0.33 to 1.00). For the hybrid
it found none, in any pack. In the integrity track the same holds for `s3t_resign_timed`. This is evidence, not
a proof.

**Integrity.** The schemes that bind every renewal to a trusted time (`ers_rfc4998`, `s3t_resign_timed`,
`lta_per_record`) accept no forgery in any of the 540 conditions. Whether they keep genuine records depends on the
warning: warned 5 years ahead they keep 100% / 95% / 79%; learning of the break when it happens or later, about 0%.
Re-signing without binding to time (`s3_naive_resign`) keeps records but accepts forgeries in every quantum-break
condition. The trade-off between "never fooled" and "still verifiable" is set by how early the operator hears.

**Agents.** The first AI model evaluated (Qwen2.5-1.5B-Instruct, local, no API) chose the hybrid in 95% of
decisions and is not distinguishable from always choosing the hybrid on the development subsets; in the fixed ML-KEM-flaw stress scenario it exposed 10-19% of records where every scripted baseline exposed none, because it sometimes chose ML-KEM-768 alone.

## Quick start

```bash
pip install -e ".[test]"
python -m pytest -q                                    # all tests, about 2 minutes
python -m palimpsest.stress                            # confidentiality stress sets -> STRESS.md (about 50 min on 2 cores)
python -m palimpsest.stress_integrity                  # integrity stress sets -> STRESS_INTEGRITY.md (about 40 min)
python scripts/worst_case.py                           # search beyond the grids -> WORST_CASE.md (about 20 min)
# evaluate your own entry and get a report card (scores, placement, diagnosis, suggestions, limits)
python -m palimpsest.evaluate scheme --track confidentiality --plugin examples.conf_submission:MlKemThenHybrid --stress --search 80
python -m palimpsest.evaluate agent --agent llm --llm-model <model> --llm-base-url http://127.0.0.1:8080/v1 --pack ledger-jp
```

More commands (development sets, conformance checks against OpenSSL and the BSI ERVerifyTool, self-audit):
[`docs/REFERENCE.md`](docs/REFERENCE.md#quick-start).

## What to submit: a scheme or an agent

| | **Scheme** | **Agent** |
| --- | --- | --- |
| What it is | Code that *is* the archive's behaviour (sign, renew, wrap, verify) | A decision maker that *operates* an archive year by year |
| Typical submitter | Protocol designer, preservation-service vendor | AI model (any OpenAI-compatible endpoint, local or hosted), rule engine |
| Interface | `palimpsest.api` (integrity), `palimpsest.conf.ConfScheme` (confidentiality) | `act(observation) -> action` (`palimpsest/agents.py`) |
| Command | `python -m palimpsest.evaluate scheme ...` | `python -m palimpsest.evaluate agent ...` |
| Leaderboard | `STRESS.md`, `STRESS_INTEGRITY.md` | `LEADERBOARD_AGENTS.md` |

If an AI model writes the code, submit the code as a scheme. Every evaluation writes `REPORT.md` and
`report.json`: scores with intervals, placement with paired tests, diagnosis tied to `WEAKNESSES.md`,
suggestions, the evidence scenarios and the limits. To submit, open the matching issue form on GitHub
(`CONTRIBUTING.md`).

## Files

| File | Contents |
| --- | --- |
| `STRESS.md`, `STRESS_INTEGRITY.md` | Main results (stress sets, no break-year prior) |
| `WORST_CASE.md` | Worst condition found for each entry beyond the grids |
| `LEADERBOARD_AGENTS.md`, `leaderboard/` | Agent entries with reports and full decision logs; stress summaries as JSON |
| `WEAKNESSES.md` | Eight failure patterns (W1-W8) with conditions and what helps |
| `QUALITY.md`, `SENSITIVITY.md` | Self-audit, mutation testing, sensitivity and power |
| `RESULTS*.md`, `LEADERBOARD*.md` | Earlier development and held-out sets (break years drawn from the maintainer's priors; kept for comparison) |
| `docs/REFERENCE.md` | Model, schemes, sets, metrics, conformance, related work |
| `CHANGELOG.md`, `CITATION.cff`, `CONTRIBUTING.md` | History, citation, how to contribute |

## Limitations

* Breaks are simulated; the adversary follows fixed rules (one strategy per scenario); "no failure" means none
  was found under those rules.
* Domain numbers (how much traffic is recorded) and the grid are the maintainer's choices; legal retention
  periods are cited where they exist (`palimpsest/packs.py`). Since 0.9.0 the sensitivity period no longer has to
  be chosen: results are given for every period from 1 to 100 years and as a decaying-value harm measure.
* The search beyond the grid is bounded by a threat model that is itself the maintainer's, and finding nothing
  worse is evidence, not proof.
* All reference schemes, the adversary and the verifier were written by one person; no external review yet.
* The confidentiality model has one archive key pair per KEM and no forward secrecy in transit; the integrity
  model attacks the record hash, not inner hash-tree nodes. More in `docs/REFERENCE.md#limitations`.

## Citation

Archived on Zenodo. All versions: DOI [10.5281/zenodo.25158851](https://doi.org/10.5281/zenodo.25158851) (resolves to the latest); version 0.9.0: DOI [10.5281/zenodo.25186017](https://doi.org/10.5281/zenodo.25186017); version 0.8.0: DOI [10.5281/zenodo.25167047](https://doi.org/10.5281/zenodo.25167047); version 0.7.0: DOI [10.5281/zenodo.25165020](https://doi.org/10.5281/zenodo.25165020); version 0.6.1: DOI [10.5281/zenodo.25162970](https://doi.org/10.5281/zenodo.25162970); version 0.6.0: DOI [10.5281/zenodo.25158852](https://doi.org/10.5281/zenodo.25158852). See `CITATION.cff` (GitHub shows a "Cite this repository" button). Cite the version you used.

## License

Apache-2.0 (code). Results files are CC BY 4.0.
