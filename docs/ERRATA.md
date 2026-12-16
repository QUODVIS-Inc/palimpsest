# Errata

## 2026-12-16: statements from PR 6 and PR 7 that were wrong or unscoped (PAL-13, PAL-14, PAL-16, PAL-17)

* "Capacity can change the outcome in exactly one of the six (lead, lag) cells." True at break year 12 only. Over the
  grid's fifteen break years it is two cells. Corrected in `STRESS_INTEGRITY.md` (regenerated) and
  `docs/INTEGRITY_AUDIT.md`.
* "The closed form reproduces the replay in 5,991 of 6,000 conditions; the residue requires simulation." The nine
  disagreements were two defects in the closed form (same-year budget not charged to older cohorts; timestamp
  authority readiness ignored by `after-break`). See `tests/data/pal16_disagreements.json`.
* "Risk-first strictly dominates oldest-first whenever capacity binds and some retention expires before the break."
  False; counterexample in `tests/test_integrity_theory.py`. The correct statement is Theorem I3.
* "LINCOS and ELSA give information-theoretic integrity and confidentiality." Their confidentiality is
  information-theoretic; their integrity is computational and renewable. The journal version of ELSA was also
  attributed to two authors; it has five.
* The simulator "can express 6.7% of pairs" and "2.1%" circulated without their denominators. They are 56/840 over all
  sets and 12/560 over the confirmation set.

## 2026-12-16: capacity-limited re-wrapping served year 10 before year 2 in the confidentiality simulator (PAL-18)

**What was wrong.** `conf.ConfScheme.rewrap`, `conf.C4PolicyMigrate.step` and the agent harness in `agents.py` chose
the records to re-wrap with `sorted(store)`. Record ids are `r{year}-{index}` with the year unpadded, so the order was
r0, r1, r10, r11, ..., r2, ...: not oldest first. This is the same defect that had already been found and fixed in
`oracle.py`; it had survived in the simulator that the oracle is compared with.

**Effect.** Only runs in which capacity binds and the backlog spans creation years on both sides of 10 are affected.
`STRESS.md` was regenerated on the full grid: the `c1_x25519_rewrap` and `c5_mlkem_rewrap` summaries move by at most
about 0.02 in any printed cell. All numbers in `H2.md` are unchanged. In `docs/REPRESENTABILITY.md` the count of
declared-inexpressible pairs that nevertheless match the oracle goes from 79 to 81; the 56/840 and 12/560 counts do not
change.

**Not regenerated.** Stored agent runs (scripted and LLM) and the leaderboard files built from them were produced with
the old ordering and are left as they are. Re-running an agent with current code can differ from its stored row.

**Guard.** `tests/test_conf.py::test_record_ids_sort_oldest_first`.

## Unreleased — the H2 split manifest was published as -0.00625 (PAL-12)

**Wrong.** `results/h2_summary.json` recorded `"manifest": -0.00625`, and so did the Provenance section of
`H2.md`. In `scripts/h2.py` the variable `mf` held the split hash and was then reused for the bootstrap mean
of the feasible-only comparison; everything written after that line got the mean. The header of `H2.md`,
written before the reuse, carried the correct hash. Present from `ebf939d`/`313ab98` through `cf96f46`.

**Right.** `18e1de6c647325ddbb75c7a0fe15416d12cc5f1def9e3f34ac53109545e2ddf7`, recomputed from
`palimpsest.envs.manifest`. Regenerating changed the manifest and the input digest that includes it, and
nothing else: every per-environment row of `h2_summary.json` is identical and no reported result moved.

**Why CI did not catch it.** `scripts/check_stale.py` reads a document's constants back from that document
before recomputing its digest, so a corrupted constant agreed with itself. It now recomputes both split
manifests. Separately, no committed code produced `h2_summary.json`; `scripts/h2.py` now writes it.

**How it was found.** Independent review by the Research Lead. Regression tests: `tests/test_manifests.py`.

## Unreleased — "the two procedures chose the same menu item in 40 of 40"

**Wrong.** `docs/FINDINGS.md` and the body of pull request #2 said the two primary selection procedures chose
identically in 40 of 40 held-out environments. The generated `H2.md` said 38 of 40, which was correct for the
code as it then stood. The error was mine, in transcribing a generated number into prose by hand — the same
class of error PAL-03 was raised about, made in the document that reports on PAL-03.

**Right.** Selection agreement was 38 of 40 before the oracle fix below and is 39 of 40 after it. Outcome
agreement was and is 40 of 40. The primary comparison was +0.0000 with a zero-width interval throughout.
`H2.md` now reports selection agreement and outcome agreement as separate quantities, because they are.

**How it was found.** The second external review recounted the stored results and reported 38 of 40.

## Unreleased — the scoring oracle renewed records in the wrong order

**Wrong.** `palimpsest/oracle.py` chose which records to re-wrap with `sorted(store)`, which sorts record
ids as strings, so `"10-0000"` came before `"2-0000"` and an archive renewed its eleventh year before its
third. Nothing in the model intends that; it was an artefact of how an id is written. The defect was in the
oracle that every other result is checked against.

**Right.** Oldest record first. The fix is visible only where capacity drains a creation year part-way and a
copy is taken mid-drain. It changed `react-on-warning`'s mean exposure in H2 from 0.2766 to 0.2816 and
selection agreement from 38 of 40 to 39 of 40. It did not change the primary comparison, the dominance
result, or any H1 figure.

**How it was found.** Following up PAL-07's question about the one condition where the closed form
disagreed with the oracle. The disagreement was the oracle's fault, not the closed form's.

**Consequence.** The scorer changed after the pre-registration. That is recorded in
`docs/PREREGISTRATION_AUDIT.md` rather than absorbed quietly.

## Unreleased — "the analytic baseline is given the same metadata"

**Wrong.** H1 said the closed-form baselines were given the same observable metadata as the benchmark. They
were not: `palimpsest/rules.py` modelled `downgrade_years` but not `peer_support`, so in every environment
with partial deployment the baseline was blind to the one thing those families vary. The H1 sweep never
included partial deployment, so the gap did not show there; it showed in H2, where the baseline mispredicted
badly in deployment-limited environments.

**Right.** `rules.analytic_exact` now models partial deployment and refusal, and reproduces the oracle
exactly on all 3,360 (environment, menu item) pairs, exposure and delivery alike. The comparison is fair
only from this point on.


Corrections to figures or claims already published under a release tag. Each entry says what was wrong, what is
right, how it was found, and whether any score changed. Released artefacts are not rewritten: the tagged
commits and their Zenodo records stand as published, and these entries are how they are amended.

## 1.1.0 — "SmolLM2-1.7B keeps to the action schema perfectly"

**Wrong.** `LEADERBOARD_AGENTS.md`, `docs/PAPER.md`, `QUALITY.md`, the README and the 1.1.0 release notes
reported SmolLM2-1.7B as fully schema-compliant (0 invalid actions in 450), and drew from that the conclusion
that "compliance and judgement are separate abilities".

**Right.** 85 of its 450 actions omit both `rewrap_to` and `rewrap_count`, which `ACTION_SCHEMA` lists as
required. Strict conformance is 365/450 = 81.1%. What was reported as compliance was acceptance by `validate`,
which fills those two fields in and does not reject the action.

**How it was found.** An independent reviewer recounted the stored decision logs against the published schema
and reported 156 / 0 / 2 / 85 strict violations for the four runs. Recounting them here reproduced all four
figures exactly; `scripts/audit_agents.py` now does this on every run, and `tests/test_conformance.py` pins it.

**Does a score change?** No. Scoring used `validate` and still does, so every published number stands. What
changes is the characterisation. The 85 decisions are not "the model chose not to re-wrap": the harness chose
that for it, and the log cannot say what the model meant. The broader conclusion survives in weakened form —
SmolLM2 is accepted by the harness as often as any model and still chooses plain X25519 in 391 of 450
decisions — but it can no longer be supported by a claim of perfect compliance.

## 1.1.0 — protocol figures quoted in the README

**Wrong.** The README said 87% / 52% / 27% for the first-try rate at 3% loss; `STRESS_PROTOCOL.md` said
0.88 / 0.52 / 0.25 for the same quantity.

**Right.** After the reproducibility defect below was fixed and the tables regenerated: 0.88 / 0.52 / 0.26.

**How it was found.** The same review. Two causes, now separated: the prose was written from an earlier run and
not updated when the table was regenerated, and until this release the protocol track seeded its random streams
from Python's `hash()`, which is randomised per process — so the numbers also moved between runs. Both are
fixed: streams are digest-derived (`core.stable_seed`), every generated document carries an input digest, and
`tests/test_documents_agree.py` fails if the prose and the table disagree again. A third cause, found only
when CI ran the new staleness check against the fixed tree: the measured ECDSA signature size was taken from a
single DER-encoded probe and so varied between 70 and 72 bytes per run. It is now the worst case over 64
probes. No published figure changes.

## 1.1.0 — "safe from year Z" read as a statement about every year

**Imprecise.** The README defined the headline as "earliest break year with no failure in any condition", which
reads as a claim about all years. Both stress grids step in two-year rungs.

**Right.** "Of the years tested, the earliest Z such that no tested year at or after Z fails in any condition."
Years between rungs were never tried. `core.threshold_detail` now reports the bracket, whether the value is
censored at either end of the grid, and whether failure is downward-closed; where it is not, the threshold is
not a summary of the curve and the curve has to be read.

## Unreleased — result files cited by the documents were not in the repository (PAL-20)

**Wrong.** `FACTOR_SENSITIVITY.md`, `INTEGRITY_THEORY.md`, `INTEGRITY_AUDIT.md`, `RESEARCH_STATUS.md` and
`HANDOVER.md` point to `results/pal15.json`, `results/pal16.json` and `results/pal19.json`. None of the three
was ever pushed. `.gitignore` excluded the directory (`results/`), and git does not apply a `!results/...`
exception inside an excluded directory, so the files existed only on the machine that generated them. The
interim report that described PAL-12..18 as complete did not catch this.

**Right.** The pattern is `results/*`, the three files are tracked, and CI recomputes each one in a scratch
copy and compares it with the committed file (`scripts/check_results.py`). Regenerated, all three are
byte-identical to the local files the documents were written from. No number changes.

**How it was found.** The Research Lead's review requested the files and got 404.

## Unreleased — the PAL-16 recheck had stopped testing the conditions it named

**Wrong.** `scripts/pal16.py` drew each condition's renewal order with `rng.choice(integrity_oracle.ORDERS)`.
Adding `newest-first` to `ORDERS` changed that draw and every draw after it, so "0 disagreements on the original
6,000 conditions" was being computed on 6,000 other conditions: none of the 9 recorded disagreement draws was in
the sample any more.

**Right.** The sampler pins its own two orders, a test asserts that all 9 recorded draws are reproduced, and the
recheck has been rerun on the intended samples: 0 of 6,000 and 0 of 200,000. The counts are the same; the claim
is now about the conditions it says it is about.

**How it was found.** While making the artifacts reproducible for the entry above.

## Unreleased — "up to 100 of 150 records" as the size of the renewal-order effect

**Misleading.** `INTEGRITY_THEORY.md` reports the largest gap between oldest-first and the optimum as 70 records under
`on-warning` and 100 under `deadline-5`, and the interim report quoted both as the size of the effect.

**Right.** Both numbers are correct for the model as implemented. All 100, however, are records created after the break
under the already broken algorithm, served ahead of records that could no longer be helped. For records created before
the break the maximum is 70 under either policy, and 72% of the net `deadline-5` gain is post-break
(`docs/BORN_BROKEN_AUDIT.md`). The pre-break figure is the one to quote.

**How it was found.** The Research Lead asked for the ingestion models to be separated (PAL-21).

## Unreleased — "about 9–10 points" without the name of the average (PAL-29)

**Underspecified.** `RESEARCH_STATUS.md` and the P0 report gave the advantage of newest-first over oldest-live-first as
"about 9–10 points of at-risk continuity".

**Right.** 9.38 (`on-warning`) and 9.71 (`deadline-5`) points are macro averages over 2,520 environments. The micro
averages over 170,640 at-risk records are 6.75 and 6.98, and the median environment has a difference of 0. Both averages
are correct and they answer different questions; see `docs/ESTIMANDS.md`.

## Unreleased — `deadline-5` described as a fixed calendar policy (PAL-30)

**Misleading.** The name `deadline-5` suggests renewal from year 5 regardless of warning. With external readiness as
defined in PAL-19 and PAL-21 it starts at `max(5, z - lead + lag)`, so it depends on the break year and the warning lead.
`INTEGRITY_THEORY.md` and `BORN_BROKEN_AUDIT.md` already said so; how much it changes the comparison had not been measured.

**Right.** Comparisons of `deadline-5` with `on-warning` are comparisons under warning-dependent service readiness. With
a service ready by year 3, a true year-5 calendar policy gets 46.8% macro at-risk continuity against 32.9% for
`on-warning`, where `deadline-5` gets 24.0% (`docs/TEMPORAL_RESOLUTION.md` section 3). No recorded number changes.

## Unreleased — "the information needed is size" stated too broadly (PAL-32)

**Overstated.** The P1-A report read the success of the size-aware rules as showing that object size is the information
a planner needs.

**Right.** On the synthetic PAL-31 archives, under the byte model, a ratio rule with size alone recovers most of the
gain of that policy class (+15.7 points over no information). Under the record model size is worth nothing, under high
fixed per-object cost it is worth close to nothing, and under a byte-weighted utility smallest-first is a bad rule. See
`INFORMATION_SETS.md` and `EMPIRICAL_CALIBRATION.md`. No recorded number changes.

## Unreleased — "a single size-aware rule is within 0.4 points" (PAL-35)

**Underspecified.** `RESEARCH_STATUS.md`, `NOVELTY_MATRIX.md` and the P1-A report gave this without naming the rule or
the statistic.

**Right.** It holds for the *cost-aware* rule, which uses expiry dates and training break times as well as size, and it
is a statement about the *mean* (0.01, 0.37 and 0.39 points under the byte, record and batch models). Archive-level
losses reach 5.4 points. Smallest-live-first, which uses size only, is 0.44, 1.62 and 1.76 points behind on average and
up to 10.6 behind in a single archive. See `ROBUSTNESS_AUDIT.md`.

## Unreleased — the 13.94-point loss quoted without its normalization (PAL-33)

**Underspecified.** PAL-31 scales every model so that a full pass takes 4 time units. 13.94 is a loss at equal
normalized pass time on synthetic archives. It is not a loss predicted for an archive of given size on given hardware.
See `NORMALIZATION_AUDIT.md`.

## Unreleased — PAL-31's batch "offline optimum" was not optimal (PAL-34)

**Wrong.** `scripts/pal31.py` computes a clairvoyant reference that submits all at-risk records and flushes a batch only
when it is full or the list ends. A planner that knows the break time can end its list early and commit a partial batch.

**Right.** On the same archives and break times the optimum is 66.40%, against 64.99% recorded: 1.40 points higher on
average and up to 3.10. The batch entries `offline_optimum` and `gap_best_in_class_to_offline_points` in
`results/pal31.json` are affected. No comparison between planners uses them. The recorded file is left unchanged; the
corrected values are in `results/pal34.json`. See `BATCH_AUDIT.md`.

## Unreleased — scope of the size-dependent results (PAL-37)

**Unscoped.** Several documents discuss ordering of "evidence renewal" when presenting byte-model results.

**Right.** In RFC 4998 only hash-tree renewal reads the data objects. Timestamp renewal does not, so results driven by
object size do not apply to it. See `OPERATIONAL_RELEVANCE.md`.

## Unreleased — early-start arms ignored creation times (PAL-40)

**Wrong code, unaffected results.** `scripts/pal31_calibrated.py` started processing before the warning without checking
that the objects existed yet (up to 33% of objects in a cell). Recomputed with creation times respected, all 60 cells
give the same early-start gains, because those archives always had older work to do. For archives created mostly inside
the early-start period the old arithmetic overstates the gain, up to tenfold in a constructed case. See
`INTERVENTION_SEMANTICS.md`. No recorded number changes.

## Unreleased — ordering results stated without the commitment structure (PAL-42)

**Unscoped.** Documents and reports through Directive 5.2 gave gains from renewal order (smallest-first and others) for
hash-tree renewal without stating that they assume new evidence is committed per object. BSI TR-03125 describes one tree
and one timestamp for the whole archive, under which those gains are 0 (deletions aside). The computations are unchanged;
their scope is narrower. See `EVIDENCE_COMMITMENT.md`.

## Unreleased — platform-dependent tie-breaking in size-correlated deadlines

In scenarios B and C, `pal31_calibrated.deadlines` assigns deadlines by the rank of the file size, computed with numpy's
default (unstable) sort. The order among equal sizes depends on the CPU, so `results/pal31_calibrated.json` reproduces
to 1e-9 on some machines and differs on others by up to about 0.02 points (seen on two GitHub runners at the same
commit: one passed, one failed). The published script and file are left unchanged. `check_results.py` compares the
scenario B and C cells of that file to 0.1 and everything else as before. PAL-40 and PAL-45 break ties by file
position and are compared at full precision. Numbers from those cells that are quoted to one decimal can move in that decimal. No conclusion depends on this.

## Unreleased — TR-03125 read as mandating a single commitment (PAL-48)

**Overstated.** Documents and the report of Directive 5.3 described TR-03125 hash-tree renewal as one tree and one closing
timestamp for the whole archive, and listed that structure as required by the guideline. The text requires re-hashing all
covered objects and speaks of one or several hash trees. Whole-archive commitment is now presented as a limiting case
motivated by the guideline. No computation changes. See `STANDARDS_INTERPRETATION.md`. (The PAL-42 entry above is kept as
written.)

## Unreleased — random unit order quoted from a single draw (PAL-49)

**Unrepresentative.** For fixed units (PyPI projects, host profile, lambda = 2) a random unit order was reported to protect
25.0% of objects, against 95.2% for ordering by processing time per file. 25.0% was one draw. Over 2,000 unit orders the
mean is 47.7% and 95% of orders lie between 12.3% and 84.6%. `results/pal42.json` is unchanged and correct for that draw.
See `REFERENCE_ORDER_AUDIT.md`.

## Unreleased — the 0.1 comparison tolerance was not unit-safe (PAL-50)

**Weak check, now removed.** The tolerance introduced for scenario B and C cells of `pal31_calibrated.json` was applied to
every float in those cells, including utilities stored as fractions, so an error of up to 10 percentage points in such a
field would have passed CI. The cause of the original mismatch is now identified: it reproduces on one machine by
disabling AVX-512 in numpy, and it is a change of input assignment (tied sizes), not rounding. The historical file is
frozen by digest, `results/pal31_calibrated_v2.json` replaces it for new work, and tolerances are by unit. See
`RESULT_TOLERANCES.md`. The largest change in any cell's mean smallest-first gain between the two files is 0.0006 points.
