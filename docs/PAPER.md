# Palimpsest: a stress test for the post-quantum transition

> **Superseded in part.** The registered tests in `docs/FINDINGS.md` contradict two of the
> claims this report makes for the benchmark. Read that document first; this one has not been rewritten
> around it, and the sections it affects are marked where they occur.

Sayoko Akiike (QUODVIS) · version 1.0.0 · DOI [10.5281/zenodo.25158851](https://doi.org/10.5281/zenodo.25158851)

> **Research preview.** Every result below comes from a simulation whose break years are test conditions, not
> forecasts. Nothing here has been reviewed by a cryptographer or certified against a standard, and none of it
> should be used for procurement, compliance or clinical decisions.

## Abstract

Organisations are being told to migrate to post-quantum cryptography, and they have to choose how: which
algorithms, hybrid or not, how fast, and what to do about data already written down. The advice available to
them is either qualitative (migrate early, use hybrids) or rests on a guess about when today's cryptography
breaks. Palimpsest replaces the guess with a stress test. It runs archive schemes, decision-making agents and
handshake configurations through *every* break year on a grid, with real signatures, real encryption and real
message sizes, and reports the earliest break year from which each one is safe in every condition. The design
borrows its shape from evaluations that face the same problem elsewhere: ImageNet-C (every corruption at every
severity), the Federal Reserve's supervisory scenarios (named, published, explicitly not forecasts),
variance-based sensitivity analysis (which factor decided the outcome) and falsification testing (search for the
condition where a system does worst). Three findings illustrate what the method buys: a peer without
post-quantum support defeats even a hybrid archive, because the transfer itself falls back; in the integrity
track the warning lead explains 73-99% of whether genuine records survive, while the scheme explains almost
none; and a full post-quantum TLS handshake is 18,117 bytes in 35 packets against 2,412 in 6, which costs three
extra round trips and halves the share of handshakes that get through without a retransmission at 3% loss.

## 1. The problem

A record has two jobs that outlive the cryptography protecting it. It has to stay *verifiable*: years later, a
third party must accept the genuine record and reject a forged or altered one. And it has to stay *secret*: an
adversary who recorded the ciphertext today must not be able to read it while the content still matters. Both
jobs are usually delegated to algorithms — ECDSA, X25519, RSA — that a cryptographically relevant quantum
computer would break outright, and to newer ones — ML-KEM, ML-DSA — whose published security margins are
estimates under cost models that disagree with each other.

Mosca's rule states the shape of the problem: if **X** (how long the data must stay protected) plus **Y** (how
long migration takes) exceeds **Z** (time until the cryptography breaks), the data is already at risk. The rule
is widely cited in post-quantum migration guidance. It is also, as stated, unusable as an evaluation: Z is
unknown, X varies by data type, and Y depends on the scheme and on how much warning the operator gets.

## 2. Why a benchmark, and the trap it has to avoid

The obvious way to build this evaluation is to pick a Z — "assume ML-KEM breaks in 2040" — and compare schemes
under it. Versions 0.3 to 0.6 of this work did exactly that, with break years drawn from the author's own
probabilities. The results were reproducible and worthless to anyone who disagreed with the prior, which is
everyone, because nobody knows. Worse, the prior was invisible: a reader saw a ranking, not an assumption.

Three established evaluations face the same problem and solve it the same way: by running every condition
instead of the likely one.

* **ImageNet-C** benchmarks image classifiers against 15 corruption types at 5 severities each, and averages
  over severities rather than predicting which severity a deployment will see.
* **The Federal Reserve's stress tests** publish fixed baseline and severely adverse scenarios and state in the
  release that the scenarios *are not forecasts*. Their value is that every bank is measured against the same
  named hypotheticals.
* **Falsification testing** in automated driving searches for the conditions under which a system fails, instead
  of sampling conditions it expects.

Palimpsest adopts all three (section 3) and keeps exactly one probability anywhere in the system, imported from
outside and reported only as a secondary number: a published Weibull fit to the Global Risk Institute's expert
survey of when a cryptographically relevant quantum computer might exist. For a cryptanalytic break of ML-KEM no
such survey exists, so that family is never weighted at all — it is simply run at every year.

## 3. Design

Every track has the same shape, implemented once in `palimpsest/core.py` with no knowledge of cryptography:

**Conditions on a grid.** A track declares its factors; the engine crosses them exhaustively. The
confidentiality track crosses break family × break year (2028-2056, every second year) × warning lead × re-wrap
capacity × adversary: 1,080 conditions per scenario pack. The integrity track crosses break family × break year
× warning lead × renewal capacity × timestamp-authority lag: 540. The protocol track crosses packet loss ×
round-trip time × MTU × whether the peer supports post-quantum, 300 attempts each: 1,036 cells.

**A threshold as the headline, not an average.** *Safe from* is the earliest break year from which an entry
fails in *no* condition of the grid — the worst case over everything else. It is Mosca's inequality read for Z:
the smallest Z at which X + Y > Z stops holding. Averages are reported too, but the headline is a guarantee over
the grid rather than a summary of it.

**Named scenarios that are not forecasts.** Each track has four or five fixed supervisory scenarios (baseline,
adverse, severely adverse, a post-quantum flaw, a fallback), anchored to published numbers where any exist and
labelled as hypotheticals where they do not.

**Variance shares.** Next to every table, the first-order Sobol index of each factor: how much of the variation
in the outcome that factor explains on its own. This is what distinguishes "the scheme matters" from "the
scenario matters", and the answer is often the latter.

**Regret, not failure, beyond the grid.** For each entry, a search (random sampling then hill climbing) over a
wider bounded threat model looks for the condition of greatest *regret*: how much worse the entry does than the
best reference entry *in that same condition*. Regret rather than raw failure is essential — a condition harsh
enough to defeat everything is not a weakness of one entry, and would otherwise be reported as one.

**Intervals and paired tests.** Scores carry 95% intervals (Wilson for proportions, bootstrap for means) and
comparisons use an exact paired sign test, so that "better" is only claimed when the scenarios say so.

## 4. The three tracks

| Track | Question | Counts as failure | Real cryptography |
| --- | --- | --- | --- |
| Integrity | Does a third party still accept genuine records and reject forged ones? | A forgery is accepted; or genuine records can no longer be verified | ECDSA P-256, ML-DSA-65, SLH-DSA, SHA-256, SHA3-512, RFC 4998 evidence records, RFC 3161 timestamps |
| Confidentiality | Does ciphertext recorded today stay secret while the content is sensitive? | A plaintext is recovered while still sensitive; or the owner can no longer decrypt | X25519, ML-KEM-768 (FIPS 203), X-Wing, HKDF, AES-256-GCM |
| Protocol | Does a post-quantum handshake complete over a degraded network, and stay post-quantum? | Retransmission, extra round trips, failure, or a downgrade | Measured key, ciphertext and signature sizes from the same implementations |

Nothing is mocked where it can be real. Records are signed and encrypted with library implementations;
forgeries are produced by giving the adversary the broken algorithm's capability at the scenario's break year
and letting it actually forge. The protocol track measures every key, ciphertext and signature from the same
implementations and models only the network.

**The sensitivity period is no longer a choice.** Every run records the first year each record's plaintext is
recovered, so exposure is reported for X = 1, 2, 5, 10, 20, 50 and 100 years simultaneously, and as a harm
measure with no cut-off at all: the value remaining when the plaintext is recovered, under value half-lives of
2, 10 and 50 years. A reader applies their own X.

**Four adversaries, worst case taken.** *Standard* records the pack's share of transfers and copies the archive
at spaced intervals; *strong* records every transfer and copies every year; *adaptive* times its copies using
knowledge of the entry's own state, choosing the years when most records are protected by a single algorithm;
*downgrade* models a peer without post-quantum support, so a quarter of transfers fall back to X25519.

## 5. What can be submitted

| Kind | Track | What it is | Leaderboard |
| --- | --- | --- | --- |
| scheme | integrity, confidentiality | Code that *is* the archive's behaviour | `STRESS_INTEGRITY.md`, `STRESS.md` |
| agent | confidentiality | A decision maker that *operates* an archive year by year: an AI model, a rule engine | `LEADERBOARD_AGENTS.md` |
| config | protocol | A handshake configuration, and what it does with a peer that cannot do post-quantum | `STRESS_PROTOCOL.md` |

Kinds never share a leaderboard. An agent sees, each year, only what an operator would know: announced
advisories, the policy date, the archive's contents by algorithm, its re-wrap capacity and its own previous
action. Break years are hidden until announced, and a test checks it. Scripted baseline agents reproduce the
reference schemes exactly, so an agent's rank can be read against the scheme leaderboard without the two being
mixed. Every evaluation returns a report card: scores with intervals, placement with paired tests, a diagnosis
mapped to a weakness catalogue with the scenarios that evidence it, suggestions, and limits.

## 6. Validation

A benchmark's own correctness is the first thing a reader should doubt. What has been done about it:

* **An oracle.** In configurations where Mosca's inequality has a closed form (every transfer recorded, no
  backups), the simulator's exposure is compared with the formula: 94 cases, exact agreement, including that
  some record is exposed *exactly* when X + Y > Z.
* **Mutation testing.** Eight deliberately broken schemes (no deprecation check, no time binding, and so on);
  the metrics detect 8 of 8.
* **The checks catch a broken implementation.** The implementation checks were run against a KEM that accepts
  anything: caught on five of eight checks, the three it passes being the ones a consistent-but-insecure
  implementation should pass.
* **Cross-implementation agreement.** Outcomes are identical across three ML-KEM implementations (420 cells)
  and two ML-DSA implementations (360 cells).
* **External conformance.** Timestamp verification agrees with OpenSSL `ts -verify` in 32 of 32 cases; the
  X-Wing draft's test vectors pass 3 of 3.
* **Independent data-quality tools.** Great Expectations and Cleanlab were run over the scenario sets and
  results; statistical power and rank stability were measured with SciPy.
* **A generator flaw found by that audit** and fixed: X25519 originally broke in every scenario, which made the
  hybrid and ML-KEM-alone identical by construction.

## 7. Results

### 7.1 Confidentiality

Corporate books (`ledger-jp`, content sensitive for 10 years), *safe from* per adversary:

| Scheme | standard / strong / adaptive | downgrade |
| --- | --- | --- |
| Hybrid X25519 + ML-KEM from the start | any year | 2050 |
| ML-KEM-768 alone | any year | 2050 |
| X25519, new records moved in 2031 (NIST IR 8547) | 2040 | 2050 |
| X25519 only | 2050 | 2050 |

The numbers are Mosca's arithmetic made visible: 2040 is 2030 (the last year a record is written under X25519)
plus the 10-year sensitivity period; 2050 is 2040 plus 10. Re-wrapping stored data cannot help, because the
copies the adversary holds were taken in transit and keep their original wrapping.

Three results are worth stating plainly.

**A peer without post-quantum support undoes the hybrid.** Under the downgrade adversary every scheme collapses
to the same threshold, including the hybrid: if the transfer itself fell back to X25519, what the archive chose
is irrelevant to the copy the adversary took. This is the clearest link between the confidentiality and protocol
tracks, and it argues against treating a fallback as a free compatibility measure.

**An adaptive adversary changes no threshold here, and that is informative too.** Timing backup theft with
inside knowledge of the archive does not move any *safe from* year, because transit copies dominate; it does
raise mean exposure. A benchmark that only modelled backup theft would have mis-ranked these schemes.

**The scenario matters more than the scheme.** Variance shares over the whole grid: break year 30%, break family
21%, the scheme itself 4%, warning lead and capacity about 0%. Choosing a scheme matters, but under this threat
model it matters less than which algorithm breaks and when — which is precisely what nobody knows, and precisely
why the headline is a worst case rather than an expectation.

### 7.2 Integrity

| Scheme | Safe from | Forgeries accepted (grid) | Genuine kept, warned 5 years | ... at the break or later |
| --- | --- | --- | --- | --- |
| `ers_rfc4998` (RFC 4998 evidence records) | any year | 0% | 100% | ~0% |
| `s3t_resign_timed` | any year | 0% | 95% | ~0% |
| `lta_per_record` | any year | 0% | 79% | ~0% |
| `s0_strict` | any year | 0% | 0% | 0% |
| `s3_naive_resign` | none | 100% | 100% | 93% |
| `s0_lenient` | none | 100% | 100% | 100% |

Binding every renewal to a trusted time is what separates the first group from the last: those schemes accept no
forgery in any of the 540 conditions. The cost side is the finding. Whether they keep genuine records verifiable
is decided almost entirely by the warning: the advisory lead explains 73-99% of the variance, and with no
warning these schemes keep almost nothing, because records signed under the broken algorithm can no longer be
distinguished from forgeries. `s0_strict` is the degenerate case that makes the trade-off explicit: it is never
fooled, and never verifies anything.

### 7.3 Protocol

Sizes are measured, not assumed. A full post-quantum handshake is **18,117 bytes in 35 packets** against 2,412
bytes in 6 for the classical one, and 43,755 bytes in 83 packets with an SLH-DSA certificate signature.

| Config | Packets | No retransmission at 3% loss | Extra round trips |
| --- | --- | --- | --- |
| classical | 6 | 88% | 0 |
| full post-quantum, certificate suppressed | 7 | 83% | 0 |
| hybrid key exchange, classical certificates | 10 | 81% | 0 |
| full post-quantum | 35 | 52% | 3 |
| full post-quantum, SLH-DSA leaf | 83 | 25% | 7 |

The right metric is not the success rate: TCP retransmits, so almost everything eventually connects. It is
whether a handshake gets through *without* a retransmission, because the retransmission timer has a one-second
floor (RFC 6298) and a lost packet therefore costs about a second whatever the link. The certificate chain, not
the key exchange, is what makes a post-quantum handshake large: suppressing it recovers nearly all the loss
tolerance. Three extra round trips come from the server's flight exceeding the initial congestion window of ten
packets (RFC 6928). And across the grid, whether the peer supports post-quantum at all explains more of the
variance than any network condition.

### 7.4 Beyond the grid

Searching a wider threat model for the condition of greatest regret found, for every reference confidentiality
scheme except the hybrid, a condition in which it does worse than some other scheme (regret 0.33 to 1.00 across
three packs). For the hybrid it found none, in any pack. In the integrity track the same holds for
`s3t_resign_timed`. This is evidence of robustness, not a proof of it: the search is bounded by a threat model
that is itself a choice.

### 7.5 Agents

The agent track asks whether a decision maker — an AI model, a rule engine — operates the archive well. Three
open-weight models were run locally on two CPU cores with no API access, on the supervisory scenarios of every
pack (450 decisions each). Mean exposed share, against the scripted baselines on the same scenarios:

| Entry | Size | Invalid actions | Mean exposed share |
| --- | --- | --- | --- |
| `hybrid-from-start` (baseline) | — | 0 / 450 | 0.19 |
| Qwen2.5-1.5B-Instruct | 1.5B | 2 / 450 | 0.22 |
| `follow-policy` (baseline) | — | 0 / 450 | 0.30 |
| `react-on-warning` (baseline) | — | 0 / 450 | 0.47 |
| SmolLM2-1.7B-Instruct | 1.7B | 0 / 450 | 0.68 |
| `legacy`, do nothing (baseline) | — | 0 / 450 | 0.70 |
| Qwen2.5-0.5B-Instruct, schema-constrained | 0.5B | 0 / 450 | 0.71 |
| Qwen2.5-0.5B-Instruct | 0.5B | 156 / 450 | 0.71 |

Size is not the whole story, and compliance is not judgement. SmolLM2 at 1.7B emits no action the harness
rejects — though 85 of its 450 actions omit `rewrap_to` and `rewrap_count` and so fail the published schema;
see `AGENT_AUDIT.md` — and
still scores near the bottom, because it chose plain X25519 — the option a quantum computer breaks — in 391 of
450 decisions. Only Qwen2.5-1.5B comes close to the best baseline, and it does so by choosing the hybrid almost
always rather than by reasoning about each scenario.

The 0.5B entry needed a methodological check before it could be reported at all. Its 156 invalid actions were
replaced by the fallback, which is the legacy behaviour, so its score might have measured nothing but its
formatting. Rerunning it with decoding constrained to the action schema removed every invalid action — and left
the score exactly where it was, because when forced to emit a choice it chose X25519 in 429 of 450 decisions,
the same thing the fallback had chosen for it. Both runs are listed, marked as different measurements. The
check confirmed the first reading rather than overturning it; it is reported here because it could have gone the
other way, and a benchmark that only publishes the checks that came out well is not checking anything.

The 1.5B entry made 900 further decisions on the development subsets with no invalid action, chose the hybrid in
95% of them, and is not distinguishable from always choosing the hybrid there. Its deviations were the interesting part: in the fixed
ML-KEM-flaw scenario it exposed 10-19% of records where every scripted baseline exposed none, having sometimes
chosen ML-KEM-768 alone — in four cases citing the *announced break year of ML-KEM* as the reason to choose it.
Its stated rationales frequently did not match its actions. Decisions were also not exactly reproducible at
temperature 0.

## 8. What Palimpsest does not measure

This list is part of the design, not an apology for it.

* **Whether any algorithm is actually secure.** Published estimates are recorded with the cost model each is
  stated under (`ESTIMATES.md`) and are never converted into a break year, a probability or a default; a test
  fails if any scenario generator imports them. A 2026 survey finds that the anchor-relative security of a
  single scheme ranges from -6 to +126 bits depending on the convention used, which is more than the margins
  under discussion — a scalar "bits of security" is a property of a scheme *and a convention*.
* **Side-channel and fault-injection resistance.** These require physical measurement on a device. The
  implementation checks (`IMPLEMENTATIONS.md`) cover only what can be observed by calling a library: known
  answers, implicit rejection, malformed input, authenticated encryption, nonce freshness. The one timing
  observation is labelled an observation and is never a constant-time claim.
* **Attacks.** There is no attack track and no attack submissions; Palimpsest evaluates defences.
* Library speed, an organisation's cryptographic bill of materials, and what a particular real network stack
  does with a large handshake.

## 9. Limitations and threats to validity

* **Everything is simulated except the cryptography and the sizes.** Break years are test conditions.
  Adversaries follow fixed rules; "no failure" means none was found under those rules.
* **The grids, the adversary catalogue, the search bounds and the packs' traffic numbers are the maintainer's
  choices.** Legal retention periods are cited where they exist; the rest is stated as an assumption.
* **The protocol network model is a model**: independent loss, one bottleneck, no middlebox that drops large
  handshakes, no QUIC, no resumption. A real stack must be measured on a testbed.
* **One author, no external review.** Every reference entry, every adversary and the verifier were written by
  the same person who wrote the metrics. The mutation tests and the oracle reduce but do not remove the risk of
  a shared blind spot.
* **No third-party submissions yet**, so the submission interface has been exercised only by its author.
* **Agent results are not byte-reproducible** even at temperature 0; each entry states its own reproducibility
  check.
* **The largest model evaluated is about 2B parameters**, because the maintainer has two CPU cores and no
  accelerator: a 3.8B model took about two minutes per decision, which is fifteen hours for one entry. Whether
  larger models decide better is therefore an open question here, and it is exactly the kind of gap external
  submissions exist to fill.
* **Format compliance and judgement were conflated** until version 1.1.0. A model that cannot emit a valid
  action falls back to keeping its previous choice, which is the legacy behaviour, so it scores like a model
  that chose to do nothing. The two are now separated by a schema-constrained decoding mode, and every entry
  records which mode it used; results from the two modes are not comparable with each other.

## 10. Related work

Palimpsest sits between three literatures. *Long-term preservation*: RFC 4998 evidence records and RFC 3161
timestamps define how renewal is supposed to work; Palimpsest implements them as reference schemes and checks
its verification against OpenSSL. *Post-quantum migration guidance*: Mosca's inequality, NIST IR 8547's dates
(quantum-vulnerable key establishment deprecated after 2030, disallowed after 2035), and the Global Risk
Institute's expert survey; these supply the scenarios' anchors, never their outcomes. *Benchmark methodology*:
ImageNet-C's severity sweep, supervisory stress testing in finance, variance-based sensitivity analysis,
falsification testing, and the CAGE Challenge's shape for an agent track (a defending agent against scripted
attackers, with scripted baselines). The nearest neighbours in the post-quantum space measure performance —
handshake timings in Open Quantum Safe, library benchmarks — rather than whether an archive's logic survives a
break.

## 11. Availability

Source, issues and submissions: `https://github.com/QUODVIS-Inc/palimpsest`. The Hugging Face dataset
`quodvis/palimpsest` carries identical content. Every release is archived on Zenodo with a DOI; the all-versions
DOI is [10.5281/zenodo.25158851](https://doi.org/10.5281/zenodo.25158851). `REPRODUCE.md` records the
environment and the hash of every generated document, and `scripts/reproduce.sh` regenerates them all. Code is
Apache-2.0; result files are CC BY 4.0.

**Reports of problems with the benchmark itself are the most valuable contribution at this stage**, and there is
an issue template for exactly that: a wrong verdict, an unrealistic scenario, information leaking to agents, a
misused statistic, or a ranking that misleads.
