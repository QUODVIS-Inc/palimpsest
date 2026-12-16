# Novelty matrix

One row per competing work, with the fields Directive 3.0 asks for. "Not established" means this review
could not confirm it, not that it is absent. Sources and notes in `references.bib`; the reasoning is in
`docs/RELATED_WORK.md`.

| | LINCOS | ELSA | RFC 4998 (ERS) | GridPQC-Graph | pqcplan | PQCMigrate-Bench | Mosca / NIST IR 8547 | **Palimpsest** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Authors** | Braun, Buchmann, Demirel, Fujiwara, Geihs, Moriai, Sasaki, Waseda | Geihs, Buchmann | Gondrom, Brandner, Pordesch | not transcribed | Yanes-Perez, Caballero-Gil, Reboso-Morales | Upadhyay, Liu, Siddique, Farooq | Mosca; NIST | QUODVIS |
| **Year** | 2017 | 2020 | 2007 | 2026 | 2026 | 2026 | 2018; 2026 | 2026 |
| **DOI / id** | 10.1145/3052973.3053043 | 10.1186/s13635-020-00108-9 | 10.17487/RFC4998 | 10.1007/s44163-026-02760-5 | repository only | arXiv:2612.06106 | 10.1109/MSP.2018.3761723; 10.6028/NIST.IR.8547 | 10.5281/zenodo.25198723 |
| **Peer review** | AsiaCCS, yes | journal, yes | IETF Standards Track | journal, yes | submitted, **not established** | preprint, **not established** | journal; NIST final | **none** |
| **System evaluated** | one storage architecture | one storage architecture | an evidence syntax | 769 energy-sector assets | cryptographic asset portfolios | 17 OSS repositories | an organisation's migration plan | synthetic archives of records |
| **Threat model** | unbounded adversary, information-theoretic | unbounded adversary | algorithm weakening over time | asset/service readiness dependencies | quantum capability arriving at a date | none (code correctness) | a CRQC arriving at year Z | assumed break years as test conditions, plus retained copies |
| **Integrity** | yes, information-theoretic | yes | **yes, the standard for it** | no | no | partial (tests) | no | yes, simulated |
| **Confidentiality** | yes, information-theoretic | yes | no | asset-indexed exposure | expected exposure until switchover | no | implied by shelf life | **record-indexed residual exposure** |
| **Availability** | not a focus | not a focus | no | constrained planning | resource constraints | no | no | delivery floor, added after review 2 |
| **Renewal modelled** | proactive secret sharing refresh | ditto, plus renewable commitments | **timestamp and hash-tree renewal, normatively** | migration actions under constraints | **RCPSP scheduling with capacity and skills** | no | migration completion as a date | capacity-limited re-wrapping |
| **Implementation public** | yes | yes | n/a | not established | yes | yes | n/a | yes |
| **External validation** | yes, peer review and reuse | yes | yes, interoperable implementations | peer review | not established | preprint | yes | **none; one author, no third-party run** |
| **Overlap with Palimpsest** | **high** — both protect long-term confidentiality and integrity, with stronger guarantees | **high** | **high** on the integrity track's mechanism | **high** on constrained planning with held-out evaluation | **high** on capacity-limited migration scheduling | **high** on agentic PQC migration | the baseline being compared against | — |
| **What Palimpsest adds** | applies where information-theoretic schemes cannot be deployed; counts copies that already left | same | quantifies what is lost when the standard's renewal is not completed in time | record-indexed rather than asset-indexed exposure | nothing established; the scheduling question has a prior literature | nothing; priority is unavailable | a statement of where deadline reasoning does not characterise residual exposure | — |

## Reading the last row

Three of the eight columns say Palimpsest adds nothing established. That is the finding of this review and
it is not softened here.

**Where the remaining contribution is.** Not in the benchmark, and not in the archival-security framing.
In two methodological results that happen to have been found by auditing this benchmark:

1. **When an evaluation with a monotone objective over an ordered action set cannot discriminate between
   policies** — `docs/THEOREM.md`, with A2 and A4 load-bearing and A1 not. This applies to GridPQC-Graph
   and pqcplan as readily as to Palimpsest, and that is the test of whether it is worth anything.
2. **When a per-record closed form must reproduce an event-level simulator** — H5 in `H456.md`. Both
   competitors above run models these conditions would ask a question of.

Neither is a contribution to post-quantum archival security. Both are contributions to how such work is
evaluated, and both are currently supported by a single case study which is the author's own benchmark.

## What would have to be true for the archival claim to stand

A paper called *Evaluating the Resilience of Long-Term Archives to Cryptographic Breaks* would need, at
minimum: a quantity LINCOS and ELSA do not already protect against by construction; an evaluation
GridPQC-Graph's held-out topology testing does not already provide; a scheduling result pqcplan has not
already published; and at least one archive's real operational data. None of the four is in hand. Until
they are, the record-indexed residual-exposure measure is a well-defined quantity with a clean definition
and no external validation, which is a research-software contribution and not a research contribution.
