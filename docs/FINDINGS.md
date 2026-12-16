# Findings: H1, H2, H3

What was asked, what was run, and what came out. One verdict per hypothesis, each **supported**,
**contradicted** or **inconclusive**, with the evidence beside it and the limits of the claim stated. A
contradicted result is given the same prominence as a supported one would have had, because the point of
registering the question in advance was to make that possible.

This document reports research findings about the benchmark. It does not propose a release, a preprint or a
submission.

**Raw results.** `results/h2_summary.json` carries, for every pilot and confirmation environment, the family,
the index, each procedure's chosen menu item and its exposure, delivery and feasibility, plus the
perfect-foresight choice and the split manifest hash. The full run files are large and regenerable
(`bash scripts/reproduce.sh`), so they are not committed; the summary is everything the tables and figures in
this document are computed from.

## The literature review changed the picture

`docs/RELATED_WORK.md` and `docs/NOVELTY_MATRIX.md`, written after the second review, found that most of
what this project presents as its subject is occupied: **LINCOS** (AsiaCCS 2017) and **ELSA** (2020) already
protect long-term integrity and confidentiality together with information-theoretic guarantees;
**GridPQC-Graph** (2026) already does constrained PQC migration planning on a constructed benchmark with
held-out topology evaluation; **pqcplan** already models capacity-limited migration as a scheduling problem;
**PQCMigrate-Bench** (2026) already benchmarks agents on real PQC migrations; and **RFC 4998** already
specifies the renewal mechanism the integrity track models.

What that leaves is narrower than the project has been describing, and it is methodological rather than
archival: the dominance theorem with its necessity analysis, and the conditions under which a closed form
must reproduce an event-level simulator. Both apply to the competitors above as readily as to this
benchmark, which is how they can be tested outside it.

## Verdicts

| | question | verdict | where |
| --- | --- | --- | --- |
| **H4** | Under what conditions does a dominant constant policy exist? | **supported** — A2 and A4 are load-bearing, A1 is not | [`H456.md`](../H456.md), [`THEOREM.md`](THEOREM.md) |
| **H5** | When is a per-record analytic method equivalent to simulation? | **supported** | [`H456.md`](../H456.md) |
| **H6** | Under uncertainty, does simulation-based selection add value? | **inconclusive**, and the endpoint is the reason | [`H456.md`](../H456.md) |
| **H1** | Does the benchmark detect exposure the prior decision rules miss? | **supported** for the named deadline rules; **contradicted** as a case for the simulator | [`H1.md`](../H1.md), [figure](../figures/h1_matched.svg) |
| **H2** | Do the detections lead to better policy choices? | **contradicted** | [`H2.md`](../H2.md), [figure](../figures/h2_benefit_cost.svg) |
| **H3** | Does the effect transfer to environments not used in building it? | **not reached** — there is no effect to transfer | [`H2.md`](../H2.md), [figure](../figures/h3_heldout.svg) |
| **PAL-06** | Is the agent task trivial? | **yes, provably** | [`DOMINANCE.md`](../DOMINANCE.md) |

## H4, H5, H6 — the second round

**H4 supported.** Dominance holds under all four assumptions (450 worlds, no reversal) and reverses when A2
(the environment reacts to the action) or A4 (the combiner is unsound) is dropped. **A1 is not
load-bearing**: availability constraints cost delivery and leave dominance on exposure intact, so an
exposure-only objective cannot be rescued by adding deployment limits. That is the practically useful half
— it says which repair works.

**H5 supported.** A closed form reproduces the simulator exactly where the dynamics are deterministic given
the parameters, the objective decomposes over records, and each record's outcome depends on its copies only
through the earliest readable one. Violating a condition breaks the equivalence. This is the general form of
H1 and the part of this work that is not about Palimpsest.

**H6 inconclusive, and the reason is worth more than the verdict.** In a task where break years, backups,
peer support and intake are realised after the decision and never shown, the unrestricted primary comparison
is +0.1422 [+0.1093, +0.1775] in the simulator's favour — and is an artefact. The simulator-driven procedure
is infeasible in 103 of 300 environments, delivers 78.9% of intended records, and scores **below the
perfect-foresight bound** in 62 of them, which is impossible for an admissible procedure. Restricted to
admissible runs it is +0.0548 [+0.0257, +0.0858], but that conditions on a procedure's own outcome. Neither
is a clean test. A clean test needs an endpoint that prices delivery and exposure on one scale, and that
exchange rate is a value judgement this benchmark cannot supply.

Had the delivery floor and the foresight bound not been fixed in advance, the headline would have been
+0.1422 in the benchmark's favour, and it would have been wrong.

**The unlooked-for result.** `deadline` — which ignores the belief, builds no model and performs zero model
evaluations — is the closest procedure to the foresight bound. Hedging against a wide belief costs more than
committing when the loss is near a step function. That is a statement about this family of decision
problems rather than about Palimpsest, and it is the one result here that would transfer.

## H1 — supported for the named rules, contradicted as a case for the simulator

**Supported.** On a 1,920-condition sweep the deadline screen is wrong in 632 conditions (32.9%) and the
inventory-aware version in 544 (28.3%). On the matched set — protection period, final creation year, declared
migration date and assumed break year identical, one other factor varied — they miss every at-risk case but
one. The mechanism is identifiable and always the same: the archive migrated on time and its content expires
before the break, which is the situation the screen was written to clear, but a copy that left the archive
earlier, or left under a negotiated-down transfer, is still readable inside the sensitive period. Each of
these is a limitation of that rule inside its own declared scope, not a defeat of deadline reasoning.

**Contradicted as a case for the simulator.** `rules.analytic_fine` is arithmetic over (creation years ×
copies): no simulation, no cryptography, no scheme objects, given the same observable metadata. It is wrong
in **1** of the same 1,920 conditions, largest error 0.033 on a share in [0, 1]. What the benchmark detects
therefore comes from its **inputs** — from modelling retained transfers and backups at all — and not from
simulating them.

The single failing condition says where simulation still earns its place: no transfers retained, renewal
capacity below a year's intake, and a backup landing while a creation year is part re-wrapped, so the share
depends on which individual records were reached. That is the honest scope.

**Limits.** Truth is `palimpsest/oracle.py`, which is independent of the benchmark but written by the same
author in the same sitting; it is verified by hand and against the simulator (51 tests) and that is the whole
of its warrant. The matched set is small and chosen to be discriminating. The comparator rules are this
author's reading of what their sources prescribe; a practitioner may implement them differently.

## H2 — contradicted

Primary comparison, registered in advance: exposure under `greedy-analytic` minus exposure under
`palimpsest`, paired by environment, over 40 held-out environments. **+0.0000, 95% interval [0.0000,
0.0000]**, against a registered minimum useful gain of 5 points. The two procedures chose the same menu item
in 39 of 40 environments and reached the same exposure in 40 of 40; selection agreement and outcome
agreement are different quantities and an earlier version of this document conflated them
(`docs/ERRATA.md`). No secondary claim is made from a family whose primary comparison failed.

Both procedures also reach the **perfect-foresight bound**. The reason is the most consequential thing in
this work: an environment is a deterministic function of its observable summary. Once a procedure is told the
break years, the backup schedule, the renewal capacity and the deployment shares, the outcome of every menu
item is determined, and selection is arithmetic over a known function rather than a decision under
uncertainty. The task measures whether a model of the world is correct — worth measuring — and not whether a
decision under uncertainty is good, which is what an agent benchmark is usually read as measuring.

**Limits.** 40 environments across 4 families; the deployment shares are assumptions and no survey supports
them; the delivery floor of 95% and the minimum useful gain of 5 points were justified from retention law and
adoption cost before the run, but another operator would choose differently and the verdict is stated against
these.

## H3 — not reached

H3 asks whether the H2 effect transfers. There is no effect. The per-family and leave-one-family-out tables
in `H2.md` are reported as a description of the held-out families, and no transfer claim is made in either
direction. Treating a difference of exactly zero as "transfers successfully" would be an abuse of the word.

## PAL-06 — the agent task is trivial, and provably so

Always-hybrid is dominant on exposure by a monotonicity argument, confirmed by exhaustive enumeration over
900 small worlds with **0 violations**. `WORST_CASE.md` found no counterexample because there is none to
find. An agent leaderboard scored on exposure alone therefore measures whether a model can state one
constant; it detects failure (a model below the constant chose something a one-line rule would not have) and
nothing else. 1.1.0 presented the ranking without saying this, and `docs/ERRATA.md` now does.

## What changed in Methodology, Results, Discussion and figures

| part | effect |
| --- | --- |
| Methodology | New: independent oracle, three comparator rules, environment families, selection procedures, pre-registration. Changed: thresholds are "of the years tested"; random streams are digest-derived; conformance is recorded in stages. |
| Results | New: `H1.md`, `H2.md`, `DOMINANCE.md`, `AGENT_AUDIT.md`. Changed: protocol tables regenerated (3% loss: 0.88 / 0.52 / 0.26). Unchanged to the last digit: every confidentiality and integrity number. |
| Discussion | Three claims withdrawn (`docs/ERRATA.md`). The agent track's headline claim is reduced to failure detection. The confidentiality track's contribution is reduced from "the simulator finds what deadlines miss" to "modelling retained copies finds what deadlines miss, and it does not need a simulator". |
| Figures | New: `figures/h1_matched.svg`, `figures/h2_benefit_cost.svg`, `figures/h3_heldout.svg`. No figure was changed to fit a conclusion; `h3_heldout.svg` shows a column of zeros because that is the result. |

## Decision log

Alternatives considered, and why the design went the way it did. Recorded so that a reader can disagree with a
choice rather than only with its outcome.

| decision | alternatives | why |
| --- | --- | --- |
| Truth from a separate oracle | score the baselines with `conf.run_one` | A comparison scored by one of its sides is not a comparison. The cost is a second implementation that can itself be wrong, which is why it is verified against the first on 40 deterministic conditions. |
| Strengthen the baselines twice | leave `inventory` counting the whole archive; leave `analytic` rounding to whole years | Both were strawmen. Fixing them moved the result against the benchmark, which is the direction that makes fixing them worth doing. |
| Do not rerun trajectories after the conformance recount | reclassify the 85 defaulted actions and rescore | Reclassifying changes the archive state and every later observation, so new numbers would not be comparable with 1.1.0 without re-inference. Reported as a limitation instead. |
| Constrain H2 by delivery | keep an exposure-only objective | `DOMINANCE.md` shows exposure alone cannot distinguish procedures. Registered before seeing which procedure the constraint favours. |
| Hold out families, not seeds | hold out seeds | A held-out seed is a draw from a distribution the design already saw. |
| Keep infeasible runs in the score | drop runs that miss the delivery floor | Dropping them rewards a procedure for refusing traffic. |
| Report H3 as "not reached" | report "transfers" because every family shows the same zero | Zero everywhere is the absence of an effect, not an effect that generalises. |

## Unresolved, and what would change the conclusions

* **No external data.** Every workload, deployment share and backup schedule is synthetic or assumed. The one
  measured thing is handshake sizes. Until at least one aggregate from a real operator is in, no claim about
  deployment benefit should be made from this repository, whichever way the numbers point.
* **No independent reproducer.** Everything here was written and checked by one author, including the oracle
  that checks the rest. `docs/REVIEW_REQUEST.md` is written; nothing has been sent.
* **The task has nothing to decide under uncertainty.** The clearest route to a benchmark worth an agent
  leaderboard: make the observable summary strictly less than what determines the outcome — a break year
  known only as a distribution, a deployment share observed with noise, a backup schedule learned as it
  happens. That is a new task, and it should be built and registered as one rather than presented as a
  refinement of this one.
* **The integrity track has not been examined** the way the confidentiality track has here. Its warning-lead
  effect of 73-99% may have the same character — a strong result about an input, not about the method.
