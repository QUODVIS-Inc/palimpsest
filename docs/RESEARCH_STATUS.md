# Research status

Last updated 2026-12-16 (Directive 6.0: PAL-48 to PAL-52; all exploratory). For the short paper start at `PAPER_EVIDENCE.md`. One page: what is established, at what strength, and
what is not.

**Read first.** Results about renewal *order* assume that new evidence becomes usable per object, per unit or per batch. If
it becomes usable for the whole archive at one commitment event, reordering objects changes nothing under the assumptions
in `COMMITMENT_PROPOSITION.md`. Whole-archive commitment is a limiting case motivated by BSI TR-03125, not a structure the
guideline is shown to mandate (`STANDARDS_INTERPRETATION.md`).

## Established in the model

| Claim | Kind of evidence | Where | Reproduce |
| --- | --- | --- | --- |
| What reordering is worth depends on when evidence is committed: at lambda = 2 on observed sizes, +47 points on average over 2,000 size-independent reference orders with per-object commitment or batches of 1,000 (`docs/REFERENCE_ORDER_AUDIT.md`), and exactly 0 with one commit for the whole archive | **Exploratory** semi-synthetic runs + elementary argument + a counterexample for the deletion exception | `docs/EVIDENCE_COMMITMENT.md`, `results/pal42.json` | `python scripts/pal42.py` |
| With measured read+hash speed and no renormalisation, the 41,000-file sample needs about 2 minutes and ordering is worth 0; double-digit gains need roughly 10^7 objects with a 1-hour window or 10^9 with a week | **Exploratory**; sizes observed or resampled, one host measured | `docs/PHYSICAL_CALIBRATION.md`, `results/pal39.json` | `python scripts/pal39.py` |
| The best order for objects, for bytes and for complete groups is a different order | **Exploratory**, six orders, one sample | `docs/OBJECTIVE_DEPENDENCE.md`, `results/pal43.json` | `python scripts/pal43.py` |
| Size-dependent share and lambda do not determine the gain of smallest-first: at the same values it is +46 on observed sizes, +10 on uniform sizes, 0 on constant sizes | **Exploratory**, counterexamples | `docs/REGIME_MAP.md`, `results/pal45.json` | `python scripts/pal45.py` |
| Always-hybrid is dominant for an exposure-only objective, under A1–A4 | Proof, with counterexamples for dropped assumptions | `docs/THEOREM.md` | `python -m pytest tests/test_theorem.py` |
| The integrity closed form equals the event replay | Proof (Theorem I1) + 0/6,000 and 0/200,000 random checks | `docs/INTEGRITY_THEORY.md`, `results/pal16.json` | `python scripts/pal16.py` |
| Savable records under a single break are given by a min-cut over release years; `C·W/N >= 1` is not sufficient | Proof + replay checks + explicit counterexample | `docs/INTEGRITY_THEORY.md` Theorem I2 | `python -m pytest tests/test_integrity_theory.py` |
| Newest-first renewal is optimal for one break and a common retention period, without knowing either | Proof + exhaustive search + enumerated conditions | `docs/INTEGRITY_THEORY.md` Theorem I3, `results/pal19.json` | `python scripts/pal19.py` |
| With different retention periods, latest-expiration-first is optimal for every break year at once (pre-break records, unit cost, unit value); newest-first is not | Proof (an application of Gale 1968) + 325,376 exhaustive instances + counterexamples for dropped assumptions | `docs/HETEROGENEOUS_RETENTION.md` Theorem I4, `results/pal23.json` | `python scripts/pal23.py` |
| On the PAL-19 grid, the gain of newest-first over oldest-first for records created **before** the break is about 14,300–14,700 records net (max 70 of 150); gains for records created after the break depend on ingesting them under the broken algorithm and vanish against a queue that drops unrecoverable records | Full enumeration, four ingestion models | `docs/BORN_BROKEN_AUDIT.md`, `results/pal21.json` | `python scripts/pal21.py` |
| With unequal renewal costs, latest-expiration-first stays optimal if longer-kept records are not costlier; without that no order is optimal for every break time | Elementary proof + checks against all orders + counterexamples; no novelty claimed | `docs/RESOURCE_MODELS.md` Theorem I5, `results/pal24.json` | `python scripts/pal24.py` |
| A one-year time step changes the protected share by 6–24 points on average, depending only on the rounding convention, on a synthetic distribution of scenarios | Comparison with the exact continuous-time count | `docs/TEMPORAL_RESOLUTION.md`, `results/pal30.json` | `python scripts/pal30.py` |
| Choosing a renewal order as if every record cost the same loses 13.9 points on average (at equal normalized pass time) when cost depends on size; the fixed cost-aware rule is within 0.4 points of the matched choice on average, smallest-first within 1.8 | **Exploratory**, 400 synthetic archives, design fixed before the run | `docs/MODEL_MISSPECIFICATION.md`, `results/pal31.json` | `python scripts/pal31.py` |
| Selecting an order per archive adds 0.009 points over always using the cost-aware rule (byte model) | **Exploratory**, best fixed rule chosen on separate development archives | `docs/VALUE_OF_INFORMATION.md`, `results/pal38.json` | `python scripts/pal38.py` |
| With observed file sizes and a measured read+hash cost, smallest-first beats LEF by 0 points when the window covers the pass and by 7–87 points when the window is half the pass, depending on the simulated retention scenario; with 200 ms fixed cost per object the gain is between −2.5 and 3.5 points | **Exploratory**, 60 predeclared cells; sizes observed (PyPI), deadlines simulated | `docs/EMPIRICAL_CALIBRATION.md`, `results/pal31_calibrated.json` | `python scripts/pal31_calibrated.py` |
| "No ranking reversal between record and batch models" is a consequence of constant per-record time; with size-dependent processing or fixed evidence groups reversals are common | Structural argument + recomputation on the PAL-31 archives | `docs/BATCH_AUDIT.md`, `results/pal34.json` | `python scripts/pal34.py` |
| The ranking "lead explains more variance than capacity" depends on the factor levels | Full enumeration | `docs/FACTOR_SENSITIVITY.md` | `python scripts/pal15.py` |

## Established about the artefact only

| Claim | Where |
| --- | --- |
| The confidentiality simulator can declare 56/840 (all sets) and 12/560 (confirmation set) environment–policy pairs; `representable` has errors in both directions | `docs/REPRESENTABILITY.md` |
| Registered tests H1, H2, H4–H6 and their verdicts | `H1.md`, `H2.md`, `H456.md`, `docs/FINDINGS.md` |

## The three research questions

| Question | Verdict | Basis | What is missing |
| --- | --- | --- | --- |
| RQ1. Can risks that a simple evaluation misses be detected? | **Partially supported** | In the model: loss at utilisation one (I2.2), loss from renewal order (PAL-21, pre-break) | No case in a real archive. Where the closed form gives the same answer, no credit goes to simulation |
| RQ2. Does the added information lead to better migration policies? | **Partially supported** | In the model, for per-record unit-cost renewal: ordering by retention end date is optimal and needs no break forecast (I4). Against oldest-live-first, newest-first adds 9.4–9.7 points of at-risk continuity as a macro average and 6.8–7.0 as a micro average on one grid; the median environment gains nothing (`docs/ESTIMANDS.md`) | The setting is narrow (PAL-22); unequal cost and value break it; no calibration |
| RQ3. Do the effects replicate beyond conditions chosen by the designers? | **Not tested** | Theorems hold on their stated class, which is not the same thing. All grids were chosen by this project | A registered held-out test (PAL-26; protocol proposed in `docs/EMPIRICAL_CALIBRATION.md`, not run); deadlines from a real archive |

## Not established

* Anything about a real preservation archive. Sizes from a package index and timings from one VM have been added; no
  retention or renewal deadline is observed (`docs/PARAMETER_PROVENANCE.md`, `docs/DATA_SEARCH_LOG.md`).
* That archive operators can or do choose a renewal order (`docs/OPERATIONAL_RELEVANCE.md`). Size-dependent results
  apply to hash-tree renewal, not to timestamp renewal.
* That a per-record renewal capacity binds in practice. For signature-side renewal of an ERS archive it need not, and
  the headline grids break a signature algorithm (`docs/RENEWAL_SEMANTICS.md`).
* Results for several breaks or successor algorithms that break.
* Any joint confidentiality–integrity–availability result. The integrated model has not been built.
* Novelty beyond "not found in the sources read". The scheduling results are classical.
* Independent replication by a third party. All code comes from one project.

## Publication gates

| Gate | Status | Blocking item |
| --- | --- | --- |
| 1. Correctness and reproducibility | **Partial** | Cited artifacts tracked and recomputed in CI; no third-party run; stored agent runs predate the PAL-18 fix |
| 2. Theoretical contribution | **Partial** | Proved for one break, unit cost and value; the mathematics is classical |
| 3. Empirical and external validity | **Fail** | Partial calibration only (non-archival sizes, one host); no observed deadlines, no real workflow, no held-out confirmation |
| 4. Positioning and manuscript | **Partial** | Primary sources read with stated exceptions; no systematic search; no manuscript in the repository |

Preprint and submission: **hold**.
