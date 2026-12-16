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

Re-read on 2026-12-16 (PAL-17). The first version of this section said that LINCOS and ELSA give
information-theoretic protection "that does not depend on any break year at all". That is true of their
confidentiality and **false of their integrity**, and the distinction is the one that matters here.

| System | Confidentiality | Integrity | What integrity is conditional on | Behaviour if renewal is late | Renewal capacity modelled? |
| --- | --- | --- | --- | --- | --- |
| **LINCOS** (Braun et al., AsiaCCS 2017) | Information-theoretic (proactive secret sharing at rest, hiding commitments, QKD + one-time pad in transit) | **Computational and renewable** (COPRIS: hiding commitments under renewable timestamps) | Each timestamp and binding scheme holding until it has been renewed | Not covered by its guarantee | No |
| **ELSA** (Geihs and Buchmann 2018; journal version Muth et al. 2020) | Statistical, given statistically hiding sharing and commitments (Theorem 7) | **Computational and renewable** (Theorem 6: forgery bound is a sum of unforgeability and extractable-binding terms, each evaluated at that scheme's breakage time) | Signature keys and schemes within their usage periods; a PKI trust anchor; the owner's key | No guarantee is stated after a scheme's breakage time | No. `RenewTs` renews the whole dataset with one commitment and one timestamp; `RenewCom` recommits every file |
| **RFC 4998 / RFC 6283** | None | Computational and renewable | Renewal before the algorithms of the latest Archive Timestamp become weak (RFC 4998 section 5.2); how weakness is learned is out of scope | No positive guarantee; section 7 notes that weaknesses may be discovered retrospectively and recommends redundant evidence records | No scheduling or throughput model |

Conclusions that follow, and no more than these:

1. For **confidentiality**, LINCOS and ELSA remove the question for archives that can deploy them. Palimpsest's
   confidentiality track is about archives that cannot, and about copies that left before they did.
2. For **integrity**, they do not remove the question. Their guarantees have the premise "renewal was completed
   before the break". The quantity studied by the integrity track, the share of records that keep valid evidence
   when that premise fails for part of the archive, is outside their theorems.
3. **A threat to the integrity track's own premise.** Under RFC 4998 and in ELSA, *timestamp* renewal is batched:
   one timestamp over a hash tree renews arbitrarily many evidence records. A capacity of "C records per year" is
   therefore **not** a natural model of timestamp renewal. It is a natural model of *hash-tree* renewal (every data
   object must be read and re-hashed), of migrations that need per-record validation or retrieval from cold
   storage, and of re-encryption. Any paper built on the capacity results must state this scope, and a
   signature-break scenario with batched renewal should behave as if C were unbounded.

## 3. Post-quantum migration

| Work | Status | What it does | Overlap with Palimpsest |
| --- | --- | --- | --- |
| **Mosca (2018)**, IEEE S&P 16(5) | peer-reviewed | X + Y > Z as a planning trigger for an organisation's own migration | The deadline rule Palimpsest compares against. **Mosca's scope is the forward plan, not residual exposure of copies in other hands**; see `H1.md` |
| **NIST IR 8547** | **Final, 27 Oct 2026** | Quantum-vulnerable public-key algorithms deprecated after 2030, disallowed after 2035, at every key size | The source of the "policy migrate year" the benchmark uses. The draft of Nov 2024 is withdrawn; anything citing the draft's dates as provisional is now out of date |
| **NIST CSWP 39upd1** | Final, 29 Jun 2026 | Considerations for achieving crypto agility | The framing of agility as a property to design for, which Palimpsest's renewal-capacity parameter is a crude proxy for |
| **GridPQC-Graph** (Gupta, Discover AI 6:1880, 17 Nov 2026; a Correction appeared 8 Dec 2026, 6:2084) | peer-reviewed | Constrained migration planning over a constructed energy-sector benchmark: 769 assets, 5,242 relations, 110,736 trials; held-out topology and later-epoch testing; AP 0.8884, Brier 0.1178; retires 0.3210 ± 0.0351 of initial indexed exposure | **Direct competitor on method.** Constructed benchmark, constrained planning, unseen-configuration evaluation. Its exposure is asset-indexed; Palimpsest's is record-indexed and counts copies that already left |
| **pqcplan** (Yanes-Perez, Caballero-Gil, Reboso-Morales) | submitted, not verified as published | PQC migration as a multi-mode multi-skill RCPSP minimising expected quantum exposure until each asset is switched over; serial SGS, simulated annealing, CP-SAT | **Direct competitor on the scheduling question** this project's Phase D was about to re-derive. Renewal capacity under a deadline is a scheduling problem with an existing literature, and it should be cited rather than rediscovered |
| **PQCMigrate-Bench** (arXiv 2612.06106) | preprint | 22 tasks from 17 repositories in nine languages, hidden tests, compatibility with classical peers required | **Occupies the "LLM agents do PQC migration" ground.** Any claim of priority there is unavailable |

**What this means.** Two of the three things Palimpsest does are already done elsewhere, by people who did
them first: constrained migration planning with held-out evaluation (GridPQC-Graph), capacity-constrained
migration scheduling (pqcplan), and agentic PQC migration (PQCMigrate-Bench). The scheduling result the
Phase D plan proposed to derive analytically is an RCPSP, and RCPSP under deadlines is a mature field.

### 3.1 Is Palimpsest a special case of pqcplan?

Checked against the pqcplan repository at commit `4f598168c1fd383ad387aa408207e2337b408149` (README,
`pqcplan/risk.py`, `pqcplan/model.py`), not against the unpublished paper.

| | pqcplan | Palimpsest integrity track |
| --- | --- | --- |
| Unit of work | A cryptographic asset (PKI, library, service, application) | A stored record |
| Decision | Start, mode, team and switch-over period of each asset | Which records receive one of the C renewal operations in each year |
| Objective | Minimise expected discounted monetary exposure accumulated until switch-over, under a Weibull CRQC arrival | Maximise the number of retained records whose evidence chain is unbroken, for a given break year |
| Cost of finishing after the break | Keeps accruing until switch-over; migrating late still helps | **Irreversible**: a record not renewed before the break gains nothing from being renewed later |
| Resources | Multi-skill workers, multiple modes | C identical unit operations per year |
| Precedence | Dependency graph, clusters, vendor dates | None; records arrive at their creation year |
| Information | Planned offline against a probability distribution | Online: the policy acts from the warning year plus the TSA lag |
| Solution method | SGS priority rules, SA, LNS, CP-SAT | Closed form (`docs/INTEGRITY_THEORY.md`) |

With the break year known, the integrity problem is scheduling unit jobs with release dates and a deadline on C
identical machines to maximise the number of on-time jobs. That is a classical problem and it is expressible as a
degenerate RCPSP (single mode, no precedence, one renewable resource, step cost at the deadline). So the honest
answer is: **the combinatorial core is a special case of a well-known class that contains pqcplan's model; it is
not a special case of the cost tables pqcplan ships**, which have no irreversible step. Palimpsest should not claim
a new scheduling algorithm or a new scheduling result of general interest.

## 4. Evaluation methodology

| Work | What it establishes | Bearing on this project |
| --- | --- | --- |
| **Agentic Benchmark Checklist** (NeurIPS 2025, arXiv 2507.02825) | Task validity and outcome validity; of ten benchmarks, seven and seven fail respectively and all ten under-report; a do-nothing agent passes 38% of τ-bench Airline | Reporting a trivial baseline is already standard practice. `docs/AUDIT_METHOD.md` states precisely how the dominance probe extends it and where it does not |
| **Construct validity review** (arXiv 2511.04703) | 445 benchmarks, 29 reviewers; about 53.4% justify their construct | The bar this project should be held to, and was not holding itself to before the external reviews |
| **Raji et al.** (arXiv 2111.15366) | Benchmarks as general-capability claims, and why that fails | The reason "a benchmark for post-quantum archival resilience" is too broad a claim for what is measured |

## 5. What is left

**Not novel.** Long-term integrity renewal (RFC 4998). Combined long-term integrity and confidentiality
(LINCOS, ELSA). Constrained PQC migration planning with held-out evaluation (GridPQC-Graph).
Capacity-constrained migration scheduling (pqcplan), and unit-job deadline scheduling (classical). Agentic PQC
migration (PQCMigrate-Bench). Deadline reasoning (Mosca, NIST IR 8547). Trivial-baseline reporting (ABC).

**Candidates for a contribution, in decreasing order of confidence.** "Candidate" means not found in the works
read for this review; it is not a claim that a systematic search has excluded prior statements.

1. **The dominance theorem with its necessity analysis** (`docs/THEOREM.md`).
2. **Failure semantics of renewable integrity under incomplete renewal**: the exact retained share as a function
   of creation schedule, retention, warning lead, service lag and capacity, including the region in which capacity
   has no effect at all (`docs/INTEGRITY_THEORY.md`). The mathematics is elementary. The contribution, if there is
   one, is the reduction and what it says about evaluations that vary these factors on a grid
   (`docs/FACTOR_SENSITIVITY.md`): factor rankings can be reversed by the choice of levels.
3. **Record-indexed residual exposure after an on-time migration**, including copies that left beforehand.
4. **The analytic/simulation equivalence conditions** (H5).

**Assessment.** The previous version of this review concluded that the only defensible contribution is
methodological. After reading the guarantees of LINCOS and ELSA precisely, that is too strong on one point:
integrity under incomplete renewal is a substantive archival-security question they do not answer. It is still too
early to claim it as a result, because (a) point 3 of section 2 restricts where the capacity model applies, and
(b) no parameter in this repository is calibrated against a real archive.

## 6. Verification status of the sources (PAL-17)

| Source | How it was checked on 2026-12-16 |
| --- | --- |
| ELSA | arXiv:1810.11888 full text read; authors of the journal version checked against the EURASIP PDF listing |
| LINCOS | Bibliographic records and abstracts (ACM DOI, IACR ePrint 2016/742) and the description in ELSA; **full proofs not re-read** |
| pqcplan | Repository cloned and read at the commit above; the paper itself is unpublished and was not read |
| GridPQC-Graph | Springer article page read; the Correction's existence and date checked, its content not compared |
| PQCMigrate-Bench | arXiv:2612.06106 PDF read |
| NIST IR 8547 | CSRC publication page read (Final, 27 October 2026) |
| RFC 4998 | RFC text read |
| RFC 6283 | RFC Editor page (abstract, contents) |
| RFC 3161, RFC 4810 | Carried over from the previous review; **not re-read** in this pass |
| ETSI TS 119 511 / 119 512 | Version and date from ETSI listings; **normative text not read**. A draft EN 319 511 exists (2026), and Implementing Regulation (EU) 2025/1946 references TS 119 511 V1.1.1 |

## Addendum, 16 December 2026 (PAL-22, PAL-23)

* The renewal operations of RFC 4998, RFC 6283, BSI TR-03125 M.3 and PAdES-B-LTA are compared, with section numbers, in
  `docs/RENEWAL_SEMANTICS.md`. RFC 3161, RFC 4810 and ETSI TS 119 511 clauses 7.14–7.15, listed as unread earlier, are
  covered there.
* BSI TR-03125 M.3 §2.4.4 already states the operational concern behind this project's capacity model: hash-tree
  renewal of a very large archive can take months and leaves a protection gap. The observation that renewal may not
  finish in time is therefore not new.
* Priority rules for unit jobs with a ranking are classical: Gale (1968), doi:10.1016/S0021-9800(68)80039-0.

## Addendum, 16 December 2026 (Directive 5.1, P1-A): renewal order under an unknown break time

With unequal costs and an unknown break time, choosing a renewal order is a problem that scheduling theory has studied
under other names. Two works matter directly.

* **Epstein et al. (2012), "Universal Sequencing on an Unreliable Machine", doi:10.1137/110844210.** One fixed job order
  that must do well against every future behaviour of the machine, including breakdowns; a factor of 4 deterministic and
  e randomised for the min-sum objective without release dates, and much worse with release dates. An order fixed before
  the machine's future is known is exactly our setting. Their objective is a weighted sum of a function of completion
  times; we have not shown that their guarantees give a multiplicative bound on the *number completed before an unknown
  deadline*, and do not claim they do.
* **Disser, Klimm, Megow, Stiller (2017), "Packing a Knapsack of Unknown Capacity", arXiv:1307.2806.** Items with known
  sizes and values, unknown capacity; universal orders achieve factor 2 in general and the golden ratio at unit density.
  Their model discards an item that does not fit and continues. **Ours does not**: a renewal that is running when the
  break occurs has consumed the time. They note that the stop-at-first-failure variant (studied by Megow and Mestre)
  behaves differently and may admit no constant-factor universal order. Their results therefore must not be transferred
  to renewal ordering as they stand.

### Known, standard, or ours

| statement | status |
| --- | --- |
| renewal may not finish before an algorithm fails | stated in BSI TR-03125 M.3 §2.4.4 |
| two kinds of renewal with different data access | RFC 4998, RFC 6283 |
| shortest-first maximises jobs completed by a common known deadline | textbook (special case of Moore 1968) |
| I4, unit cost, different retention | application of Gale (1968) |
| I5, agreeable cost and retention | elementary combination of the two rows above; no novelty claimed |
| no single order is optimal for all break times with general costs | the premise of the universal-sequencing literature; our two-record example is only an instance |
| size-blind policies can be arbitrarily worse | elementary; no novelty claimed |
| how much changing the *resource model* changes renewal decisions, per renewal profile of the standards | not found in the works read; empirical content currently synthetic only |

### Not read

* **Gale (1968) in the original.** The full text could not be retrieved in this environment. The correspondence with I4
  rests on the statement of the theorem as reproduced in secondary sources and on our own exhaustive check of I4. It
  should be compared with the original before any submission.
* Moore (1968) in the original; Megow and Mestre on the stop-at-first-failure model.
* No systematic search has been made of value of information in scheduling, robust scheduling with scenario sets, or
  scheduling with predictions. These are P1-B/P1-D items.

## Addendum, 16 December 2026 (Directive 5.2, P1-B)

A targeted search, not a systematic review. For each work: what was actually read, and whether its model is ours.

| Work | What was checked | Model and action space | Transfers to renewal ordering? |
| -- | -- | -- | -- |
| Megow and Mestre (2013), doi:10.1145/2422436.2422490 | Record and extended abstract; proofs not read | One fixed sequence that must do well for every value of an unknown packing or covering bound; instance-sensitive guarantees. Disser et al. describe their packing variant as **stopping at the first item that does not fit** | **Closest model found.** Stop-at-first-failure matches a renewal that is running when the break arrives. Their robustness guarantee is relative to the best achievable on the instance; we have not computed it for our orders and claim no bound |
| Disser et al. (2017), arXiv:1307.2806 | Previously read for model and factors | **Skip-on-misfit**: an item that does not fit is discarded and packing continues | No, for the reason given in the P1-A addendum |
| Dean, Goemans, Vondrák (2008), doi:10.1287/moor.1080.0330 | Record and abstract | Known capacity, **random item sizes**, adaptive versus non-adaptive policies | Different uncertainty. Ours has known sizes and a random capacity. Relevant only if processing times become uncertain |
| Elmachtoub and Grigas (2022), doi:10.1287/mnsc.2020.3922 | Record and abstract | Training predictors on the loss of the downstream decision instead of on prediction error | The observation in `PREDICTION_METRICS.md` that prediction error does not order decision loss is **the motivating premise of this literature** and is not a finding of ours |
| Altman and Landau (2022), doi:10.2218/ijdc.v18i1.743 | Abstract | Simulation-based choice among bit-level preservation policies, with costs and expected loss | Precedent for evaluating preservation policies by simulation. Different failure mode (media and bit loss), no renewal deadline |

The five questions of the directive:

1. **Known approximation guarantees for size-aware rules.** For a known common deadline and unit values,
   shortest-first is optimal (textbook). For an unknown deadline with stop-at-first-failure, guarantees are
   instance-sensitive (Megow and Mestre); we did not establish a constant-factor guarantee for smallest-first and do
   not claim one.
2. **Prior work on ordering by cost divided by probability.** Ratio rules of this shape go back to Smith's weighted
   shortest processing time rule. No novelty is claimed for the cost-aware rule.
3. **Prior work on prediction error versus regret.** Yes: decision-focused learning, including SPO above.
4. **Robustness to resource misspecification.** No work addressing it for evidence renewal was located. Absence in a
   targeted search is weak evidence.
5. **Priority control in real archives.** No published evaluation of renewal *order* was located. MoPS and ELSA report
   renewal cost, not scheduling under a deadline. See `OPERATIONAL_RELEVANCE.md` for what public software does.

## Addendum, 16 December 2026 (Directive 5.3, PAL-47)

A bounded search for work that would make the regime study redundant or contradict it. Method: web search (six query
families) plus the sources already in this file. This is not a systematic review.

| Topic | Searched for | Found | How far it was checked | Not established |
| --- | --- | --- | --- | --- |
| Scheduling of hash-tree renewal | ordering or scheduling of re-hashing under a deadline, evidence records | RFC 4998, RFC 6283 and LTANS drafts, which define the operation and say nothing about the order in which an archive is worked through | Standard texts | Whether vendors document an internal policy |
| Evidence renewal at scale | throughput or duration measurements of renewal | BSI TR-03125 M.3 §2.4.4 states that renewal of very large archives can take months. No measurement was found | Indexed excerpts of the BSI PDF | Any measured renewal of a production archive |
| Migration workloads in digital preservation | format or media migration queues and prioritisation | Capacity-constrained migration is well known (for example FIAT/IFTA reports multi-year queues for magnetic media); practice guides prioritise by obsolescence risk. These concern readability, with no commitment structure of this kind | Search results and abstracts | Quantitative ordering studies may exist in venues not searched |
| Grouping and commitment semantics | when renewed evidence becomes effective for grouped objects | The hash-tree construction in both RFCs; TR-03125's requirement to re-hash all covered objects, in one or several trees | See `EVIDENCE_COMMITMENT.md` | A prior paper drawing the ordering consequence explicitly. Absence in this search is not evidence of absence |
| Uncertain stopping times | maximising jobs finished before an unknown common deadline | Textbook: shortest-processing-time-first maximises the number of jobs finished by any common due date; weighted common-due-date versions are knapsack-hard | Secondary sources and a paper's problem statement | Nothing needed beyond what is cited as known |
| Errors in the resource model | planning with a wrong cost model | Robust and min-max-regret scheduling with interval processing times; predict-then-optimise (already cited) | Abstracts | — |
| Workload measurements | size distributions and fixity-check durations of preservation archives | NDSA 2017 fixity survey (some repositories need more than a month or a quarter for a full check); institutional reports, including cloud fixity runs on the order of a week for one repository | Search results; reports not reanalysed | An open per-object size listing from an operating evidence-preserving archive |
| TR-ESOR implementation and operations | experience reports on Hashbaumerneuerung in production | BSI guidance documents and vendor product sheets | Search results | **No public experience report with numbers was found** |

Five questions from the directive:

1. **Is the scheduling result new?** No. Smallest-first for counting jobs finished by a common deadline is standard.
2. **Is the dependence on commitment structure new?** It follows immediately from the hash-tree construction once stated.
   We did not find it stated as a scoping condition for renewal scheduling, and we do not claim priority.
3. **Is there contrary evidence?** TR-03125's description of renewal over all covered objects, with a protection gap while it runs, is a reason not to present per-object commitment as the default. It does not establish that a single commitment is mandatory.
4. **Is there real workload evidence that lambda > 1 occurs?** Indirect only: "months" in TR-03125 and long fixity passes
   in the NDSA survey show long full passes exist. Neither gives the usable window.
5. **What would a reviewer ask for first?** A measured hash-tree renewal of a real archive, including its commitment
   structure.
