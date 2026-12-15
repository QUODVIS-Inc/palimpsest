# Errata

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
