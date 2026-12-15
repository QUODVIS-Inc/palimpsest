# PR 1 — Correcting the measurements before drawing conclusions

This PR answers PAL-01 to PAL-05 of the external review of 1.1.0. It changes measurements and documentation
only. No hypothesis is tested here, no conclusion about the benchmark's value is drawn, and no release is cut.
The 1.1.0 tag and its Zenodo record stand as published; corrections to what they claim are in `docs/ERRATA.md`.

Every figure the review reported was recounted here independently before anything was changed. All of them
reproduced exactly. They are listed below with the recount, because a review whose numbers check out is worth
more to a later reader than a summary of it.

## PAL-01 Reproducibility of the protocol track

**Defect.** `protocol.handshake` seeded its random stream from `hash(cfg.name) ^ seed ^ hash(tuple(cond))`.
Python randomises `hash()` for `str` per process (PEP 456), so the protocol tables moved between runs. This
contradicted `REPRODUCE.md`, which promised byte-identical output at a fixed commit and backend. The stream
also depended on a display label, and XOR lets different (config, condition, attempt) triples share a stream.

**Reproduced.** First-try count for `classical` at 3% loss, 50 ms, 1500-byte MTU, 300 attempts:
266 / 265 / 266 under `PYTHONHASHSEED` 0 / 1 / 2. A digest over a 42-cell slab of the grid differed on all
three. (The reviewer's own extraction, on a different condition, gave 271 / 265 / 264.)

**Change.** `core.stable_seed` derives a 64-bit seed by BLAKE2b over a canonical JSON rendering of its parts,
with a `STREAM_VERSION` inside the digest. Parts are mixed through one digest rather than XORed. The protocol
track keys its stream on `HandshakeConfig.stream_identity(peer_pq)` — what is actually negotiated — instead of
`cfg.name`. Which streams are shared, and why, is documented at the definition: the same attempt index under
the same condition is reused across configs on purpose, so configs are compared on paired draws.

**Acceptance.** `tests/test_streams.py`, 15 tests. The grid digest is pinned and recomputed in subprocesses
under `PYTHONHASHSEED` 0, 1, 2 and `random`; CI runs the file three more times under fixed seeds. Renaming a
config leaves its numbers unchanged. The first-try rate is checked against the analytic value
(1 − p)^n at five loss levels over 4,000 attempts each, within four standard errors — the simulator now agrees
with the closed form it should satisfy. All protocol tables regenerated.

**A second source of drift, found by the fix.** With the streams pinned, CI still disagreed with the local
tree. The cause was in the measured sizes, not the streams: an ECDSA signature is DER-encoded and is 70, 71 or
72 bytes depending on whether the random `r` and `s` have a high bit set, and `SIZES` took one probe per
algorithm at import. So a constant the whole track depends on differed on every run, and could have moved a
packet count at an MTU boundary. `_sizes` now takes the worst case over 64 probes — what a party must be able
to carry, and reproducible. Fixed-size algorithms are unaffected. The tables do not move: `ecdsa-p256` goes
from 70-72 to 72 bytes, which crosses no packet boundary at any MTU in the grid.

**Effect on results.** The first-try table moves by up to 4 points. At 3% loss: `classical` 0.88,
`full-pq` 0.52, `full-pq-slh-dsa` 0.26. No ordering changes; the qualitative claim — a hash-based certificate
signature is the expensive case, suppressing the chain recovers nearly all of it — is unchanged.

## PAL-02 Action semantics

**Defect.** `agents.validate` and `ACTION_SCHEMA` are different contracts. The schema requires
`new_records_kem`, `rewrap_to` and `rewrap_count` and forbids extra keys; `validate` requires only the first,
defaults the other two, ignores extra keys and coerces `1.9` to `1`. Only `validate` was recorded, so its
verdict was published as "schema compliance".

**Reproduced**, over all 1,800 stored decisions:

| run | decisions | rejected by the harness | fails the published schema | strict rate | applied `x25519` | mean exposed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-0.5B, free | 450 | 156 | 156 | 65.3% | 449 | 0.707556 |
| Qwen2.5-0.5B, constrained | 450 | 0 | 0 | 100.0% | 429 | 0.705778 |
| Qwen2.5-1.5B, free | 450 | 2 | 2 | 99.6% | 16 | 0.223556 |
| SmolLM2-1.7B, free | 450 | 0 | **85** | 81.1% | 391 | 0.675111 |

Every figure matches the review. SmolLM2's 85 failures are all the same shape: `rewrap_to` and `rewrap_count`
omitted together. Qwen2.5-1.5B's 2 are replies that held no JSON.

**Change.** `agents.strict_errors` implements the schema as published and classifies failures;
`agents.conformance` records each stage separately — parsed, strict-valid, accepted, defaulted, requested
count, clipped, fallback, applied — and `agent_stats` reports all of them. `validate` is untouched and scoring
still uses it, so every published score remains comparable. `scripts/audit_agents.py` writes `AGENT_AUDIT.md`.

**Does any applied action change?** No. The recount changes what is reported, not what was run, so no
trajectory was rerun. This is deliberate: reclassifying an action would change the archive's state and every
later observation, which would make the new numbers incomparable with 1.1.0 without re-inference.

**Acceptance.** `tests/test_conformance.py`, 19 tests: missing fields one at a time, extra keys, floats,
booleans, negative and out-of-range counts, unknown algorithm names, unparsed replies, non-objects, and a
recount of all four stored runs against the figures above.

**Effect on results.** No score changes. The claim "SmolLM2 keeps to the action schema perfectly" is withdrawn
(`docs/ERRATA.md`). The weaker reading survives: SmolLM2 is accepted as often as any model and still chooses
plain X25519 in 391 of 450 decisions.

## PAL-03 Provenance

**Defect.** The README quoted 87% / 52% / 27% where `STRESS_PROTOCOL.md` gave 0.88 / 0.52 / 0.25. Two causes:
the prose was not regenerated with the table, and PAL-01 moved the numbers between runs.

**Change.** Every generated document now ends with a Provenance section: the producing commit, whether the
tree was dirty, engine and stream versions, the exact regeneration command, and an input digest over the
source of the modules that produce it and the constants that parametrise it. `scripts/check_stale.py`
recomputes each digest and fails if a document was not regenerated after its inputs changed; it runs in CI and
costs no experiment time. `tests/test_documents_agree.py` parses the table of record and fails if the README
prose disagrees with it.

**Acceptance.** `python scripts/check_stale.py` exits 0 on a clean tree and 1 on a stale document; the README
figures are now read out of the table by a test rather than copied by hand.

## PAL-04 Paired analysis

**Reproduced.** Pairing the free and constrained 0.5B runs on (pack, scenario): 15 paired trajectories, none
unpaired. Means 0.707556 and 0.705778, difference −0.001778. Constrained is better in 2, worse in 1, identical
in 12. All three differences are in `medical-jp`: `sup-adverse` 1.0000 → 0.9333, `sup-fallback` 1.0000 →
0.9400, `sup-exploratory-pq-flaw` 0.0800 → 0.1800.

**Change.** `scripts/audit_agents.py` publishes every paired difference unrounded, with the counts of better,
worse, tied and unpaired. `AGENT_AUDIT.md` states the unit of analysis: 5 scenarios × 3 packs = 15
trajectories of 30 serially dependent yearly decisions. The 450 decisions are not 450 independent
observations, and nothing resamples individual years.

**Effect on discussion.** The 1.1.0 reading — "rerunning under constraint left the score unchanged at 0.71,
so the check confirmed the earlier result" — is withdrawn as stated. Two means that round to 0.71 are not
equivalence. What the data support: 12 of 15 trajectories are identical, the three that differ nearly cancel,
and with 15 paired units a difference this small is not separable from none. Constraint also changed which
actions were taken, so the difference is not a pure formatting effect either. The honest statement is that
this run does not resolve it.

## PAL-05 Thresholds

**Defect.** Both stress grids step in two-year rungs (2, 4, … 30). The README defined *safe from* as "earliest
break year with no failure in any condition", which reads as a claim about every year.

**Change.** The definition is now "of the years tested, the earliest Z such that no tested year at or after Z
fails in any condition", in the README and at the head of both stress documents.
`core.threshold_detail` returns, alongside the value, the levels tested, the step, the bracket (last failing
rung, value] inside which the true threshold lies, whether the value is censored at either end of the grid,
and whether failure is downward-closed — a threshold summarises the curve only when it is.

**Acceptance.** `tests/test_thresholds.py`, 8 tests, including a synthetic outcome that fails only in year 7:
the two-year grid reports "safe from 2" and a yearly grid reports 8. That is the size of the error the rung
spacing can hide, and it is why the value is now qualified rather than widened.

## What this PR does not do

It does not test whether the benchmark detects exposure that a deadline rule misses (H1), whether detection
improves policy choice (H2), or whether any effect transfers (H3). It does not address PAL-06 — whether a
fixed always-hybrid policy makes the agent task trivial — which is PR 2. It draws no conclusion about whether
the benchmark is worth publishing.

## Tests

307 pass, up from 265: 15 for streams, 19 for conformance, 8 for thresholds, 5 for document agreement, and the
265 that guard the released behaviour, all unchanged.
