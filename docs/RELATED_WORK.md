# Related work

Every document below was checked against the publisher's or the IETF's own page during the review of
2026-12-16. Nothing here is cited from memory, and where a status could not be established it says so
rather than guessing. Full records are in `references.bib`.

The purpose of this document is to find out whether Palimpsest has anything to contribute, not to assemble
a citation count. The conclusion is at the end and it is mixed.

## 1. Long-term preservation: the standards

| Document | Status | Scope | What it settles |
| --- | --- | --- | --- |
| RFC 3161 (2001), updated by RFC 5816 | Proposed Standard | Time-Stamp Protocol | How a trusted timestamp is requested and verified |
| RFC 4810 (2007) | Informational | Long-Term Archive Service requirements | What an archive service must provide; the requirements the syntaxes below answer |
| RFC 4998 (Aug 2007) | Standards Track | Evidence Record Syntax (ERS) | Archive Timestamps over single objects or hash trees of groups; **two renewal modes — Timestamp Renewal and Hash-Tree Renewal**; explicitly no protocol for interacting with an archive |
| RFC 6283 (Jul 2011) | Standards Track | XMLERS | The same problem in XML; not a direct transformation of the ASN.1 syntax |
| RFC 5276 (Aug 2008) | Proposed Standard | Evidence records over SCVP | Conveying evidence records for certification paths |
| ETSI TS 119 511 V1.2.1 (Oct 2025) | Technical Specification | Policy and security requirements for preservation service providers | What a provider must do; builds on EN 319 401; **states requirements, not how to meet them** |
| ETSI TS 119 512 V1.2.1 (May 2023) | Technical Specification | Protocols for preservation services | The wire protocols that complement TS 119 511 |

**What this means for Palimpsest.** The renewal mechanism the integrity track models is RFC 4998's, and the
distinction between Timestamp Renewal (the timestamp's own algorithms weaken) and Hash-Tree Renewal (the
hash algorithm weakens) is *in the standard* and is the reason an archive must act before an algorithm
falls rather than after. Palimpsest did not discover that an archive must renew; the standards say so.
What a standard does not say is **what happens when it is not followed in time** — how much is lost at a
given renewal capacity, a given warning lead and a given break year. That is the gap the integrity track
could occupy, and occupying it means comparing against RFC 4998 conformance as a baseline, which
`palimpsest/stress_integrity.py` does only loosely today.

**A claim to avoid.** ETSI TS 119 511 is a policy standard. Nothing in this repository is evidence of
conformance with it, and the word "compliant" should not appear near it.

## 2. Long-term secure storage: the systems

| System | Venue | Integrity | Confidentiality | Mechanism |
| --- | --- | --- | --- | --- |
| **LINCOS** (Braun, Buchmann, Demirel, Fujiwara, Geihs, Moriai, Sasaki, Waseda) | AsiaCCS 2017 | yes | yes | Proactive secret sharing at rest; COPRIS with information-theoretically hiding commitments; QKD with one-time-pad for the private channels. **The first system to combine long-term integrity, authenticity and confidentiality.** |
| **ELSA** (Geihs, Buchmann) | EURASIP J. Inf. Security 2020 | yes | yes | Renewable vector commitments with renewable timestamps and proactive secret sharing, for large datasets |
| PROPYLA, SAFE, ArchiveSafe LT | various | yes | yes | Named in the ELSA and ArchiveSafe LT literature; all rely on information-theoretic secret sharing for confidentiality |

**This is the most uncomfortable row of the review.** LINCOS and ELSA already protect long-term
confidentiality *and* integrity together, with information-theoretic guarantees that do not depend on any
break year at all. If an archive can run proactive secret sharing, the question Palimpsest asks —
when does a computational assumption fail and what does that cost — does not arise for the data it protects.

Palimpsest's remaining ground is narrow and should be stated narrowly: **archives that cannot deploy
information-theoretic schemes**, because they exchange records with parties that will not, because the data
is too large or too distributed for proactive secret sharing, or because the copies that matter already
left under whatever was on the wire at the time. LINCOS and ELSA say how to build an archive that does not
have this problem. Palimpsest is about archives that already have it. That is a real distinction, and it is
much smaller than "long-term archival security".

## 3. Post-quantum migration

| Work | Status | What it does | Overlap with Palimpsest |
| --- | --- | --- | --- |
| **Mosca (2018)**, IEEE S&P 16(5) | peer-reviewed | X + Y > Z as a planning trigger for an organisation's own migration | The deadline rule Palimpsest compares against. **Mosca's scope is the forward plan, not residual exposure of copies in other hands**; see `H1.md` |
| **NIST IR 8547** | **Final, 27 Oct 2026** | Quantum-vulnerable public-key algorithms deprecated after 2030, disallowed after 2035, at every key size | The source of the "policy migrate year" the benchmark uses. The draft of Nov 2024 is withdrawn; anything citing the draft's dates as provisional is now out of date |
| **NIST CSWP 39upd1** | Final, 29 Jun 2026 | Considerations for achieving crypto agility | The framing of agility as a property to design for, which Palimpsest's renewal-capacity parameter is a crude proxy for |
| **GridPQC-Graph** (Discover AI, 2026) | peer-reviewed | Constrained migration planning over a constructed energy-sector benchmark: 769 assets, 5,242 relations, 110,736 trials; held-out topology and later-epoch testing; AP 0.8884, Brier 0.1178; retires 0.3210 ± 0.0351 of initial indexed exposure | **Direct competitor on method.** Constructed benchmark, constrained planning, unseen-configuration evaluation. Its exposure is asset-indexed; Palimpsest's is record-indexed and counts copies that already left |
| **pqcplan** (Yanes-Perez, Caballero-Gil, Reboso-Morales) | submitted, not verified as published | PQC migration as a multi-mode multi-skill RCPSP minimising expected quantum exposure until each asset is switched over; serial SGS, simulated annealing, CP-SAT | **Direct competitor on the scheduling question** this project's Phase D was about to re-derive. Renewal capacity under a deadline is a scheduling problem with an existing literature, and it should be cited rather than rediscovered |
| **PQCMigrate-Bench** (arXiv 2612.06106) | preprint | 22 tasks from 17 repositories in nine languages, hidden tests, compatibility with classical peers required | **Occupies the "LLM agents do PQC migration" ground.** Any claim of priority there is unavailable |

**What this means.** Two of the three things Palimpsest does are already done elsewhere, by people who did
them first: constrained migration planning with held-out evaluation (GridPQC-Graph), capacity-constrained
migration scheduling (pqcplan), and agentic PQC migration (PQCMigrate-Bench). The scheduling result the
Phase D plan proposed to derive analytically is an RCPSP, and RCPSP under deadlines is a mature field.

## 4. Evaluation methodology

| Work | What it establishes | Bearing on this project |
| --- | --- | --- |
| **Agentic Benchmark Checklist** (NeurIPS 2025, arXiv 2507.02825) | Task validity and outcome validity; of ten benchmarks, seven and seven fail respectively and all ten under-report; a do-nothing agent passes 38% of τ-bench Airline | Reporting a trivial baseline is already standard practice. `docs/AUDIT_METHOD.md` states precisely how the dominance probe extends it and where it does not |
| **Construct validity review** (arXiv 2511.04703) | 445 benchmarks, 29 reviewers; about 53.4% justify their construct | The bar this project should be held to, and was not holding itself to before the external reviews |
| **Raji et al.** (arXiv 2111.15366) | Benchmarks as general-capability claims, and why that fails | The reason "a benchmark for post-quantum archival resilience" is too broad a claim for what is measured |

## 5. What is left

Stated as plainly as the evidence allows.

**Not novel.** Long-term integrity renewal (RFC 4998). Combined long-term integrity and confidentiality
(LINCOS, ELSA). Constrained PQC migration planning with held-out evaluation (GridPQC-Graph).
Capacity-constrained migration scheduling (pqcplan). Agentic PQC migration (PQCMigrate-Bench). Deadline
reasoning (Mosca, NIST IR 8547). Trivial-baseline reporting (ABC).

**Possibly novel, in decreasing order of confidence.**

1. **The dominance theorem with its necessity analysis** (`docs/THEOREM.md`). A statement of when a
   migration benchmark with an exposure objective cannot discriminate between policies, which assumptions
   are load-bearing (A2 and A4) and which is not (A1). The author has not found this stated anywhere.
2. **The analytic/simulation equivalence conditions** (H5). When a per-record closed form must reproduce an
   event-level simulator. GridPQC-Graph and pqcplan both run models that these conditions would ask
   questions of, which is a route to testing the claim outside this repository.
3. **Record-indexed residual exposure after an on-time migration.** The quantity GridPQC-Graph's
   asset-indexed exposure does not capture: copies that left the archive before the migration, or under a
   negotiated-down transfer, and remain readable inside their sensitive period. This is Palimpsest's
   actual subject, and it is narrower than the project has been describing it.

**Honest summary.** The benchmark framing is largely occupied. The theorem and the equivalence conditions
are about *evaluation methodology*, not about post-quantum archives, and that is where the defensible
contribution now looks to be. A paper titled *Evaluating the Resilience of Long-Term Archives to
Cryptographic Breaks* would have to compete with LINCOS, ELSA and GridPQC-Graph on their own ground; a
paper about when such an evaluation can and cannot discriminate would not.
