# Report on the second review

Answers PAL-07 to PAL-11, H4 to H6, and Phase C. Every figure the review recounted independently was
reproduced here before anything was changed, and all of them matched.

No release was cut and no paper was submitted. The 1.1.0 tag and its Zenodo record are untouched.

## Phase A — PAL-07 to PAL-11

### PAL-07 — confusion matrices and the separation of errors

| rule | TP | TN | FP | FN | sensitivity | specificity | FNR | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `mosca` | 484 | 804 | 116 | 516 | 0.484 | 0.874 | 0.516 | 0.126 |
| `inventory` | 658 | 718 | 202 | 342 | 0.658 | 0.780 | 0.342 | 0.220 |
| `analytic` | 1000 | 920 | 0 | 0 | 1.000 | 1.000 | 0.000 | 0.000 |
| `analytic-fine` | 1000 | 920 | 0 | 0 | 1.000 | 1.000 | 0.000 | 0.000 |
| `analytic-exact` | 1000 | 920 | 0 | 0 | 1.000 | 1.000 | 0.000 | 0.000 |

Identical to the review's recount. The review's framing was right: both analytic rules classify every one of
the 1,920 conditions correctly, and the figure reported before was a *continuous* error. `H1.md` now reports
the two as separate tables.

**Can a more precise analytic method close the remaining gap? Yes.** `rules.analytic_exact` carries disjoint
cohorts rather than pooling them, and models partial deployment. It reproduces the oracle with no exception
on 1,920 sweep conditions, 4,000 random conditions across every policy and odd capacity, and 3,360
(environment, menu item) pairs with partial deployment — exposure and delivery alike.

**Chasing the last disagreement found a defect in the oracle, not in the closed form.** The scoring oracle
renewed records in lexicographic id order, so `"10-0000"` came before `"2-0000"` and an archive renewed its
eleventh year before its third. Fixed. Effects: `react-on-warning`'s mean exposure 0.2766 → 0.2816,
selection agreement 38/40 → 39/40; no H1 figure and no dominance result changed.

**A second unfairness, found in the same pass.** H1 claimed the baselines received the same observable
metadata. They did not: `rules.py` modelled downgraded transfers but not deployment share, so in every
partially deployed environment the baseline was blind to the one factor those families vary. Fixed. Both
corrections are in `docs/ERRATA.md`.

### PAL-08 — selection agreement and outcome agreement

38/40 and 40/40 before the oracle fix; 39/40 and 40/40 after. **`docs/FINDINGS.md` and the body of pull
request #2 said 40/40 for selection, which was my transcription error** — the generated `H2.md` had it right.
The same class of error PAL-03 was raised about, committed in the document reporting on PAL-03. In the
errata. The environments where the choices differ are analysed in `H2.md` and the section is labelled
post-hoc.

### PAL-09 — the circularity, and what it was hiding

The procedure named `palimpsest` predicted with the oracle that also scored it. Five modules are now
separate — simulator, analytic baseline, selectors, scoring oracle, environment generator — and the
confirmation comparison uses `palimpsest-sim`, which predicts with `palimpsest.conf` through a new
`palimpsest/simulator.py` and never calls the scorer. The old procedure is kept, unchanged, as a labelled
full-information control.

**The benchmark's own simulator can express 56 of 840 (environment, menu item) pairs — 6.7%.**
`ConfScenario` has one downgrade share for a whole run, no peer that refuses, fixed creation schedules and
no scheme for a declared migration date. The handicap is kept rather than patched around, because it is the
measurement.

| comparison | n | mean difference | 95% interval |
| --- | ---: | ---: | --- |
| `greedy-exact` − `palimpsest-sim`, every environment | 40 | +0.1232 | [+0.0387, +0.2223] |
| the same, where `palimpsest-sim` meets the delivery floor | 32 | −0.0063 | [−0.0188, +0.0000] |

The first row is not a win: `palimpsest-sim` is infeasible in 8 of 40, recommends a post-quantum-only policy
to archives whose peers cannot do post-quantum key establishment, and in the worst case delivers 36.7% of
intended records while scoring 0.000 exposure for it. The second row is the answer: where its advice is
admissible at all, the benchmark adds nothing over a transparent closed form.

### PAL-10 — the registration audit

`docs/PREREGISTRATION_AUDIT.md`. **`palimpsest/envs.py`, `palimpsest/selectors.py` and `scripts/h2.py` did
not exist at the registration commit**, so the manifest hash the document points at could not have been
computed and never was. Families, roles and seed were fixed in prose; the environments they generate were
fixed by code written afterwards. Two modules changed after the registration, one of them the scorer. All
of it is listed, with hashes, and nothing added in answer to this review is described as pre-registered.

The H4–H6 registration that followed commits the generator and the manifest in the same commit.

### PAL-11 — the theorem

`docs/THEOREM.md`: definitions, assumptions A1–A4, the monotonicity lemma, the proof, three corollaries,
scope, and the conditions under which it fails, each exhibited in runnable code.

* **A2 dropped** — an adversary that keeps a transfer only when it carries post-quantum key establishment:
  dominance **reverses**, 0.00 against 1.00. This is the one direction that could make the task non-trivial
  without changing its subject, and it is modelled nowhere in the benchmark.
* **A4 dropped** — an unsound combiner: reverses, the hybrid becomes the worst option.
* **A3 dropped** — weakening one component cannot hurt the hybrid, because ρ(w\*) is a maximum. The flaw must
  reach both halves, as a shared faulty generator in a new code path would. My first counterexample here was
  wrong and the test caught it.

Proof and enumeration are kept apart: the 900-world enumeration checks that the implementation obeys the
theorem and does not establish it.

## Phase B — H4, H5, H6

Pre-registered in `docs/PREREGISTRATION_H456.md`, generator and manifest in the same commit.

**H4 supported.** Dominance holds under all four assumptions (450 worlds, no reversal) and reverses when A2
or A4 is dropped (worst reversal 1.000 each). **A1 is not load-bearing** — availability constraints cost
delivery and leave dominance on exposure intact — so an exposure-only objective cannot be rescued by adding
deployment limits.

**H5 supported.** 0 disagreements in 1,500 conditions where the three conditions hold; violating condition
(i) or (iii) breaks it.

**H6 inconclusive.** A new task where break years, backups, peer support and intake are realised after the
decision and never shown; environments that share a history are grouped, and a leakage test enforces one
answer per group (passed). The unrestricted primary comparison is +0.1422 [+0.1093, +0.1775] for the
simulator and is an artefact: that procedure is infeasible in 103 of 300 environments, delivers 78.9% of
intended records, and **scores below the perfect-foresight bound in 62 of them**, which is impossible for an
admissible procedure. Restricted to admissible runs, +0.0548 [+0.0257, +0.0858] — but that conditions on a
procedure's own outcome. Neither is a clean test, and that is the finding.

**The unlooked-for result.** `deadline`, which ignores the belief and builds no model, is the closest
procedure to the foresight bound. Hedging against a wide belief costs more than committing when the loss is
near a step function.

## Phase C — the probes, and what is and is not a contribution

`palimpsest/audit.py`, `docs/AUDIT_METHOD.md`, `AUDIT.md`. Five structural probes, each run against a
control built to fail it and a control built to pass it.

Three of the five flag this benchmark: a dominant constant exists, a closed form reproduces the scores, and
the objective can be improved by breaking a constraint it does not price.

**Relation to prior work, stated so nothing is oversold.** Reporting a trivial do-nothing baseline is
already item R.13/R.14 of the Agentic Benchmark Checklist (arXiv:2507.02825), prompted by τ-bench-Airline,
where a do-nothing agent passes 38% of tasks; perfect-foresight bounds are standard in control and
operations research; construct-validity critique of ML benchmarks is a large literature. `dominant-constant`
extends the trivial-baseline item rather than restating it — **a do-nothing agent scoring zero does not rule
out a dominant constant**, because the dominant action is usually not the null action. The two the author
has not found named elsewhere are `closed-form-equivalence` and `observable-determinism`.

**Not a contribution**: finding that a benchmark its own author wrote is trivial, or that its simulator adds
nothing, or that two of its claims were transcription errors. That is maintenance.

**Possibly a contribution, if it survives contact with benchmarks this author did not write**: the dominance
theorem's necessity analysis (which repair works and which does not), `closed-form-equivalence` with the
conditions under which equivalence must hold, and `observable-determinism` as the test for whether a task is
a decision at all. `docs/AUDIT_METHOD.md` includes desk readings of PQCMigrate-Bench, GridPQC-Graph and
τ-bench, clearly marked as readings of published descriptions and not executions. **The test is whether a
probe finds something in someone else's benchmark. Until then this is a method with one case study, and the
case study is its own author's work.**

## Objections and alternatives

1. **The H6 endpoint is not the reviewer's fault or mine, but it is unresolved.** Exposure over intended
   records still rewards refusal, because a refused record cannot be exposed. The delivery floor turns that
   into an admissibility question rather than pricing it. Both comparisons that result are defective in
   opposite directions. The alternative is a single scalar loss `exposure + λ · undelivered`, and λ is a
   value judgement. I propose registering a range of λ and reporting the whole curve rather than choosing
   one — a decision is robust if it is unchanged across the range, and reporting the crossing point is more
   useful to an operator than any single number.
2. **`palimpsest-sim` is handicapped by the simulator's expressiveness, and I chose to keep the handicap.**
   An alternative reading is that the comparison is unfair and the simulator should have been extended. I
   disagree: extending it to represent the environments would be fitting the benchmark to the test. But the
   choice is arguable and the 6.7% figure is reported so that a reader can disagree with the conclusion
   rather than only with the number.
3. **A4 is assumed, not tested, and this benchmark cannot test it.** Whether X-Wing is a sound combiner is
   the question that decides whether the hybrid dominates at all, and it is a question about a construction,
   not about break years. Nothing here should be read as evidence for it.
4. **The audit probes have one case study.** Named above and not worked around.

## What could become a paper, and what could not

**Could.** (a) The dominance theorem with its necessity analysis, as a short methods note on when a
migration benchmark cannot discriminate, with the probes as the practical contribution. (b) The H5
equivalence conditions, as a general statement about when a simulation-based benchmark is a calculation.
Both need at least one independent benchmark to which the method is applied by execution, not by desk
reading.

**Could not.** (a) Anything claiming Palimpsest measures agent judgement in post-quantum migration — the
theorem says it cannot with this objective. (b) Anything claiming the confidentiality track detects what
deadline rules miss *because it simulates* — `analytic-exact` reproduces it exactly. (c) Any empirical claim
about deployment benefit — every workload, deployment share and backup schedule here is synthetic or
assumed, and the only measured quantity in the repository is handshake sizes. (d) "World-first PQC migration
agent benchmark" — PQCMigrate-Bench (arXiv:2612.06106) predates any such claim.

## Still unresolved

* No external data and no independent reproducer. Everything here, including the oracle that checks the
  rest, was written and verified by one author.
* The integrity track has not had the examination the confidentiality track has had. Its warning-lead effect
  of 73–99% may have the same character: a strong result about an input rather than about the method.
* The audit probes need a third party's benchmark.
