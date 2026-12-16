# Handover

For the next implementer. Last updated 2026-12-16 (Directive 5.3). Read `docs/RESEARCH_STATUS.md` first for what is and is not
claimed.

## Setup

```bash
git clone https://github.com/QUODVIS-Inc/palimpsest && cd palimpsest
python3 -m pip install -r requirements.lock     # must be visible to the interpreter the sandbox tests spawn
python3 -m pip install numpy matplotlib         # for pal15 and pal31; PAL-31's tests are skipped without numpy
python3 -m pytest -q
python3 scripts/check_stale.py
python3 scripts/check_results.py                # recomputes results/pal*.json in a scratch copy, about 2-3 min
```

The sandbox tests start a child `python3 -I`. If dependencies are installed only in a virtualenv that the child
cannot see, six sandbox tests fail for that reason alone.

## Map

| Area | Code | Generated or written result |
| --- | --- | --- |
| Confidentiality simulator and stress grid | `palimpsest/conf.py`, `palimpsest/stress.py` | `STRESS.md` |
| Confidentiality oracle, rules, selectors | `palimpsest/oracle.py`, `rules.py`, `selectors.py`, `envs.py` | `H1.md`, `H2.md`, `docs/REPRESENTABILITY.md` |
| Integrity benchmark | `palimpsest/schemes.py`, `runner.py`, `stress_integrity.py` | `STRESS_INTEGRITY.md` |
| Integrity oracle and closed form | `palimpsest/integrity_oracle.py` | `docs/INTEGRITY_THEORY.md`, `docs/INTEGRITY_AUDIT.md` |
| Factor sensitivity | `scripts/pal15.py` | `docs/FACTOR_SENSITIVITY.md`, `results/pal15.json` |
| Renewal order | `scripts/pal19.py` | `results/pal19.json` |
| Records created after the break | `scripts/pal21.py` | `docs/BORN_BROKEN_AUDIT.md`, `results/pal21.json` |
| Heterogeneous retention | `scripts/pal23.py` | `docs/HETEROGENEOUS_RETENTION.md`, `results/pal23.json` |
| Estimands for the renewal-order effect | `scripts/pal29.py` | `docs/ESTIMANDS.md`, `results/pal29.json` |
| Resource-sensitive renewal (profiles A/B/C) | `palimpsest/resources.py`, `scripts/pal24.py` | `docs/RESOURCE_MODELS.md`, `results/pal24.json` |
| Time resolution, readiness, awareness | `scripts/pal30.py` | `docs/TEMPORAL_RESOLUTION.md`, `results/pal30.json` |
| Resource-model misspecification (exploratory) | `scripts/pal31.py`, `scripts/pal31_controls.py` | `docs/MODEL_MISSPECIFICATION.md`, `results/pal31*.json` |
| Information sets, tails, false-safe audit, physical units | `scripts/pal32.py`, `pal33.py`, `pal35.py`, `pal36.py` | `docs/INFORMATION_SETS.md`, `NORMALIZATION_AUDIT.md`, `ROBUSTNESS_AUDIT.md`, `PREDICTION_METRICS.md` |
| Observed sizes and host measurements | `scripts/pal25_fetch_pypi.py`, `pal25_measure.py` (network / timing, run by hand), `pal25.py` (deterministic) | `data/pypi_sample/`, `data/measurements/`, `docs/DATA_SEARCH_LOG.md`, `results/pal25.json` |
| Calibrated re-evaluation | `scripts/pal31_calibrated.py` | `docs/EMPIRICAL_CALIBRATION.md`, `results/pal31_calibrated.json` |
| Batch audit, value of information | `scripts/pal34.py`, `scripts/pal38.py` | `docs/BATCH_AUDIT.md`, `docs/VALUE_OF_INFORMATION.md` |
| Regime study, Directive 5.3 (exploratory) | `scripts/regime.py`, `pal39.py` to `pal45.py`, `scripts/figures53.py`, `tests/test_directive53.py` | `docs/DIRECTIVE53_DESIGN.md` (read first), `EVIDENCE_COMMITMENT.md`, `PHYSICAL_CALIBRATION.md`, `INTERVENTION_SEMANTICS.md`, `OBJECTIVE_DEPENDENCE.md`, `REGIME_MAP.md`, `docs/figures/d53/` |
| Unexecuted generalisation test | — | `docs/CONFIRMATION_PROTOCOL_DRAFT.md` (awaiting review; do not run before) |
| What operators can choose | — | `docs/OPERATIONAL_RELEVANCE.md` |
| Real renewal operations, parameter sources | — | `docs/RENEWAL_SEMANTICS.md`, `docs/PARAMETER_PROVENANCE.md` |
| Prior work | — | `docs/RELATED_WORK.md`, `docs/NOVELTY_MATRIX.md`, `references.bib` |
| Past errors | — | `docs/ERRATA.md` |

## Invariants

* Generated reports carry an input digest. After changing an input, regenerate the report with the command in its
  Provenance section; do not edit the report. `scripts/check_stale.py` is a CI gate.
* Split manifests are recomputed in CI (`check_stale.manifest_errors`).
* Result files that a document cites are committed and listed in `scripts/check_results.py`. After deliberately changing
  one, regenerate it and run `python scripts/check_results.py --write`.
* A recorded random sample must not draw from a list that code elsewhere can extend (see ERRATA, PAL-16 recheck).
* Do not sort record ids as strings. Both id formats contain an unpadded year; this has caused the same defect twice.
* Stored agent runs and leaderboard rows are historical data. Do not overwrite them with re-runs.
* Record a wrong published statement or number in `docs/ERRATA.md`; do not silently replace it.

## Restrictions from the research directive

No new release, tag change, force push, Zenodo or arXiv upload, submission, contact with external researchers, or
paid API/GPU use without the PI's decision. Hugging Face sync is on hold. No patient or personal data.

## A note on history

GitHub pull requests #1–#5 exist. The merge commits titled "Merge pull request #6" and "#7" were made locally and have
no corresponding GitHub pull request. Do not cite them as PRs.

The correctness review of 2026-12-16 (planned as "PR 8") is GitHub pull request **#6**, because that was the next free
number. It is unrelated to the local merge commit titled "#6".

## Next, in order

1. Research Lead decides the output (paper, short paper, technical report, stop).
2. Before any submission: a person with the current BSI TR-03125 M.3 PDF checks section 2.4.4 and section 4.8 end to end,
   and whether a version later than 1.3 is in force. See `STANDARDS_INTERPRETATION.md`.
3. If the generalisation test goes ahead, review and freeze `CONFIRMATION_PROTOCOL_DRAFT.md` first. PAL-26 as previously
   proposed was not adopted and must not be run as is.
4. The single most valuable new input would be a measured hash-tree renewal of an operating archive, with its commitment
   structure.
