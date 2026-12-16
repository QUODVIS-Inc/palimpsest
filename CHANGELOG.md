# Changelog

## Unreleased — Directive 5.2, Phase P1-B (exploratory)

* **PAL-32, 33, 35, 36.** Information-set ablation, the order effect without time normalization, archive-level tails of
  the PAL-31 comparisons, and false-safe rates against decision loss.
* **PAL-25.** Public data search, a predeclared sample of 41,000 file sizes, host measurements with held-out validation
  of a time model, and a re-evaluation on 60 predeclared cells (`docs/EMPIRICAL_CALIBRATION.md`).
* **PAL-37.** What RFC 4998 and three public codebases allow an operator to choose (`docs/OPERATIONAL_RELEVANCE.md`).
* **PAL-34.** Why the batch model produced no reversals, and a correction to its clairvoyant reference.
* **PAL-38.** Value of size and of per-archive selection, with the fixed rule chosen on development archives.
* PAL-26 has not been run. A protocol is proposed for review.

## Unreleased — Directive 5.1, Phase P1-A

* **PAL-29.** Macro, micro and paired estimands for the renewal-order effect, separated (`docs/ESTIMANDS.md`).
* **PAL-24.** Resource-sensitive renewal executor for timestamp, hash-tree and per-document renewal; Theorem I5 for
  agreeable costs and counterexamples without it; limits of the workload ratio (`docs/RESOURCE_MODELS.md`).
* **PAL-30.** Error caused by a one-year time step; calendar policies separated from service readiness; effect of when
  the operator learns of the break (`docs/TEMPORAL_RESOLUTION.md`).
* **PAL-31, exploratory.** Loss from choosing a renewal order under the wrong resource model, on synthetic archives, with
  the design committed before the run (`docs/MODEL_MISSPECIFICATION.md`).

## Unreleased — Directive 5.0, P0

* **PAL-20.** `results/pal15.json`, `pal16.json`, `pal19.json` were cited but had never been pushed. Tracked, and
  recomputed against the committed files in CI (`scripts/check_results.py`). Two further fixes: the PAL-16 sampler had
  drifted when an order was added, and the CI step that recounts agent runs could not fail.
* **PAL-21.** The effect of renewal order separated by how records created after the break are ingested
  (`docs/BORN_BROKEN_AUDIT.md`). The largest gain for pre-break records is 70 of 150; the previously reported 100 is
  entirely post-break records.
* **PAL-22.** Renewal operations compared from primary sources (`docs/RENEWAL_SEMANTICS.md`,
  `docs/PARAMETER_PROVENANCE.md`). A signature break and a hash break do not cost the same under ERS; the headline grids
  assume they do.
* **PAL-23.** Theorem I4: with different retention periods, latest-expiration-first is optimal for every break year
  simultaneously, for pre-break records of equal cost and value (`docs/HETEROGENEOUS_RETENTION.md`).

## Unreleased — PR 8: correctness review of PR 6-7, and renewal theory

* **PAL-12.** `scripts/h2.py` overwrote the split manifest with an unrelated value before writing its summary.
  Fixed; `scripts/check_stale.py` now recomputes the manifests in CI. No experimental number changed.
* **PAL-13.** 56/840 and 12/560 are counts over different environment sets; both are now named, and
  `representable` is tested against the oracle in both directions (`docs/REPRESENTABILITY.md`).
* **PAL-14.** On the published integrity grid capacity changes the outcome in two of six (lead, lag) cells over
  all fifteen break years. The "one of six" statement below held only for break year 12.
* **PAL-15.** The reversal of the lead/capacity ranking is decomposed over an eight-cell factorial of level sets,
  with weights, a decision boundary and other policies (`docs/FACTOR_SENSITIVITY.md`).
* **PAL-16.** The nine disagreements between the integrity closed form and the replay were two defects in the
  closed form. 0 disagreements after the fix. The interpretation below of a residue that needs simulation is
  withdrawn.
* **PAL-17.** Prior work re-read from primary sources. In LINCOS and ELSA, confidentiality is information-theoretic
  and integrity is computational and renewable; the statement below that both are information-theoretic is
  withdrawn.
* **PAL-18.** Capacity-limited re-wrapping in the confidentiality simulator served year 10 before year 2. Fixed;
  `STRESS.md` regenerated.
* **Theory.** `docs/INTEGRITY_THEORY.md`: exactness of the closed form, effective window, the number of savable
  records, when capacity matters, and optimality of newest-first and risk-first renewal. "Risk-first is never
  worse" is proved for one break and a common retention period; the stronger "strictly better whenever capacity
  binds" was false and is withdrawn.


## Unreleased — PR 7: independent integrity oracle

Directive 3.0 Phase D. `palimpsest/integrity_oracle.py` models long-term integrity from the standards:
evidence chains of (year, signature algorithm, hash algorithm) links, RFC 4998's two renewal modes, a
timestamp authority that adopts late or goes down, retention expiry, and two verifier policies. It imports
nothing from `schemes`, `runner`, `model` or `algs`, and performs no cryptography.

* **The headline result of the integrity track is an artefact of its factor levels.** At 150 records, both
  published capacities (30 and 300 a year) suffice within a five-year warning and neither helps at a lead
  of zero or less, so capacity can change the outcome in exactly **one of six** (lead, lag) cells. Measured
  variance shares: on the published levels, warning lead 0.743 and capacity 0.026; on levels where capacity
  can bind, capacity 0.448 and lead 0.214 — **the ranking reverses**. `STRESS_INTEGRITY.md` now carries
  this qualification next to the table.
* **The quantity reduces to deadline scheduling**: kept = min(1, capacity x (lead - lag) / records), plus
  records whose retention expired before the break. That has an existing literature (`pqcplan`), which
  `docs/RELATED_WORK.md` now cites instead of re-deriving.
* **False rejection and false acceptance are the same structural event seen by two verifiers.** A strict
  verifier turns every evidence gap into a false rejection and accepts no forgery; a lenient one rejects
  nothing genuine and accepts every forgery over a gap. Both are reported, with evidence continuity as the
  verifier-independent quantity, and verification availability separately.
* **A closed form reproduces the integrity replay in 5,991 of 6,000 random conditions (99.85%).** The
  residue is informative rather than noise: every disagreement involves renewal in the year a record is
  created, where whether it ever depended on the old algorithms turns on how that year's budget was spent.
* **Renewal order matters and oldest-first is wasteful**: the oldest records are the closest to expiring,
  and a record that expires before the break never needed renewing. Risk-first is implemented and is never
  worse.
* 436 tests.


## Unreleased — PR 6: literature review and novelty assessment

`docs/RELATED_WORK.md`, `docs/NOVELTY_MATRIX.md`, `references.bib`. Every document checked against the
publisher's or the IETF's own page; nothing cited from memory; uncertain statuses stated rather than
guessed, and a test enforces that.

**The review went against the project.** LINCOS (AsiaCCS 2017) and ELSA (2020) already combine long-term
integrity and confidentiality with information-theoretic guarantees. GridPQC-Graph (Discover AI 2026,
769 assets, 110,736 trials, held-out topology testing) already does constrained PQC migration planning on a
constructed benchmark. pqcplan already models capacity-limited migration as a resource-constrained
scheduling problem — the analysis Phase D proposed to derive. PQCMigrate-Bench (arXiv 2612.06106) already
benchmarks LLM agents on real PQC migrations. RFC 4998 already specifies timestamp and hash-tree renewal
normatively, and NIST IR 8547 became **final on 27 October 2026**.

What survives is methodological: the dominance theorem with its necessity analysis, and the
analytic/simulation equivalence conditions. Both apply to the competing works as readily as to this one.


## Unreleased — PR 5: measurement corrections and methodological audit

Answers PAL-07 to PAL-11 of the second review and Directive 3.0's Phase A.

* **PAL-07.** Confusion matrices over all 1,920 conditions, matching the review's independent recount
  exactly. Sensitivity, specificity, precision, balanced accuracy, FNR, FPR for the binary question; MAE,
  RMSE and maximum absolute error for the continuous one, reported separately because they are different
  failures. `rules.analytic_exact` carries disjoint cohorts and models partial deployment: 0 errors on
  1,920 sweep conditions, 4,000 random conditions and 3,360 deployment pairs. The one disagreement of the
  previous rule is traced record by record: creation year 7 splits 5/5 at a backup, both wraps break in the
  same year, and pooling by the larger sub-population undercounts the union by exactly five records.
* **PAL-07, Mosca fidelity.** `mosca` implements the inequality as published, and the inequality is a
  planning trigger, not an estimator of residual exposure. Its 516 misses are outside its declared scope.
  Recorded so that this rule's coverage is not read as a refutation of Mosca's theory; `inventory` is this
  author's strengthening and is not attributable to Mosca.
* **PAL-07, a defect in the scorer.** The oracle renewed records in lexicographic id order, so `"10-0000"`
  came before `"2-0000"`. Fixed. `react-on-warning` 0.2766 → 0.2816; selection agreement 38/40 → 39/40; no
  H1 figure and no dominance result changed.
* **PAL-08.** Selection agreement and outcome agreement reported separately (39/40 and 40/40). The
  environment the review named is analysed in `H2.md`: the disagreement was caused by the closed form not
  modelling peer support, now fixed. What remains is a registered tie-break that does not break ties on the
  constraint, which gives up three records in a hundred for nothing; recorded rather than changed.
* **PAL-09.** Six roles separated. `palimpsest-sim` predicts with the benchmark's own simulator and never
  calls the scorer; the oracle-predicting procedure is kept as a labelled full-information control. The
  simulator can express 6.7% of the (environment, menu item) pairs, and where its advice is admissible it
  is not better than a closed form.
* **PAL-10.** `docs/PREREGISTRATION_AUDIT.md`, with the fields Directive 3.0 lists. The manifest hash was
  never fixed in advance because the generator did not exist at the registration commit.
* **PAL-11.** `docs/THEOREM.md`: definitions, A1-A4, lemma, proof, corollaries, scope, and counterexamples
  for dropping A2, A3 and A4, pinned in tests. Enumeration and proof kept apart.
* **Structural probes.** `palimpsest/audit.py`, `docs/AUDIT_METHOD.md`, `AUDIT.md`: five probes with
  positive and negative controls. Three flag this benchmark.
* 415 tests.


## Unreleased — PR 2 and PR 3: the registered tests, and what they found

`docs/FINDINGS.md` carries the verdicts, the decision log and the unresolved questions.
`docs/PREREGISTRATION.md` was committed before any held-out environment was scored.

* **PAL-06: the agent task is trivial, and provably so.** Always choosing the hybrid is dominant on exposure
  by a monotonicity argument, confirmed by exhaustive enumeration over 900 small worlds with 0 violations.
  `WORST_CASE.md` found no counterexample because there is none. An agent leaderboard scored on exposure
  alone measures whether a model can state one constant; it detects failure and nothing else.
* **H1: supported for the named deadline rules, contradicted as a case for the simulator.** A new
  independent oracle (`palimpsest/oracle.py`, 51 tests, agreeing with the simulator on 40 deterministic
  conditions) scores three comparator rules. The deadline screen is wrong in 632 of 1,920 conditions and the
  inventory-aware version in 544, always by the same mechanism: copies that left the archive before
  migration, or under a negotiated-down transfer. But a transparent per-record calculation given the same
  inputs is wrong in **1** of 1,920. The detection comes from the inputs, not from simulating.
* **H2: contradicted.** Nine selection procedures on 40 held-out environments; the primary paired comparison
  is +0.0000 [0.0000, 0.0000] against a registered minimum useful gain of 5 points, and the two primary
  procedures chose identically in 40 of 40. Both reach the perfect-foresight bound, because an environment
  is a deterministic function of its observable summary — so the task has nothing to decide under
  uncertainty. That is the most consequential finding here.
* **H3: not reached.** With no effect to transfer, the per-family tables are a description of the held-out
  families and no transfer claim is made.
* New: `H1.md`, `H2.md`, `DOMINANCE.md`, `AGENT_AUDIT.md`, `figures/*.svg`, `palimpsest/{oracle,rules,envs,
  selectors}.py`, `scripts/{h1,h2,pal06,audit_agents,figures}.py`. The staleness check now covers the new
  documents.
* 378 tests, up from 314.


## Unreleased — PR 1: measurement corrections (PAL-01 to PAL-05)

Answers the external review of 1.1.0. Measurements and documentation only: no hypothesis is tested, no release
is cut, and `docs/ERRATA.md` amends what the 1.1.0 tag claims rather than rewriting it. Full account in
`docs/PR1_REPORT.md`.

* **The protocol track was not reproducible across processes** (PAL-01). It seeded its random streams from
  Python's `hash()`, which is randomised per process, so its tables moved between runs: the first-try count for
  `classical` at 3% loss was 266 / 265 / 266 under `PYTHONHASHSEED` 0 / 1 / 2. `core.stable_seed` now derives
  seeds by digest over canonical inputs, keyed on what a config actually negotiates rather than its name.
  Protocol tables regenerated; at 3% loss `classical` 0.88, `full-pq` 0.52, `full-pq-slh-dsa` 0.26. The
  first-try rate is now checked against its analytic value (1 − p)^n at five loss levels. The confidentiality
  and integrity tracks were unaffected: their numbers are unchanged to the last digit.
* **Schema compliance and harness acceptance were conflated** (PAL-02). `validate` accepts actions that
  `ACTION_SCHEMA` does not. Recounting all 1,800 stored decisions: 156 / 0 / 2 / **85** strict violations for
  Qwen2.5-0.5B free, 0.5B constrained, Qwen2.5-1.5B and SmolLM2-1.7B. The claim that SmolLM2 kept to the schema
  perfectly is withdrawn; its strict conformance is 365/450 = 81.1%. Every stage of acceptance is now recorded
  separately and published in `AGENT_AUDIT.md`. No score changes: scoring still uses `validate`.
* **Provenance** (PAL-03). Every generated document carries its producing commit, the regeneration command and
  an input digest over the modules and constants behind it; `scripts/check_stale.py` fails in CI when a
  document was not regenerated after its inputs changed. The README's 87/52/27 at 3% loss disagreed with the
  table's 88/52/25; the prose is now read out of the table by a test.
* **Paired analysis** (PAL-04). The free and constrained 0.5B runs are paired on (pack, scenario): 15
  trajectories, 12 identical, 2 better, 1 worse, mean difference −0.001778. "Both round to 0.71, so the check
  confirmed the result" is withdrawn: two means that round alike are not equivalence, and 15 paired units do
  not separate a difference this small from none.
* **Thresholds** (PAL-05). *Safe from Z* now reads "of the years tested": both grids step in two-year rungs.
  `core.threshold_detail` reports the bracket, censoring at either end, and whether failure is downward-closed.
* 312 tests, up from 265.


## 1.1.0

Archived as DOI [10.5281/zenodo.25198723](https://doi.org/10.5281/zenodo.25198723) (released 2026-12-14, commit `8fd538f`).

* **Schema-constrained decoding for agents** (`--llm-format schema`): the endpoint is asked to constrain decoding to the action schema, so every reply is a valid action by construction and a score measures decisions rather than formatting. Entries record which mode they used and are marked `:schema`; the two modes are different measurements and are never presented as the same one.
* **Three more models on the agent leaderboard**, all run locally on two CPU cores with no API access, on the supervisory scenarios of every pack (450 decisions each). Mean exposed share: `hybrid-from-start` 0.19, Qwen2.5-1.5B 0.22, `follow-policy` 0.30, `react-on-warning` 0.47, SmolLM2-1.7B 0.68, do-nothing 0.70, Qwen2.5-0.5B 0.71. A cross-model table on the supervisory scenarios is the comparable view.
* Finding, and the check behind it: the 0.5B model emitted 156 invalid actions of 450, which could have meant its score measured formatting rather than judgement. Rerunning it with schema-constrained decoding removed every invalid action and left the score unchanged at 0.71 — forced to choose, it chose plain X25519 in 429 of 450 decisions. Both runs are listed. SmolLM2-1.7B, with perfect schema compliance, scores barely better than doing nothing because it chooses X25519 in 391 of 450 decisions: compliance and judgement are separate abilities.
* Models larger than about 2B could not be evaluated here: a 3.8B model needed about two minutes per decision on two cores, fifteen hours for one entry. Stated as a limitation of the maintainer's hardware, and as the gap external submissions exist to fill.
* **`--quick` profiles** for both stress commands: a coarser grid that finishes in 90 seconds and 2 minutes instead of 20 and 40, for a first look. Timings in the README are now stated per core count.
* **Reproducibility bundle**: `palimpsest/provenance.py`, `REPRODUCE.md` and `requirements.lock` record the environment, the model file hashes and the SHA-256 of every generated document; `scripts/reproduce.sh` regenerates them all with one command.
* **Technical report** (`docs/PAPER.md`): the design, the results and the limitations in one citable document. **Review guide** (`docs/REVIEW_REQUEST.md`): where this work is on topic and what to ask for, which is the flaw rather than the endorsement.
* Results from versions 0.3-0.6, whose break years came from the maintainer's priors, moved to `docs/legacy/` with a pointer to what replaced them.
* 265 tests.

## 1.0.0
* Archived on Zenodo: DOI 10.5281/zenodo.25187282.
* **Common engine** (`palimpsest/core.py`): grids, worst-case thresholds, variance shares, intervals and paired tests, the regret search and the report-card writer now live in one module with no knowledge of cryptography, and the tracks inherit them. `palimpsest/tracks.py` is the registry of what can be submitted; kinds never share a leaderboard and a test enforces it. Behaviour of the existing tracks is unchanged.
* **Protocol track** (`palimpsest/protocol.py`, `STRESS_PROTOCOL.md`): does a post-quantum handshake still complete over a degraded network, and does it stay post-quantum? Key, ciphertext and signature sizes are measured from the same implementations the other tracks use; the network is modelled (packets, loss, round-trip time, initial congestion window, retransmission timers with the RFC 6298 one-second floor). Every loss rate × round-trip time × MTU × peer support, 300 attempts each. Headline: the highest loss rate at which 95% of handshakes still need no retransmission. New submission kind `config`; seven reference configurations.
* Protocol findings: a full post-quantum handshake is 18,117 bytes in 35 packets against 2,412 in 6, and needs 3 extra round trips because the server flight exceeds the initial congestion window; at 3% loss 52% of its handshakes need no retransmission against 87% for classical, and 27% with an SLH-DSA certificate signature. Suppressing the certificate chain recovers nearly all of it. Whether the peer supports post-quantum explains more of the variance than any network condition.
* **Implementation checks** (`palimpsest/implcheck.py`, `IMPLEMENTATIONS.md`): 36 defensive checks over every KEM and the archive's own record format — known answers, implicit rejection (FIPS 203 section 7.3), corrupted, truncated and oversized ciphertexts, deterministic rejection, authenticated encryption bound to the record, nonce freshness — each stated as a requirement with the document it comes from. A coarse timing observation is reported as an observation and never as a constant-time claim. Side-channel and fault-injection resistance are explicitly out of scope, in the module and in the report.
* **Published security estimates** (`palimpsest/estimates.py`, `ESTIMATES.md`): nine figures recorded with the cost model each is stated under and a link to its source, including the finding that conventions differ by -6 to +126 bits for one scheme. They are never converted into a break year, a probability or a default; a test checks that no scenario generator imports the module. What the literature decides is which break families are worth running.
* Worst-case search covers the protocol track; report cards cover the `config` kind; README rewritten around the three tracks and what is *not* measured.
* 257 tests.

## 0.9.0
* Archived on Zenodo: DOI 10.5281/zenodo.25186017.
* **No single choice of how long content stays sensitive.** Every run records the first year each record's plaintext is recovered, so exposure is reported for sensitivity periods of 1, 2, 5, 10, 20, 50 and 100 years at once (`exposed_by_x`), and as a harm measure with no cut-off: the value left when the plaintext is recovered, for value half-lives of 2, 10 and 50 years (`harm_by_half_life`). Mosca's X + Y > Z with X and Z both varied.
* **Two more adversaries** in the confidentiality stress sets, which now hold every entry to the worst of four: *adaptive* (copies the archive in the years, chosen with insider knowledge of that entry's state, when most records are protected by a single algorithm) and *downgrade* (25% of transfers fall back to X25519 because the peer has no post-quantum support). New supervisory scenario `sup-fallback`. 1080 scenarios per pack.
* Finding: the downgrade adversary defeats even the hybrid scheme, because the transfer itself fell back; no other adversary changes any "safe from" year. The adaptive adversary is at least as damaging as any fixed backup year, by test.
* **What decides the outcome**: first-order Sobol indices for both tracks. Confidentiality is decided by the break year and which algorithm breaks (about 50%), the scheme itself 4%; integrity by the warning lead (73-99%).
* **Search beyond the grid** (`palimpsest/search.py`, `scripts/worst_case.py`, `WORST_CASE.md`): for each entry, random sampling then hill climbing over a wider bounded threat model, maximising *regret* against the best reference in the same condition. Found a condition worse than some other entry for every reference scheme except the hybrid (all three packs) and `s3t_resign_timed` (integrity). Report cards take `--search N`.
* New metric fields are additive: every earlier result is reproduced exactly (checked against the 0.8.0 run files), and the scripted baseline agents still equal their mirror schemes on every stress number.

## 0.8.0
* Archived on Zenodo: DOI 10.5281/zenodo.25167047.
* **Integrity stress sets** (`palimpsest/stress_integrity.py`, `STRESS_INTEGRITY.md`): the integrity track is now also reported without a break-year prior. Every break year 2028-2056 for three families (quantum computer breaks ECDSA; then ML-DSA-65 ten years later; SHA-256 collisions), three warning leads, two renewal capacities, two timestamp-authority lags: 540 scenarios, plus four supervisory scenarios. Headlines: safe from (no accepted forgery in any condition), genuine records kept (mean, worst, by warning lead), pre-break errors.
* Finding: the three time-bound schemes accept no forgery in any condition, and keep genuine records only when warned in time (100% / 95% / 79% when warned five years ahead, about 0% when the break is learned at or after it).
* **LLM agent on the supervisory scenarios**: the local Qwen2.5-1.5B-Instruct entry was also run on the four supervisory confidentiality scenarios of every pack (`scripts/agent_supervisory.py`); `LEADERBOARD_AGENTS.md` shows it against the scripted baselines.
* **README rewritten as a front page** (what it measures, results at a glance, quick start, what to submit, files, limitations); the detailed documentation moved unchanged to `docs/REFERENCE.md`. Dataset card tags extended.

## 0.7.0
* Archived on Zenodo: DOI 10.5281/zenodo.25165020.
* **Stress sets for the confidentiality track** (`palimpsest/stress.py`, `STRESS.md`): no prior on when a KEM breaks. Every break year 2028-2056 (every second year) for three break families (quantum computer breaks X25519; cryptanalytic flaw breaks ML-KEM-768; both), three warning leads, two re-wrap capacities and two adversaries (standard; strong: every transfer, a backup copy every year), 540 scenarios per pack, plus four named supervisory scenarios. Design borrowed from ImageNet-C (every severity) and the Federal Reserve's stress tests (named scenarios that are not forecasts).
* Headline numbers: **safe from** (earliest break year with no exposure in any condition: Mosca's X + Y > Z read for Z), grid means, and an optional expectation under a published prior only: the Weibull fit (Shaw 2026, arXiv 2610.09029) to the Global Risk Institute Quantum Threat Timeline Report 2025, for the quantum family. The policy date follows NIST IR 8547 (final, October 2026): new records move in 2031.
* **Mosca oracle tests** (`tests/test_mosca.py`, 94 cases): with transfers recorded and no backups, the simulator's exposure equals the closed form, and some record is exposed exactly when X + Y > Z.
* New metric **time to crypto-swap** (MTTC in PQC readiness assessments): years from learning that a KEM in use will break to the first year no stored record uses it.
* `ConfScenario.transit_capture` overrides the pack's value (the strong adversary). Report cards take `--stress` (confidentiality) and add a stress-test section; references are read from `results/stress_<pack>.json`.
* README: what the benchmark measures, mapped to Mosca's inequality, ImageNet-C, Federal Reserve stress tests, the GRI survey, CAGE Challenge and PQC readiness metrics, and what it does not measure.
* Scripted baseline agents equal their mirror schemes on every stress number (checked on all three packs). Earlier sets and results are unchanged.

## 0.6.1
* Archived on Zenodo: DOI 10.5281/zenodo.25162970.
* **First AI model on the agent leaderboard**: Qwen2.5-1.5B-Instruct (Q4_K_M GGUF, llama.cpp, CPU only), first 10 development scenarios of each pack, 900 decisions, 0 invalid. Not distinguishable from `hybrid-from-start` on any pack; better than `legacy` on medical-jp and llm-ops and than `follow-policy` on medical-jp (paired sign test). Entry, reports and full decision logs in `leaderboard/agents/`; `scripts/agents_leaderboard.py` lists entries from there.
* LLM prompt version 2: the rationale is limited to 15 words (decision time about halved on CPU). Observation fields that are fixed for a scenario now come first, so that servers with prompt caching reuse the prefix; same content, agent API unchanged, scripted agents give identical results.
* Reports of agents record the agent API version, the LLM prompt version and the scenario subset.
* Found by this run: decisions of a local model at temperature 0 are not exactly reproducible (18 of 30 identical in one rerun scenario, 30 of 30 in the other; outcomes identical). Listed LLM entries therefore state their reproducibility check.

## 0.6.0
* **Report card** (`palimpsest/evaluate.py`): `python -m palimpsest.evaluate scheme|agent ...` writes `REPORT.md` and `report.json` (report format 1) with scores and 95% intervals, placement and paired sign tests against the reference entries, a diagnosis tied to `WEAKNESSES.md` (W1-W8) and to confidentiality checks (K1-K3, A1, G1) with the evidence behind each finding, suggestions, and the limits of the evaluation. Integrity references are read from `results/dev.json` when it matches the arguments. Examples in `examples/` and `examples/reports/`.
* **Agent track** (`palimpsest/agents.py`, agent API 1): an AI model or any program operates the confidentiality archive year by year (observation in, action out) and is scored by the same environment as schemes. Built-in OpenAI-compatible LLM adapter (temperature 0, no history, key from `PALIMPSEST_LLM_API_KEY`), four scripted baseline agents that reproduce `c0`, `c1`, `c3` and `c4` exactly, containment of invalid or crashing agents, and `LEADERBOARD_AGENTS.md` (`scripts/agents_leaderboard.py`). No LLM result is listed yet.
* **Scheme or agent**: separate commands, separate leaderboards, the submission type at the top of every report, and a decision table in the README.
* `palimpsest.conf.load_plugin` registers external confidentiality schemes (in-process; run only trusted code).
* **GitHub**: the source repository moves to GitHub (QUODVIS), with CI running the tests; the Hugging Face dataset is kept up to date with the same content.
* Archived on Zenodo: DOI 10.5281/zenodo.25158852 (0.6.0), 10.5281/zenodo.25158851 (all versions).
* `CITATION.cff`, `.zenodo.json`, `CONTRIBUTING.md` and GitHub issue forms that separate scheme submissions, agent submissions and benchmark problems.
* Scheme and integrity results are unchanged. 95 tests (was 82).

## 0.5.0
* **Independent implementations** (`palimpsest/impls.py`): ML-KEM-768 from PQClean, OpenSSL (via `cryptography`) or `kyber-py`; ML-DSA-65 from PQClean or OpenSSL; `--mlkem` / `--mldsa` on both runners. Cross-implementation tests (`tests/test_impls.py`). Outcomes are identical across implementations on the confidentiality (ledger-jp dev, 420 cells, three ML-KEM implementations) and integrity (dev, 360 cells, two ML-DSA implementations) sets.
* **X-Wing as specified**: `palimpsest.impls.XWingSpec` and scheme `c6_xwing_spec`; all three test vectors of draft-connolly-cfrg-xwing-kem reproduced (`conformance/xwing_vectors.py`). The KEM id of the combiner variant is now `x-wing-combiner`; the private-key layout of that variant changed (no effect on outcomes).
* **OpenSSL check of RFC 3161 tokens** (`conformance/openssl_ts_check.py`): 32 of 32 expected verdicts from `openssl ts -verify`.
* **Sensitivity and power** (`quality/sensitivity.py`, `SENSITIVITY.md`): every generator prior varied on its own (10 integrity, 30 confidentiality settings, plus the medical sensitivity period); 200 integrity scenarios; 500 confidentiality scenarios per pack and a targeted ML-KEM-breaks-first set. Priors are now data (`palimpsest/priors.py`); the defaults reproduce the published development sets exactly (`tests/test_priors.py`).
* Dependencies: `cryptography>=46`, `kyber-py>=1.2`. 82 tests (was 69).

## 0.4.1
* Scheme `c3_xwing` renamed `c3_xwing_combiner`: it uses the X-Wing combiner and ciphertext layout but not the draft's key generation, so it is not interoperable X-Wing. Results unchanged apart from the name.
* README: a research-preview notice at the top (not for procurement, compliance or clinical decisions); the `healthcare` tag is removed, the medical pack being one example scenario.

## 0.4.0
* **Confidentiality track** (`palimpsest/conf.py`): harvest now, decrypt later. Data keys wrapped with X25519, ML-KEM-768 (FIPS 203, PQClean via `pqcrypto`) or X-Wing (X25519 + ML-KEM-768, combiner and ciphertext layout of draft-connolly-cfrg-xwing-kem-11); records encrypted with AES-256-GCM. The adversary records transfers and steals backups, and decrypts for real once a KEM breaks. Six reference schemes (`c0` to `c5`), metrics exposed share by channel, owner availability, wrap bytes and KEM operations. Development sets of 60 scenarios and six named scenarios per pack; `RESULTS_CONF.md` via `palimpsest/report_conf.py`.
* **Scenario packs** (`palimpsest/packs.py`): `medical-jp`, `ledger-jp`, `llm-ops`, with retention periods and their legal sources where they exist and sensitivity periods marked as assumptions. Used by the confidentiality track; the integrity track does not read packs yet.
* **Versioned formats** (`palimpsest/schema.py`): `API_VERSION`, `palimpsest.scenario/1`, `palimpsest.result/1`. Integrity run files now also record `track`, the schema versions and the list of scenarios; `python -m palimpsest.schema` validates run files, old ones included.
* **Self-audit** (`QUALITY.md`, `quality/`): Great Expectations checks on run files, item analysis, Cleanlab Datalab redundancy check, rank stability (development vs held-out: Kendall tau 1.00), paired tests, and mutation testing (8 of 8 broken schemes detected on dev and dev3). Contamination Detector and other LLM-oriented tools were reviewed and not used; reasons are in `QUALITY.md`.
* The audit changed the confidentiality generator before release: X25519 now stays unbroken in a quarter of scenarios, without which the hybrid and ML-KEM alone were identical by construction.
* Integrity results are unchanged (no metric or scenario changed). 69 tests (was 55).

## 0.3.3
* **Weakness catalog.** `WEAKNESSES.md`: eight weaknesses (W1 to W8) with conditions, mechanism, numbers from the result files, what to check in a real implementation, and what helps.
* **DER evidence records.** `palimpsest/der.py` writes RFC 4998 evidence records and RFC 3161 timestamp tokens as DER (CMS SignedData, signed attributes, signing-certificate-v2, empty CRL, self-signed TSA certificate). `conformance/ers_der_check.py` builds records that follow the process of `Ers` and runs the BSI ERVerifyTool on them: 16 of 16 cases give the expected verdict (valid tree, timestamp renewal, one and two hash-tree renewals accepted; changed data, replaced tree entry, wrong renewal hash, wrong link to earlier chains rejected; SHA-1 chain suitable when renewed into SHA-256 by 2015-12-31 and not after).
* **`Ers` emits DER.** `ers_rfc4998` now uses plain record hashes (the `REC` prefix of `ctx.rh` is gone for all schemes), RFC 3161 DER tokens (`ctx.tsa_token`, `ctx.tsa_parse`, also served to sandboxed schemes) and the DER of the ArchiveTimeStampSequence in the hash-tree renewal link; `Ers.evidence_record_der(rid)` exports a DER evidence record. `conformance/ers_scheme_check.py`: the BSI ERVerifyTool agrees with `Ers.verify` in 8 of 8 cases (two chains, SHA-256 then SHA3-512).
* **All run sets were run again** (named, dev, named3, dev3, legal, 0.2 held-out): every outcome metric is identical to before; evidence sizes changed (real DER tokens), so `RESULTS.md` and the three leaderboards were regenerated. `pyproject.toml` now depends on `asn1crypto`.
* **Not done.** Evidence with ML-DSA tokens cannot be given to the tool (no certificate). Timestamp certificate paths and revocation cannot be checked by the tool offline. `lta_per_record` is not exported.
* 55 tests (was 51). Run files record version 0.3.3.

## 0.3.2
* **Policy dates from more jurisdictions.** `palimpsest/legal.py` gains `JURISDICTIONS` (each published milestone and the profile it maps to) and the profile `uk-jp-2035`: US NIST, EU, Germany BSI, Australia ASD, Canada Cyber Centre, UK NCSC and Japan NCO. France ANSSI and the Japanese medical information guideline 6.0 were looked at and not mapped (see the README). The legal set now has 150 scenarios; `RESULTS_LEGAL.md` lists the milestones.
* **ERVerifyTool run.** The BSI ERVerifyTool was built and run on the 18 XAIP test files that carry an evidence record (`conformance/bsi_tool_compare.py`): its hash-tree verdict agrees with `palimpsest.ers` on all 18 (one record flagged by both). Not compared: AOID checks, protected-element counts, timestamp signatures and certificate paths. The schemes themselves do not produce ASN.1 records and were not run through it.
* **Result.** The pattern of 0.3.1 holds: 0 false accepts in 32 scenarios where the policy date precedes the break (time-bound schemes), false accepts in 6 of 6 where the break comes first. 51 tests (was 50). Run files record version 0.3.2.

## 0.3.1
* **Policy dates.** `Scenario.policy_dep` (the verifier rejects an algorithm from a calendar date whatever the real break year; overrides `verifier_margin` for that algorithm) and `Scenario.follow_policy` (the operator migrates one year before that date). Existing scenarios and results are unchanged. New set `--set legal` (`palimpsest/legal.py`): profiles from NIST IR 8547 (final, 2026-10-27), the EU coordinated PQC roadmap (2025-06) and BSI TR-02102-1 (2026-01), plus an `exact` control, crossed with ten break years and three leads (120 scenarios). `RESULTS_LEGAL.md`, `python -m palimpsest.report_legal`.
* **Result.** With a fixed policy date, false accepts of the time-bound schemes appear only when the real break comes before the date (4 of 4; 0 of 25 otherwise). Migrating before an early date costs the per-record schemes 20 to 36% of genuine claims, the aggregated `ers_rfc4998` none, at the assumed capacity.
* 50 tests (was 45). Run files record version 0.3.1.

## 0.3.0
* **Realistic conditions.** `Scenario.tsa_outage` (no TSA tokens in a span of years; `lta_per_record` and `ers_rfc4998` skip renewals then), verifier policy offset `verifier_margin` now varied in the generator (negative = verifier deprecates after the true break), and a wider renewal load (capacity 5 to 300). New sets: `named3` (`standard_scenarios_v3`), `dev3` (`generate_v3`, seed 2027), `heldout3` (sealed; `HELDOUT3_COMMITMENT`). The 0.2 sets and their numbers are unchanged.
* **Result.** With a verifier policy later than the true break, the time-bound schemes accept forgeries too (15 of 17 such development scenarios, 0 of 43 otherwise). `RESULTS_V3.md`, `python -m palimpsest.report3`.
* **0.2 held-out set run and revealed.** Seed string published in the README (its SHA-256 matches `HELDOUT_COMMITMENT`); `LEADERBOARD_HELDOUT.md` (raw run file not uploaded; regenerate with `--set heldout --heldout-seed <string> --n 150 --k 5`). No false accepts for `s0_strict`, `s3t_resign_timed`, `lta_per_record`, `ers_rfc4998`; 77% of scenarios for `s3_naive_resign`; all for `s0_lenient`.
* Sandboxed workers accept `tsa_outage` scenarios. Run files record version 0.3.0. 45 tests (was 39).

## 0.2.2
* **Sandboxed submissions.** `--sandbox DIR` runs a `--plugin` scheme in an isolated process (user, mount, pid, network namespaces; read-only view of `/usr`, this package and the submission; scratch tmpfs; no capabilities; memory and time limits). Pipe protocol carries plain data only (`palimpsest/rpc.py`). `verify` runs in a separate fresh process. Crashes and timeouts fail the cell instead of the run.
* **Leaderboard.** `python -m palimpsest.leaderboard` ranks schemes from run files with the same settings; `LEADERBOARD.md` shows the reference schemes on the development set.
* Tests: 39 (was 31). Sandboxed copies of three reference schemes give the same outcomes as in-process runs; hostile probes (network, host files, writes, memory, endless loop, crash, state sharing) are contained.
* Inside the sandbox a submission has `ctx.sign`, `verify`, `adv_sign`, `rh`, `pub`; `ctx.collide` is not available to it.
* Docstring in `palimpsest/api.py` says six reference implementations and describes what `--sandbox` enforces.

## 0.2.1
* **Conformance test against real records.** `conformance/ers_vectors.py` checks `palimpsest.ers` against DER evidence records from the BSI ERVerifyTool test set (Apache-2.0, not copied here): 44 valid records (11 with multi-level hash trees; timestamp renewals; chains renewed with SHA-512, each chain's tree checked on its own) are accepted, the 2 records with a corrupt hash tree are rejected. Not covered: the data object's own hash, timestamp signatures and certificate chains, links between chains.
* **Bug fixed in `ers_rfc4998`.** Partial hash trees above the first level stored the hash computed from the level below. RFC 4998 section 4.2 leaves it out and the verifier adds it. Records from the real test set exposed this. Evidence sizes of `ers_rfc4998` change slightly; false-accept and false-reject outcomes do not. Verification also accepts the two variants seen in real records (computed hash already written into the list; single leaf with no tree).
* ML-DSA/SLH-DSA signing is retried up to 8 times: the PQClean wrapper rarely gives up after a fixed number of rejection-sampling rounds, which stopped one full run.
* 31 tests (was 29).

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
