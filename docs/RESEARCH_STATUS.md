# Research status

Last updated 2026-12-16 (PR 8). One page: what is established, at what strength, and what is not.

## Established in the model

| Claim | Kind of evidence | Where | Reproduce |
| --- | --- | --- | --- |
| Always-hybrid is dominant for an exposure-only objective, under A1–A4 | Proof, with counterexamples for dropped assumptions | `docs/THEOREM.md` | `python -m pytest tests/test_theorem.py` |
| The integrity closed form equals the event replay | Proof (Theorem I1) + 0/6,000 and 0/200,000 random checks | `docs/INTEGRITY_THEORY.md`, `results/pal16.json` | `python scripts/pal16.py` |
| Savable records under a single break are given by a min-cut over release years; `C·W/N >= 1` is not sufficient | Proof + replay checks + explicit counterexample | `docs/INTEGRITY_THEORY.md` Theorem I2 | `python -m pytest tests/test_integrity_theory.py` |
| Newest-first renewal is optimal for one break and a common retention period, without knowing either | Proof + exhaustive search on small instances + 6,480 enumerated conditions | `docs/INTEGRITY_THEORY.md` Theorem I3, `results/pal19.json` | `python scripts/pal19.py` |
| The ranking "lead explains more variance than capacity" depends on the factor levels | Full enumeration | `docs/FACTOR_SENSITIVITY.md` | `python scripts/pal15.py` |

## Established about the artefact only

| Claim | Where |
| --- | --- |
| The confidentiality simulator can declare 56/840 (all sets) and 12/560 (confirmation set) environment–policy pairs; `representable` has errors in both directions | `docs/REPRESENTABILITY.md` |
| Registered tests H1, H2, H4–H6 and their verdicts | `H1.md`, `H2.md`, `H456.md`, `docs/FINDINGS.md` |

## Not established

* Anything about a real archive. Every parameter is chosen; none is calibrated.
* That a per-record renewal capacity is the binding constraint in practice. For timestamp renewal under RFC 4998 it
  generally is not, because renewal is batched (`docs/RELATED_WORK.md` section 2).
* Results for several breaks, successor algorithms that break, or heterogeneous retention periods.
* Any joint confidentiality–integrity–availability result. The integrated model has not been built.
* Novelty beyond "not found in the sources read". No systematic search has been done.
* Independent replication. All code, including the "independent" oracles, comes from one project.

## Publication gates

| Gate | Status | Blocking item |
| --- | --- | --- |
| 1. Correctness and reproducibility | **Partial** | Known defects fixed and CI-checked; no third-party run; stored agent runs predate the PAL-18 fix |
| 2. Theoretical contribution | **Partial** | Proved for one break and common retention; mathematics is elementary; heterogeneous case open |
| 3. Empirical and external validity | **Fail** | No calibrated parameters, no real workflow, no unseen-condition confirmation of the new integrity results |
| 4. Positioning and manuscript | **Partial** | Primary sources re-read (with stated exceptions); no systematic search; no manuscript in the repository |
