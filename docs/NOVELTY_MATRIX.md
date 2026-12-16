# Novelty matrix

One row per competing work, with the fields Directive 3.0 asks for. "Not established" means this review
could not confirm it, not that it is absent. Sources and notes in `references.bib`; the reasoning is in
`docs/RELATED_WORK.md`.

| | LINCOS | ELSA | RFC 4998 (ERS) | GridPQC-Graph | pqcplan | PQCMigrate-Bench | Mosca / NIST IR 8547 | **Palimpsest** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Authors** | Braun, Buchmann, Demirel, Fujiwara, Geihs, Moriai, Sasaki, Waseda | Muth, Geihs, Arul, Buchmann, Katzenbeisser (journal) | Gondrom, Brandner, Pordesch | Gupta | Yanes-Perez, Caballero-Gil, Reboso-Morales | Upadhyay, Liu, Siddique, Farooq | Mosca; NIST | QUODVIS |
| **Year** | 2017 | 2020 | 2007 | 2026 | 2026 | 2026 | 2018; 2026 | 2026 |
| **DOI / id** | 10.1145/3052973.3053043 | 10.1186/s13635-020-00108-9 | 10.17487/RFC4998 | 10.1007/s44163-026-02760-5 | software: 10.5281/zenodo.24954046 | arXiv:2612.06106 | 10.1109/MSP.2018.3761723; 10.6028/NIST.IR.8547 | 10.5281/zenodo.25198723 |
| **Peer review** | AsiaCCS, yes | journal, yes | IETF Standards Track | journal, yes | submitted, **not established** | preprint, **not established** | journal; NIST final | **none** |
| **System evaluated** | one storage architecture | one storage architecture | an evidence syntax | 769 energy-sector assets | cryptographic asset portfolios | 17 OSS repositories | an organisation's migration plan | synthetic archives of records |
| **Threat model** | unbounded for confidentiality; time-bounded, with renewable assumptions, for integrity | unbounded for confidentiality (Thm 7); bounded, with per-scheme breakage times, for integrity (Thm 6) | algorithm weakening over time | asset/service readiness dependencies | quantum capability arriving at a date | none (code correctness) | a CRQC arriving at year Z | assumed break years as test conditions, plus retained copies |
| **Integrity** | yes, **computational and renewable** | yes, **computational and renewable** | **yes, the standard for it** | no | no | partial (tests) | no | yes, simulated |
| **Confidentiality** | yes, information-theoretic | yes | no | asset-indexed exposure | expected exposure until switchover | no | implied by shelf life | **record-indexed residual exposure** |
| **Availability** | not a focus | not a focus | no | constrained planning | resource constraints | no | no | delivery floor, added after review 2 |
| **Renewal modelled** | proactive secret sharing refresh | ditto, plus renewable commitments | **timestamp and hash-tree renewal, normatively** | migration actions under constraints | **RCPSP scheduling with capacity and skills** | no | migration completion as a date | capacity-limited re-wrapping |
| **Implementation public** | yes | yes | n/a | not established | yes | yes | n/a | yes |
| **External validation** | yes, peer review and reuse | yes | yes, interoperable implementations | peer review | not established | preprint | yes | **none; one author, no third-party run** |
| **Overlap with Palimpsest** | **high** — both protect long-term confidentiality and integrity, with stronger guarantees | **high** | **high** on the integrity track's mechanism | **high** on constrained planning with held-out evaluation | **high** on capacity-limited migration scheduling | **high** on agentic PQC migration | the baseline being compared against | — |
| **What Palimpsest adds** | applies where information-theoretic schemes cannot be deployed; counts copies that already left | same | quantifies what is lost when the standard's renewal is not completed in time | record-indexed rather than asset-indexed exposure | nothing established; the scheduling question has a prior literature | nothing; priority is unavailable | a statement of where deadline reasoning does not characterise residual exposure | — |

## Fields that decide the comparison (added by PAL-17)

| | LINCOS | ELSA | RFC 4998 | GridPQC-Graph | pqcplan | **Palimpsest (integrity track)** |
| --- | --- | --- | --- | --- | --- | --- |
| Unit that is migrated or renewed | dataset / shares | dataset, batched | evidence records, batched over a hash tree | asset | asset | record |
| Per-period capacity limit | no | no | no | yes, three limits per wave | yes, multi-skill workers | yes, C records per year |
| Deadline is irreversible | implicit in the premise | implicit in the premise | stated as a requirement | no | no (cost keeps accruing) | **yes** |
| Quantifies loss when renewal is incomplete at the break | no | no | no | not applicable | not applicable | **yes** |
| Models warning lead and service lag | no | no | out of scope | no | release dates only | **yes** |

## Reading the matrix

The row "quantifies loss when renewal is incomplete at the break" is the one place where the archival framing has
something the storage systems and the standard do not already say. It comes with a restriction: with batched
timestamp renewal (RFC 4998, ELSA) a per-record capacity does not bind, so the result is about hash-tree renewal
and other per-record work. See `docs/RELATED_WORK.md` sections 2 and 5.

The two methodological candidates remain: the dominance theorem (`docs/THEOREM.md`) and the analytic/simulation
equivalence conditions (H5 in `H456.md`). Both are currently supported by one case study, the author's own benchmark.

## Update after Directive 5.0, P0

* Theorem I4 (latest-expiration-first under different retention periods) is an application of greedy optimality for
  transversal matroids, Gale (1968), doi:10.1016/S0021-9800(68)80039-0. **No mathematical novelty is claimed.**
* The restriction above is sharper than "hash-tree renewal and other per-record work": hash-tree renewal is bound by
  bytes read, not by records, and the clearest per-record unit-cost case is an individually time-stamped document
  (PAdES-B-LTA). See `docs/RENEWAL_SEMANTICS.md`.

## Update after Directive 5.1, P1-A

* Renewal ordering with unequal costs and an unknown break time is an instance of the questions studied as universal
  sequencing (doi:10.1137/110844210) and packing under unknown capacity (arXiv:1307.2806). **No novelty is claimed for
  the existence of the problem, for I5, or for the size-blind lower bound.**
* The PAL-31 exploratory run found that a single size-aware ratio rule is within 0.4 points of choosing with the correct
  resource model. This weakens any prospective claim of the form "a new model or a learned policy is needed".
* What remains a candidate: a calibrated account of which resource model describes which standard renewal operation, and
  how large the decision loss is under measured parameters. It is empirical and currently has no measured parameters.

## What would have to be true for the archival claim to stand

At minimum: (1) a documented real workflow in which renewal is per-record and capacity-limited; (2) measured
values or published ranges for that capacity; (3) a third-party run of the artefact. None of the three is in hand.

## Update after Directive 5.2, P1-B

| Statement | Novelty status |
| -- | -- |
| Smallest-first is good when a deadline is short and cost scales with size | **None.** Textbook for a known deadline; universal-sequencing literature for an unknown one (doi:10.1145/2422436.2422490) |
| The cost-aware ratio rule | **None.** A WSPT-shaped rule |
| Prediction error does not order decision loss | **None.** Premise of decision-focused learning (doi:10.1287/mnsc.2020.3922) |
| Which RFC 4998 operation a size-aware order can affect at all (hash-tree renewal, not timestamp renewal) | Follows from reading the standard. Useful, not a research contribution on its own |
| Measured, calibrated regime map: when ordering, an earlier start, or more throughput is the effective lever for hash-tree renewal | **The remaining candidate.** Not located in the works read. Currently rests on one host, a non-archival size sample and simulated deadlines |

No algorithmic contribution is claimed.

## Update after Directive 5.3

| Candidate contribution | Status |
| --- | --- |
| Smallest-first maximises objects finished before an unknown common break time | Known scheduling fact. Not a contribution |
| Regime map over lambda and phi | Descriptive. Useful as exposition; incomplete without size dispersion; not validated on held-out sources |
| Renewal-order results for ERS are conditional on the evidence-commitment structure, and vanish in the limiting case of a single commitment for the whole archive (a case motivated by TR-03125, not shown to be mandated by it) | The strongest candidate. Elementary once stated; not found stated in a bounded search (`RELATED_WORK.md`, PAL-47). No priority claim |
| Object, byte and group objectives select different orders | Expected from scheduling theory; documented on one sample |
| Reproducible benchmark, errata trail and tests | Software contribution, independent of the above |
