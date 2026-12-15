# Five structural probes for benchmark validity

What came out of auditing this benchmark that is not about this benchmark. Five questions, written as
executable probes (`palimpsest/audit.py`), that ask whether a task *as specified* can measure what it is
presented as measuring. They are about structure, not implementation: a benchmark can be flawlessly
implemented and fail every one.

This document also states plainly what is new here and what is not, because the honest answer is "some of
it", and because finding flaws in one's own benchmark is not a research contribution.

## The probes

| probe | question | what a flag means |
| --- | --- | --- |
| `dominant-constant` | Is some constant action never beaten, in any world? | The optimum is a fixed string. A leaderboard ordered by the objective measures distance from it, and can detect failure but not judgement. |
| `closed-form-equivalence` | Does a model that never runs the benchmark reproduce its scores? | The machinery is computing something a reader could compute, and cannot check without running it. The value is in the inputs, not the simulation. |
| `observable-determinism` | Is the outcome a deterministic function of what a solver sees before acting? | There is nothing to decide under uncertainty. The task measures whether a model of the world is right, which is worth measuring and is not what "agent benchmark" is usually read as meaning. |
| `constraint-gaming` | Can an action improve the objective by breaking a constraint the objective does not price? | The gap is exactly what a submission can win by cheating. |
| `bound-violation` | Does any *admissible* action beat a bound computed over admissible actions? | Impossible if the comparison is sound. A violation means the compared procedure chose something inadmissible, or bound and score are not computed over the same set. |

Each returns a verdict with its evidence. Two synthetic controls are run alongside, in `AUDIT.md`: one built
to have a dominant constant, which must flag, and one whose environment reacts to the action, which must
not. A probe that flags everything is useless.

## What they found here

| probe | Palimpsest confidentiality track |
| --- | --- |
| `dominant-constant` | **flag** — 2 of 14 constant actions are never beaten in 120 worlds |
| `closed-form-equivalence` | **flag** — a closed form reproduces the benchmark in 1,680 of 1,680 (world, action) pairs |
| `constraint-gaming` | **flag** — in 29 of 120 worlds the unconstrained optimum beats the admissible one, by up to 1.0000 |
| `bound-violation` | clear, once restricted to admissible actions |
| `observable-determinism` | not decidable on this adapter; `H456.md` answers it with a belief, and the H2 task was deterministic |

Three flags on a benchmark its own author believed in. The first two are proved in `docs/THEOREM.md` and
measured in `H1.md`; the third caught two separate comparisons that read backwards before the registered
endpoint corrected them.

## Relation to prior work

Nothing below is a citation of convenience; each names what the probes do **not** add.

**Trivial baselines are already standard practice.** The Agentic Benchmark Checklist (Zhu et al.,
*Establishing Best Practices for Building Rigorous Agentic Benchmarks*, NeurIPS 2025 Datasets and
Benchmarks, arXiv:2507.02825) makes "reports results of trivial agents" an explicit item, after finding that
a do-nothing agent passes 38% of τ-bench-Airline tasks and outperforms a GPT-4o agent, and that a
database-dumping agent reaches 40%. Applying the checklist to ten popular benchmarks, they found
task-validity flaws in seven, outcome-validity flaws in seven, and reporting limitations in all ten.

`dominant-constant` is a strict extension of that item, not a restatement of it. **A do-nothing agent
scoring zero does not rule out a dominant constant**, because the dominant action usually is not "do
nothing" — here it is "always use the strongest available algorithm", which a do-nothing probe would never
try. The probe searches the whole constant-action set, and `docs/THEOREM.md` gives sufficient structural
conditions under which one must exist, so a designer can tell in advance rather than by experiment.

**Perfect-foresight bounds are standard** in control and operations research, where a clairvoyant optimiser
gives the reference a deployable controller is measured against. `bound-violation` uses one the other way
round, as an alarm: nothing admissible can beat it, so a violation is a defect report about the comparison
rather than a result. The packaging is new as far as the author has found; the ingredient is not.

**Construct-validity critique of ML benchmarks is a large literature** — Raji et al. (arXiv:2111.15366), the
JRC review (arXiv:2502.06559), and a systematic review of 445 LLM benchmarks (arXiv:2511.04703) that found
only 53.4% offer any justification that the benchmark validly measures its target and that statistical tests
appear in a small minority. The probes here are narrow and mechanical by comparison. They do not ask whether
a construct is well chosen. They ask whether the task can discriminate at all, which is a prerequisite and
not a substitute.

**What the author has not found named elsewhere**: `closed-form-equivalence` and `observable-determinism`.
Both are cheap, both are decidable from a benchmark's own code, and both failed here.

## Desk application to independent benchmarks

**These are desk readings of published descriptions, not executions.** None of these benchmarks was run; no
claim is made that any of them has a defect. What is shown is that the probes ask answerable questions about
work that is not this author's.

| benchmark | probe that bites | what it would ask |
| --- | --- | --- |
| **PQCMigrate-Bench** (arXiv:2612.06106) — 22 migration tasks over 17 repositories in nine languages, graded by hidden tests, reporting two agentic models at 50% and 55% of tasks resolved | `dominant-constant` | Is there a constant edit — a fixed library substitution, a single configuration change — that resolves a task by construction? The abstract reports no trivial baseline. Task success is "passes hidden tests", so the question is answerable from the test suite alone, without running a model. |
| | `bound-violation` | Is there an upper bound on resolvable tasks given the repositories' structure, and does any reported score exceed it? |
| **GridPQC-Graph** (doi:10.1007/s44163-026-02760-5) — constrained PQC migration planning over 769 assets with 110,736 trials, including unseen configurations | `closed-form-equivalence` | Migration planning under dependency constraints is often a scheduling problem with a closed-form or LP optimum. If one reproduces the benchmark's scores, the graph machinery is not where the information is — the exact question `H5` answers for the confidentiality track here. |
| | `observable-determinism` | Are the 110,736 trials deterministic given the asset graph and the constraints? If so, the evaluation measures modelling accuracy rather than planning under uncertainty. |
| **τ-bench** (as reported in arXiv:2507.02825) | `constraint-gaming` | Already demonstrated by others: the headline metric rewarded leaving the environment unchanged, which is the same shape as the delivery-floor artefact found here — a metric that does not price what the action costs. |

The third row is the useful one for calibration: a probe here reaches a defect that other people found
independently, by a different route, in a benchmark this author had nothing to do with. That is weak
evidence the probes are not merely a description of one benchmark's problems.

## What is a contribution and what is not

**Not a contribution.** Finding that a benchmark its own author wrote is trivial, or that its simulator adds
nothing, or that two of its claims were transcription errors. That is maintenance, and presenting it as a
finding would be a category error. Every negative result in `docs/FINDINGS.md` is about Palimpsest and stops
there.

**Possibly a contribution, if it survives contact with other people's benchmarks.**

1. **The dominance theorem and its assumptions** (`docs/THEOREM.md`). Sufficient structural conditions for a
   benchmark to admit a dominant constant action: an ordered action lattice with a monotone objective, an
   environment that does not react to the action, and unconditional availability of the maximal action. The
   content is the *necessity* analysis — A2 and A4 are load-bearing, A1 is not — because it says which
   repair works. Adding deployment constraints does not rescue an exposure-only objective; making the
   environment react to the action does.
2. **`closed-form-equivalence` as a routine check.** The conditions in H5 under which a closed form must
   reproduce a simulator — deterministic dynamics given the parameters, an objective that decomposes over
   units, and dependence on each unit's history only through a summary statistic — are general. A
   simulation-based benchmark that satisfies all three is paying for machinery whose answer its readers
   cannot verify without running it.
3. **`observable-determinism` as the test for whether a task is a decision at all.** Group instances by
   their observable summary; if outcomes never differ inside a group, the task is optimisation.

**Explicitly not claimed.** That these probes are complete; that passing them makes a benchmark good; that
any named third-party benchmark has a defect; or that the probes find anything the Agentic Benchmark
Checklist's qualitative items would not eventually prompt a careful designer to check by hand. The claim is
narrower: three of the five are mechanical, cheap, and were not being done, including by someone who had
read the relevant literature before building the benchmark.

**The test of all this is whether a probe finds something in a benchmark the author did not write.** Until
then it is a method with one case study, and the case study is its own author's work.

## Using the probes elsewhere

Write an `Adapter`: the constant actions, a finite sample of worlds, a `score`, optionally a `feasible`, an
`observable` and a `cheap_model`. `run_all` returns the verdicts. The adapter for this benchmark is in
`scripts/audit_demo.py` and is about thirty lines. Nothing in `palimpsest/audit.py` imports the rest of this
repository.
