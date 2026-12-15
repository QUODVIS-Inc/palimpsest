# Pre-registration audit (PAL-10)

What was actually fixed before the held-out run, and what was not. The point of this document is to stop a
decision taken afterwards from being described as a decision taken in advance.

## The registration

| | |
| --- | --- |
| Document | [`docs/PREREGISTRATION.md`](PREREGISTRATION.md) |
| Commit | `d267064345b4ffa2e4b8b36d1d2d5bd489117350` |
| Committed | 2026-12-15T14:12:01+09:00 (Asia/Tokyo) |
| Generator seed named in the document | `20261215` |
| Exploratory families | `steady`, `early-break` |
| Confirmation families | `staged-upgrade`, `late-upgrade`, `correlated-load`, `no-break` |
| Split manifest hash at that commit | **not computable — see below** |

## Audit fields

| field | H2/H3 registration | H4-H6 registration |
| --- | --- | --- |
| Registration commit | `d267064345b4ffa2e4b8b36d1d2d5bd489117350` | `42b061b` |
| Commit time (Asia/Tokyo) | 2026-12-15T14:12:01+09:00 | 2026-12-15T16:38:04+09:00 |
| Commit at which evaluation began | `ba797e1` (the run that produced `H2.md`) | `313ab98` |
| Manifest hash in the registration | **absent** — the generator did not exist | `4e1d54894f5d1a535008d6742d6928200c68d6011416b8ee6e1bf5a1043107f6`, committed with the generator |
| Registered hypotheses | H2, H3 with falsification conditions | H4, H5, H6 with falsification conditions |
| Registered primary metric | exposed fraction of intended records under `greedy-analytic` minus under `palimpsest`, paired by environment, subject to a 95% delivery floor | exposed fraction under `expected-analytic` minus under `expected-sim`, paired by environment, same floor |
| Changed after evaluation | the scoring oracle (renewal order) and the analytic baseline (cohorts, partial deployment) | none so far |
| Differences between registration and experiment | the manifest was computed after the fact; `greedy-exact`, `palimpsest-sim` and the PAL-09 comparison were added afterwards and are labelled post-hoc | none so far |

## Fixed in advance, in prose

The objective and why it is constrained; the 95% delivery floor and its external justification; the 5-point
minimum useful gain and its justification; the candidate list; the menu and the tie-break order; the single
primary comparison and the Holm correction for the secondary family; the unit of analysis and the bootstrap
procedure; the stopping rules and the pilot-to-confirmation sizing; the six family names, their generator
seed, and which two are exploratory; the falsification condition for each hypothesis.

Each of those is checkable against the committed text, and none of them was changed afterwards.

## Not fixed in advance, and not to be described as if it were

**The split manifest hash.** The registration says the manifest "is printed by `scripts/h2.py --manifest`".
At that commit the script did not exist, and neither did `palimpsest/envs.py`, so no manifest could be
computed and none was committed. The families were fixed by name, role and seed; the environments those
families generate were fixed by code written afterwards. A reader can check that the families and the seed
match the document. A reader cannot check, from the document alone, that a particular set of 40 environments
was settled before anyone saw it. That is a weaker guarantee than a committed manifest, and it is stated as
such rather than papered over with a hash computed later.

| module the result depends on | existed at the registration commit |
| --- | --- |
| `palimpsest/conf.py` | yes |
| `palimpsest/oracle.py` | yes |
| `palimpsest/rules.py` | yes |
| `palimpsest/envs.py` | **no** |
| `palimpsest/selectors.py` | **no** |
| `palimpsest/simulator.py` | **no** |
| `scripts/h2.py` | **no** |

**Two modules changed after the registration, one of them the scorer.**

* `palimpsest/oracle.py` — the scoring oracle. PAL-07 found that it renewed records in lexicographic id
  order, so `"10-0000"` was renewed before `"2-0000"` and an archive renewed its eleventh year before its
  third. Nothing in the model intends that. Fixed after the registration, which moved published figures:
  selection agreement between the two primary procedures went from 38 of 40 to 39 of 40, and
  `react-on-warning`'s mean exposure from 0.2766 to 0.2816. The primary comparison was +0.0000 with a
  zero-width interval both before and after.
* `palimpsest/rules.py` — the analytic baseline. It gained disjoint-cohort accounting and
  partial-deployment modelling after the registration, both in answer to PAL-07. The registered baseline
  `analytic_fine` still runs under its registered name and still carries the primary comparison; the
  stronger `analytic_exact` is reported beside it, labelled post-hoc, and does not replace it.

**Everything added in answer to the second review is post-hoc** and is labelled where it appears:
`rules.analytic_exact`, the `greedy-exact` procedure, `palimpsest/simulator.py`, the `palimpsest-sim`
procedure and the PAL-09 comparison, the confusion matrices, and the analysis of the environments where the
two primary procedures choose differently.

## Dependencies of the evaluation code

Hashes of the modules the H2 and H3 numbers depend on, at the commit that produced this document.
`scripts/check_stale.py` fails when a document was not regenerated after any of them changed.

| module | sha256 |
| --- | --- |
| `palimpsest/envs.py` | `17734692eb28100dd7732dde76bc021b859aafa6c1e8468cae29e0f8139c9f7a` |
| `palimpsest/selectors.py` | `2e70416ed71957fd43711b601944fe9bd85b30857498998238b658a56b5e8c90` |
| `palimpsest/oracle.py` | `23063b15efe7784195327aae45c13384d9096aab9a2f2e5ea63ca3b2f073044b` |
| `palimpsest/rules.py` | `c71058783a2633dfd04ee8d05c027eaa0189cf3ac64247bbf2bc8ab11f7106ca` |
| `palimpsest/conf.py` | `fab05bf96a3832c6297416a76c0d29bb3e686f284e46c7032871cab6313f4ddd` |
| `palimpsest/simulator.py` | `7057c3d0105c4ec75c97ea83ba285745dae4bdbcc8395a91dda0a5634f105352` |
| `scripts/h2.py` | `96ec9b50434b4f4fc04627ab1de8730672b2079b6ebd0f0d985e62abb585eb26` |

Interpreter, platform and package versions are in `provenance.json` and `requirements.lock`.

## What a second registration must do differently

Commit the generator and the manifest hash *with* the registration, rather than a pointer to a script that
will compute the hash later. Freeze the scorer at the same commit, so that a defect found in it afterwards
forces an explicit, dated amendment instead of a quiet regeneration. Both lapses here turned out to be
benign — the fix moved the primary result by exactly zero — but "it happened not to matter this time" is not
a procedure, and the next defect might not be benign.
