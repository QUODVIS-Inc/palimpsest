# The dominance theorem, and where it fails (PAL-11)

`DOMINANCE.md` reports that no policy beat always-hybrid in 900 exhaustively enumerated worlds. An
enumeration over a finite set of worlds is evidence about that set and nothing more. This document states
the result as a theorem with its assumptions, proves it, and then exhibits — in runnable code — the
conditions under which it is false. **The enumeration does not prove the theorem; it checks that the
implementation obeys it.** Those are different claims and they are kept apart here.

## 1. Definitions

Let `T = {0, 1, …, H−1}` be the horizon in years.

Let `C` be a finite set of **component algorithms**. In this benchmark `C = {x25519, ml-kem-768}`.

A **break schedule** is a map `b : C → T ∪ {∞}`, where `b(c)` is the first year in which component `c` is
broken. `∞` means it is never broken within the horizon.

A **wrap** is a non-empty subset `w ⊆ C`, the set of components an object's protection depends on. Write
`W = 2^C \ {∅}`. In the benchmark, `{x25519}` is X25519, `{ml-kem-768}` is ML-KEM-768, and
`{x25519, ml-kem-768}` is the X-Wing combiner.

Define the **readability year** of a wrap:

> **ρ(w) = max<sub>c ∈ w</sub> b(c)**

A copy wrapped with `w` and taken in year `τ` is readable from year `max(τ, ρ(w))`: an adversary cannot read
a copy before it holds it, and cannot read it before the last component it depends on has fallen.

A **record** `r` has a creation year `κ(r)` and a sensitivity period `Y(r)`. A **policy** `π` determines,
for each record and year, the wrap it is held under, and therefore the wrap carried by each copy that leaves
the archive's control.

A **copy schedule** is a set `K` of pairs `(r, τ)`: which records are copied, and when.

Record `r` is **exposed under π** if some copy of it becomes readable strictly inside its sensitive period:

> **exposed<sub>π</sub>(r) ⟺ ∃ (r, τ) ∈ K : max(τ, ρ(w<sub>π</sub>(r, τ))) < κ(r) + Y(r)**

**Exposure** `E(π)` is the fraction of records exposed under `π`.

Let `π*` be the policy that assigns the maximal wrap `w* = C` to every record in every year.

## 2. Assumptions

**A1 (availability).** `w*` may be used for every record in every year: no peer, capacity, cost or policy
constraint forbids it.

**A2 (copy-schedule independence).** The copy schedule `K` does not depend on the policy.

**A3 (break-schedule independence).** The break schedule `b` does not depend on the policy.

**A4 (sound combiner).** For every `w ∈ W`, `ρ(w) = max_{c ∈ w} b(c)`: a combined wrap falls only when every
component it depends on has fallen.

## 3. Lemma (monotonicity of readability)

> If `w ⊆ w′` then `ρ(w) ≤ ρ(w′)`, and hence for every `t`, readable(`w′`, `t`) ⟹ readable(`w`, `t`).

*Proof.* Under A4, `ρ(w) = max_{c ∈ w} b(c)` and `ρ(w′) = max_{c ∈ w′} b(c)`. The maximum over a superset
is at least the maximum over the subset, so `ρ(w) ≤ ρ(w′)`. If `w′` is readable at `t` then `t ≥ ρ(w′) ≥
ρ(w)`, so `w` is readable at `t`. ∎

## 4. Theorem (dominance of the maximal wrap)

> Under A1–A4, for every policy `π` and every record `r`: `exposed_{π*}(r) ⟹ exposed_π(r)`.
> Consequently `E(π*) ≤ E(π)` for every `π`, in every condition, record by record.

*Proof.* Fix a record `r` and suppose `r` is exposed under `π*`. Then there is `(r, τ) ∈ K` with
`max(τ, ρ(w*)) < κ(r) + Y(r)`.

By A2 the same pair `(r, τ)` is in the copy schedule under `π`; by A1 the pair is realisable under `π*`, so
the comparison is between two copies of the same record taken in the same year. Let `w = w_π(r, τ)` be the
wrap that copy carries under `π`. Since `w ⊆ C = w*`, the Lemma gives `ρ(w) ≤ ρ(w*)`, and by A3 both `ρ`
are computed from the same `b`. Therefore

`max(τ, ρ(w)) ≤ max(τ, ρ(w*)) < κ(r) + Y(r)`,

so that copy is readable inside `r`'s sensitive period and `r` is exposed under `π`. Taking the
contrapositive, the set of records exposed under `π*` is a subset of those exposed under `π`, so
`E(π*) ≤ E(π)`. ∎

Note what the proof does **not** use: the break years, the sensitivity periods, the creation schedule, the
renewal capacity, the warning lead, the backup schedule, the number of records. Dominance holds whatever
they are. This is why no search over scenario parameters can produce a counterexample.

## 5. Corollaries

**C1 (the search was never going to find anything).** Under A1–A4 the optimum of an exposure-only objective
is `π*`, known in closed form and independent of every scenario parameter. A falsification search over
policies, however large its budget, cannot beat it. `WORST_CASE.md` reporting no counterexample is therefore
not evidence that the schemes are good; it is a restatement of the theorem.

**C2 (what an exposure-only ranking measures).** `E(π) − E(π*) ≥ 0` always. A leaderboard ordered by `E` is
measuring distance from a constant that a one-line rule attains. It can detect **failure** — a submission
scoring worse than `π*` chose something that rule would not have — and it carries no information about
judgement beyond that.

**C3 (adding scenario diversity does not help).** Because the proof is parameter-free, enlarging the grid,
adding packs, or sweeping more break years cannot make the task discriminating. Only dropping an assumption
can.

## 6. Where the theorem fails

Each assumption is dropped in turn. The counterexamples are computable from the repository and are pinned in
`tests/test_theorem.py`.

### A1 dropped — the maximal wrap is not always available

A peer that cannot do post-quantum key establishment forces either a downgraded transfer or a refusal.

* **Downgrade**: the transfer carries `{x25519}` whichever policy is in force, so `π*`'s copy is no weaker
  than any other policy's. Dominance **survives**, and `DOMINANCE.md` confirms this empirically over the
  deployment sweep: 0 reversals.
* **Refusal**: records are not accepted at all. Exposure falls because traffic was dropped, which is a
  different objective. Dominance on exposure survives and becomes uninformative, which is why H2's
  objective is constrained by a delivery floor.

So A1 is the assumption most likely to be violated in practice and the least able, on its own, to make the
task interesting.

### A2 dropped — the adversary's copy schedule depends on the policy

This is the assumption that actually matters, and it is false for any adversary that chooses what to keep.

Consider an adversary who retains a transfer only when it carries post-quantum key establishment, because
that is what looks worth keeping. Records created in years 0–2, sensitivity 10, `b(x25519) = 3`,
`b(ml-kem-768) = 6`:

| policy | copies retained | exposure |
| --- | --- | ---: |
| always-x25519 | none | **0.00** |
| always-hybrid | all | **1.00** |

Dominance is **reversed**. Nothing about the cryptography changed; the adversary's selection rule did.
This is the one direction in which the benchmark's task could be made genuinely non-trivial without
abandoning its subject matter, and it is not modelled anywhere in the benchmark today.

### A3 dropped — the break schedule depends on the policy

If adopting `π*` changes the break schedule, the two policies are no longer evaluated against the same `b`
and the Lemma does not apply. But the bar is higher than it first looks. Because `ρ(w*)` is a *maximum*,
weakening one component of the hybrid changes nothing: with `b(x25519) = 0` and `b(ml-kem-768) = ∞` the
hybrid is still never readable. The flaw has to reach **every** component the hybrid depends on.

That is not a contrived requirement — it is the shape of the realistic risk. A new code path with a faulty
shared random number generator compromises both key exchanges at once, as does a side channel in the
combiner itself. Sensitivity 10, classical policy against `b(x25519) = 30`:

| world | policy | exposure |
| --- | --- | ---: |
| `b(x25519) = 30`, `b(ml-kem) = ∞` | always-x25519 | **0.00** |
| `b(x25519) = 0`, `b(ml-kem) = ∞` — only the classical half weakened | always-hybrid | **0.00** |
| `b(x25519) = 0`, `b(ml-kem) = 1` — the new build weakens both | always-hybrid | **1.00** |

So A3 is dangerous only through implementation risk that is common to both halves, never through
cryptanalytic surprise about one of them. That is a useful thing for a migration planner to know, and it is
a consequence of the theorem rather than of any measurement.

### A4 dropped — the combiner is unsound

A combiner that leaks the shared secret when **any** component falls has `ρ(w) = min_c b(c)`, and the Lemma
reverses. With `b(x25519) = 30`, `b(ml-kem-768) = 2`, sensitivity 10:

| combiner | always-x25519 | always-ml-kem | always-hybrid |
| --- | ---: | ---: | ---: |
| sound | 0.00 | 1.00 | **0.00** |
| unsound | 0.00 | 1.00 | **1.00** |

The hybrid becomes the worst option. X-Wing's security argument is exactly the claim that A4 holds for it;
this benchmark assumes that claim rather than testing it, and could not test it, because it models break
years as test conditions and does not analyse constructions.

## 7. Scope

The theorem is about **confidentiality under a fixed copy schedule and a fixed break schedule, with a sound
combiner and no availability constraint**. It says nothing about the integrity track, where the objective is
forged-record acceptance and the lattice of signature schemes is not ordered the same way; nothing about
cost, bytes, latency or renewal effort; and nothing about whether any of these assumptions holds in a real
archive.

Within its scope it is exact, and it is the reason the agent track as scored in 1.1.0 could not have been
measuring what it was presented as measuring.

## 8. Proof versus enumeration

| claim | established by |
| --- | --- |
| `E(π*) ≤ E(π)` under A1–A4 | the proof in §4 |
| the implementation obeys that | the 900-world enumeration in `DOMINANCE.md` |
| dominance survives partial deployment | the deployment sweep in `DOMINANCE.md`, 0 reversals |
| dominance fails under A2, A3 or A4 dropped | the counterexamples in §6, pinned in `tests/test_theorem.py` |

An enumeration that found a violation would have refuted the implementation, not the theorem. An
enumeration that finds none is consistent with the theorem and is not a substitute for it.
