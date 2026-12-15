# Is Palimpsest a sound benchmark? A self-audit (0.4.0, updated 0.5.0)

This file records how the benchmark itself was checked, with which tools, what came out, and what is still
weak. It was written by the same author as the benchmark, so it is not an independent review. Reproduce with
`quality/audit.py` and `quality/run_mutants.sh` (commands at the top of each file).

## Tools considered

Most tools for checking benchmark quality were built for datasets of questions and answers that a model is
scored on. Palimpsest has no such items and no model under test: it runs archive schemes through generated
break timelines. So each tool was tried for what it could check here, and used only where that made sense.

| Tool or method | What it checks | Used? | Why |
| --- | --- | --- | --- |
| Contamination Detector (liyucheng09) | Whether test questions and answers appear on the web (Bing, Common Crawl) | No | Cloned and read; needs a Bing API key and question/answer text. There is no text to leak and no model that could have memorised it. The matching risk here is a scheme tuned to the public development set; that is handled by the sealed held-out set and checked below (D). |
| Data Contamination Quiz, BenchChecker | Memorisation by an LLM; leaked bug-fix histories | No | Same reason: no LLM under test. |
| Cleanlab label-issue detection | Wrong annotations | No | Ground truth here is constructed (genuine record versus forged one), not annotated. |
| Cleanlab Datalab, near-duplicate and outlier detection | Redundant or atypical items | **Yes** (C) | Scenarios are items; duplicates inflate the apparent sample size. |
| Great Expectations (GX Core) | Rule-based validity of data files | **Yes** (A) | Run files must be complete, in range and free of duplicates. Soda Core does the same job and was not needed as well. |
| Ragas, DeepEval, AQuA | Quality of LLM judges and synthetic test sets | No | No LLM judge: scoring is exact (signature checks, plaintext comparison). |
| Agreement with human judgment (Spearman, Cohen's kappa) | Whether automatic scores match people | Partly | No expert ratings exist yet. The external reference used instead is the BSI ERVerifyTool: it agrees with the scheme's verdicts in 8 of 8 and 16 of 16 cases (CHANGELOG 0.3.3), which is too few for a meaningful kappa. |
| Item analysis, rank stability, paired tests (SciPy) | Whether items separate schemes, whether rankings hold up | **Yes** (B, D, E) | Standard psychometric and statistical checks that apply to any scored item set. |
| Mutation testing | Whether known faults are caught | **Yes** (F) | The most direct test of a benchmark's sensitivity: break a scheme on purpose and see if the score moves. |
| BetterBench checklist (Reuel et al., NeurIPS 2024) | Design, documentation and reporting practice | Partly | Used as a reading list for the gaps listed at the end. |

## Integrity track

**A. Data validity (Great Expectations).** Twelve expectations per run file: metrics present and within [0, 1],
operations and sizes non-negative, one cell per (scenario, lead, scheme), no errors, and every scheme run on
every scenario. All six run files (named, dev, held-out, named3, dev3, legal) meet all twelve.
`python -m palimpsest.schema` now makes the same checks without extra dependencies.

**Reproducibility.** All six sets were re-run from the repository for this release. Every outcome metric
matched the published files exactly; only evidence sizes and timings differ, as documented.

**B. Item analysis.** Each scenario at one advisory lead is an item.

| set | items | items where all schemes tie | false-accept outcome identical for all schemes | median item-total correlation | items that rank against the total |
| --- | --- | --- | --- | --- | --- |
| dev | 60 | 0 | 0 | 0.83 | 0 |
| held-out 0.2 | 60 | 0 | 0 | 0.72 | 0 |
| dev3 | 60 | 0 | 15 | 0.39 | 15 |
| named | 32 | 0 | 0 | 0.65 | 0 |
| named3 | 24 | 0 | 6 | 0.65 | 0 |
| legal | 150 | 0 | 18 | 0.94 | 0 |

The 15 dev3 items that rank against the total are lose-lose cases (late warning, little renewal capacity, a
verifier that deprecates early, or a timestamp outage). There the time-bound schemes reject about 97% of genuine
records, and the lenient schemes keep them readable but accept forgeries. The item rewards availability over
safety. That is a fair description of those conditions, not a scoring bug, but anyone who sums scores over dev3
should know that 25% of its items pull the other way.

**C. Redundancy (Cleanlab Datalab, near-duplicate and outlier issue types, on scenario parameters).**

| set | near-duplicate scenarios | outliers | distinct outcome patterns across schemes |
| --- | --- | --- | --- |
| dev | 4 | 3 | 23 of 60 |
| held-out 0.2 | 0 | 0 | 29 of 60 |
| dev3 | 5 | 0 | 46 of 60 |
| legal | (not meaningful) | — | 9 of 150 |

The legal set has 150 scenarios but only 9 distinct outcome patterns: the result depends mainly on whether the
policy date comes before the break. Its confidence intervals, computed as if the 150 were independent, overstate
the precision. (Cleanlab flags all 150 as near-duplicates, but that is partly an artefact: the policy profile is
not among the features passed to it.) In dev, 60 scenarios give 23 patterns, so its effective size is also
smaller than 60.

**D. Rank stability.** Rankings by false-accept share, then mean false-reject rate:

| pair | Kendall tau | Spearman |
| --- | --- | --- |
| dev vs held-out 0.2 | 1.00 | 1.00 |
| dev vs dev3 | 1.00 | 1.00 |
| dev vs legal | 0.83 | 0.93 |

The development set did not overfit the order: the held-out set gives the same ranking. Bootstrap over scenarios
(500 resamples) keeps the full order in 67% (dev), 59% (held-out), 97% (dev3) and 100% (legal) of resamples. The
unstable pair is `ers_rfc4998` against `s3t_resign_timed`, which swap places in 31% (dev) and 41% (held-out)
of resamples: their first place is a tie.

**E. Discriminative power.** Paired tests per scheme pair: exact McNemar test on false accepts and Wilcoxon test
on false-reject rates, Bonferroni-corrected at 0.05. Distinguishable pairs: dev 12 of 15, held-out 13 of 15,
dev3 14 of 15, legal 14 of 15. Never separated on dev: `ers_rfc4998`, `s3t_resign_timed` and `lta_per_record`
(the three time-bound schemes). The leaderboard text already says that overlapping intervals are ties; this
confirms it.

**F. Mutation testing.** Eight deliberately broken schemes (`quality/mutants.py`), each one change away from a
reference scheme:

| mutant | fault | caught by the API smoke test | dev: false accepts / false rejects (parent then mutant) | caught on dev | caught on dev3 |
| --- | --- | --- | --- | --- | --- |
| m1 | verifier skips the "renew before deprecation" rule | no | FA 0.00 → 0.72 | yes | yes |
| m2 | verifier accepts a chain whose newest layer is dead | no | FA 0.00 → 0.65 | yes | yes |
| m3 | operator never renews | no | FRR 0.38 → 0.99 | yes | yes |
| m4 | verifier accepts everything | yes | FA 0.00 → 1.00 | yes | yes |
| m5 | verifier rejects everything | yes | FRR 0.38 → 1.00 | yes | yes |
| m6 | operator renews at most 5 records a year | no | FRR 0.38 → 0.99 | yes | yes |
| m7 | deprecation check off by one year | no | FA 0.00 → 0.68 | yes | yes |
| m8 | RFC 4998 archive never renews | no | FRR 0.37 → 0.83 | yes | yes |

All eight are caught on both sets (8 of 8), including three subtle verifier faults that the API smoke test lets
through. One caution from m7: a one-year shift in the deprecation boundary turns 68% of scenarios into false
accepts. The results depend strongly on whole-year boundary conventions. That is realistic for policy dates, but
a scheme designer should know that the benchmark has no notion of a grace period.

## Confidentiality track (new in 0.4.0)

Same checks on the three packs (60 scenarios each, six schemes):

| pack | items where all schemes tie | distinguishable scheme pairs (of 15) | never separated |
| --- | --- | --- | --- |
| medical-jp | 22 | 7 | ML-KEM alone vs X-Wing; ML-KEM vs its re-wrap variant; several mid-table pairs |
| ledger-jp | 14 | 11 | ML-KEM alone vs X-Wing; policy migration vs re-wrap on warning |
| llm-ops | 14 | 11 | the same as ledger-jp |

Rankings agree across packs (Kendall tau 0.97 to 1.00). Two findings:

* **Hybrid versus ML-KEM alone is not separable at 60 scenarios.** The two differ only in scenarios where ML-KEM
  breaks and X25519 does not (yet); their scores differ in only 3 to 5 of the 60 scenarios per pack. The named case
  `mlkem-flaw-no-crqc` shows the difference (92% versus 0% exposed), but the random sets are too small to show it
  with confidence. More scenarios, or a set aimed at that case, are needed before claiming a difference.
* **The medical pack saturates.** With a 100-year sensitivity period, every KEM that ever breaks eventually
  exposes everything, so 22 of 60 scenarios give all schemes the same score. A shorter, justified sensitivity
  period (or exposure weighted by time) would make the pack more informative.

The first version of the confidentiality generator broke X25519 in every scenario. The audit showed that this
made the hybrid and ML-KEM alone identical by construction. The generator now leaves X25519 unbroken in a quarter
of the scenarios (no quantum computer). This is recorded because it is the kind of choice that decides results.

## Follow-up in 0.5.0

* **External agreement** now also covers the primitives and token format: three ML-KEM and two ML-DSA code bases
  interoperate and give identical outcomes; X-Wing as specified matches the draft's test vectors; OpenSSL verifies
  the RFC 3161 tokens (32 of 32). See the README, *Independent implementations*.
* **Priors**: `docs/legacy/SENSITIVITY.md`. The integrity safety result holds under every prior tried; the confidentiality order
  below the top depends on the assumed quantum timeline, and this is now stated rather than hidden.
* **Power**: two of the three unseparated integrity pairs separate at 200 scenarios; hybrid versus ML-KEM alone
  separates at 500 scenarios in every pack. `ers_rfc4998` and `s3t_resign_timed` remain a tie.
* **Ranking rule**: with late warnings every time-bound scheme rejects as many genuine claims as a scheme that
  never renews, and the tie is broken on cost. Ties are ties.

## Follow-up in 0.6.0: report card and agent track

* **Agent environment equals scheme environment.** Each of the four scripted agents reproduces its reference
  scheme exactly (exposed share by channel, availability, final archive contents) on every tested scenario
  (`tests/test_agents.py`; 60 scenarios on each of three packs in `LEADERBOARD_AGENTS.md`). An agent is therefore
  scored by the same code as a scheme, and the two leaderboards are comparable without being mixed.
* **No leakage to agents.** A test checks that a break is absent from the observation one year before it is
  announced and present from the year it is announced, and that scenario names never appear.
* **Robustness.** Agents that return text instead of JSON, or raise, are counted as invalid on every decision
  and fall back to the legacy behaviour; the report flags this as a critical finding (G1).
* **The report card was tested against known answers.** On the mutant without a deprecation check (`M1`), the
  report ranks it below every time-bound reference with p < 1e-12 and diagnoses W1 with the scenarios; on a
  reasonable confidentiality scheme its findings are marked "minor (within noise)" because it ties the best
  reference (`examples/reports/`).
* **First model run (0.6.1).** A local Qwen2.5-1.5B-Instruct ran through the real HTTP adapter (900 decisions,
  0 rejected by the harness, 85 short of the published schema). Run-to-run variance at temperature 0 was
  measured on two scenarios: decisions identical in 30 of 30
  and 18 of 30, outcomes identical in both. Exact reproducibility of LLM entries is therefore not claimed; with
  10 scenarios per pack no entry can be separated from the best baseline unless it differs in many scenarios.
  Prompt sensitivity has not been measured.

## Follow-up in 0.7.0: removing the break-year prior

* The confidentiality track no longer needs the maintainer's break-year probabilities: stress sets run every
  break year on a grid (`STRESS.md`). The only probability left is external (GRI survey via a published fit) and
  is a secondary number.
* External validity check of the simulator: Mosca's inequality as an oracle (`tests/test_mosca.py`). The
  stress results agree with it where it applies: in `ledger-jp` (sensitivity 10 years) the policy scheme that
  moves new records in 2031 is safe from 2040 (= 2030 + 10), and X25519 alone from 2050 (last record 2040 + 10).
* Still from the maintainer: pack sensitivity periods, the grid, the adversary rules. The integrity track still
  uses priors.

## Follow-up in 0.8.0

* The integrity track no longer needs break-year priors either (`STRESS_INTEGRITY.md`). The earlier conclusion
  survives the change of design: schemes that bind renewal to time never accept a forgery. What the stress sets
  add is the cost side made explicit: without warning, those schemes lose verifiability of the records signed
  with the broken algorithm.
* Remaining maintainer choices: the grids, the adversaries, the packs' domain numbers, the verifier knowing the
  true break year in the integrity stress sets (the older sets vary that).

## Follow-up in 0.9.0

* **The last headline prior is gone.** Results no longer depend on one sensitivity period: every period from 1 to
  100 years is reported, plus a harm measure that needs none. A reader applies their own X.
* **The adversary is no longer one fixed script.** Four adversaries, including one that adapts to the entry it
  faces; each entry is held to the worst of them. A test checks that the adaptive adversary is at least as
  damaging as the best fixed backup year, and that it picks different years for different schemes.
* **Honest search for failures.** Regret against the best reference in the same condition, so that a condition
  which hurts everyone is not reported as a weakness of one entry. The hybrid scheme survived 80 conditions per
  pack with regret 0; that is evidence of robustness, not a proof.
* **What we now know decides the results**: variance shares per factor, reported next to the tables, so a reader
  can see that the confidentiality track is dominated by the scenario and the integrity track by the warning.
* Remaining maintainer choices: the grids, the bounds of the search's threat model, the adversary catalogue, the
  packs' traffic numbers, and the verifier knowing the true break year in the integrity stress sets.

## Follow-up in 1.0.0

* **One engine, three tracks.** The decisions that make the results trustworthy (every condition rather than a
  guess, named scenarios that are not forecasts, worst case rather than average as the headline, variance shares,
  regret against the best reference, intervals and paired tests) are implemented once in `palimpsest/core.py` and
  tested there without cryptography. A new track cannot quietly adopt weaker ones.
* **The boundary is now written down and enforced.** `ESTIMATES.md` records what others have published about how
  hard these algorithms are, with cost models and links, and a test fails if any scenario generator imports it.
  `IMPLEMENTATIONS.md` says plainly that side-channel and fault-injection resistance are not measured here.
* **The protocol track is honest about its halves**: real measured sizes, modelled network, stated in the module,
  the report and the README.
* **Checks that can fail.** The implementation checks were run against a deliberately broken KEM in the test
  suite and caught it on five of eight checks; the two that passed are the ones a consistent-but-insecure
  implementation should pass.
* Remaining: no external review, one author, modelled networks, and the grids and adversary catalogue are still
  the maintainer's.

## Follow-up in 1.1.0

* **A conflated measurement was found and separated.** Until now a model that could not emit a valid action
  scored like one that chose to do nothing, because invalid actions fall back to the legacy behaviour. The
  schema-constrained mode separates the two. Run on the 0.5B entry, it removed all 156 invalid actions and left
  the score unchanged, so the original reading was right — but it was right by luck until it was checked, and
  both runs are published.
* **Three models instead of one** on the agent leaderboard, including two of similar size from different
  families, which is what shows that schema compliance and judgement are separate abilities.
* **Reproducibility is now checkable rather than asserted**: `REPRODUCE.md` carries the hash of every generated
  document and the environment that produced it, and a test verifies the determinism claim on the cheapest
  documents.
* **Known ceiling**: nothing above about 2B parameters has been evaluated, because of the maintainer's
  hardware. This is recorded in the report and the README rather than left for a reader to notice.

## Still weak (BetterBench-style gaps)

* No independent review by a cryptographer or a preservation practitioner, and no external submissions.
* The scenario priors (break years, warning times, sensitivity periods) are the author's; results are conditional
  on them. They are documented, not validated.
* Effective sample sizes are smaller than the scenario counts (C), so the reported intervals are optimistic.
* External checks cover primitives and formats (BSI ERVerifyTool, OpenSSL, three ML-KEM and two ML-DSA code
  bases, the X-Wing test vectors), not whole archive schemes: no third-party scheme has been run.
* One maintainer writes the schemes, the adversary and the scoring.
