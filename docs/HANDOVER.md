# Handover

For the next implementer. Last updated 2026-12-16 (PR 8). Read `docs/RESEARCH_STATUS.md` first for what is and is not
claimed.

## Setup

```bash
git clone https://github.com/QUODVIS-Inc/palimpsest && cd palimpsest
python3 -m pip install -r requirements.lock     # must be visible to the interpreter the sandbox tests spawn
python3 -m pytest -q
python3 scripts/check_stale.py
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
| Prior work | — | `docs/RELATED_WORK.md`, `docs/NOVELTY_MATRIX.md`, `references.bib` |
| Past errors | — | `docs/ERRATA.md` |

## Invariants

* Generated reports carry an input digest. After changing an input, regenerate the report with the command in its
  Provenance section; do not edit the report. `scripts/check_stale.py` is a CI gate.
* Split manifests are recomputed in CI (`check_stale.manifest_errors`).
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

1. **Scope the capacity model against a real workflow.** Find a documented process in which renewal is per record
   (hash-tree renewal over cold storage is the obvious candidate) and published throughput figures. Without this,
   the integrity results have no external anchor.
2. **Heterogeneous retention and two breaks.** Theorem I3 fails to apply in both. Look first for the smallest
   counterexample with the exhaustive optimiser in `tests/test_integrity_theory.py`, then decide which policies to study.
3. **Integrated C/I/A model (planned PR 9).** Shared per-record capacity split between re-encryption and renewal,
   Pareto front of exposure against retained evidence. Not started.
4. **Unseen-condition confirmation** for the factor-sensitivity and renewal-order numbers, registered before running.
5. Re-read what PAL-17 could not: LINCOS proofs, RFC 3161, RFC 4810, ETSI normative text.
