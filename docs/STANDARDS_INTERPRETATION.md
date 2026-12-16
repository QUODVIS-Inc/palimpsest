# Hash-tree renewal in BSI TR-03125: what is required, what is permitted, what we do not know (PAL-48)

2026-12-16. Supersedes the reading of TR-03125 given in `EVIDENCE_COMMITMENT.md` as first written (Directive 5.3).
Nothing here is legal advice or a conformance assessment.

## Position

> We analyze whole-archive commitment as a limiting case motivated by the hash-tree renewal procedures described in
> BSI TR-03125.

We do **not** claim that TR-03125 mandates whole-archive commitment, that TR-ESOR renewal always commits in one step, that
per-object, grouped or batched commitment (G1-G3) necessarily violates the guideline, or that whole-archive commitment
has been observed in operation.

The reason: requiring that **all** covered archive objects be re-hashed (A4.8-1) constrains the *scope* of the renewal.
It does not by itself say that all results become usable through **one indivisible commitment**, and the same section
speaks of one or several hash trees.

## What was read, and by whom

| Source | Passage | How it was read |
| --- | --- | --- |
| M.3 V1.3, German, 31 March 2022 ([official PDF](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/TechnischeRichtlinien/TR03125/BSI_TR_03125_Anlage_M3_V1_3.pdf?__blob=publicationFile&v=3)) | §4.8 opening: renewal of *eines oder mehrerer Hashbäume* (one or several hash trees); A4.8-1: the function applies to *sämtliche* (all) covered archive objects; §2.4.4: parallel redundant trees, renewal of very large services can take months | Claude, through search-engine excerpts of the official PDF. **Partial text only** |
| M.3 V1.2.1, German, 15 March 2018 ([official PDF](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/TechnischeRichtlinien/TR03125/BSI_TR_03125_Anlage_M3_V1_2_1.pdf?__blob=publicationFile&v=2)) | Same opening sentence of the renewal function; recommendation of several parallel redundant trees with different hash algorithms; protection gap for the duration of renewal | Claude, search-engine excerpts. Partial text only |
| M.3 V1.1, German, 18 February 2011 ([official PDF](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/TechnischeRichtlinien/TR03125/BSI_TR-ESOR_M3.pdf?__blob=publicationFile)) | §2.4.4 step 1: new hash values for all stored archive objects; same "one or several hash trees" wording | Claude, search-engine excerpts. Partial text only; superseded version |
| TR-ESOR-E V1.2.2, English ([official PDF](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Publications/TechGuidelines/TR03125/TR-03125_E_v1_2_2.pdf?__blob=publicationFile&v=3)) | If the middleware maintains several redundant hash trees, several evidence records are returned | Claude, search-engine excerpt. Related annex, older version |
| M.3 V1.3, English ([official PDF](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Publications/TechGuidelines/TR03125/PrevVersion-1_3/BSI_TR_03125_TR-ESOR-M3_V1_3_EN.pdf?__blob=publicationFile&v=3)) | §2.4.4, §4.8, A4.8-1, A4.8-3 ("one or several new ArchiveTimeStamps shall be created"), A4.8-4, A4.8-7 | **Read directly by the Research Lead** and reported in Directive 6.0. Claude could not obtain the PDF body from this environment and has not independently read A4.8-3 or A4.8-4 |

The block on downloading the PDFs from this environment was not worked around.

**Version.** BSI's guideline for TR-ESOR dated January 2024 names v1.3 as the current version. The Research Lead's link to
the English V1.3 annex is under a path named `PrevVersion-1_3`, which suggests a later version may exist. We did not find
one and did not establish that none exists. Check before submission.

## Six things to keep apart

| | Required by the text as far as read | Room left to an implementation, as far as read | Not established |
| --- | --- | --- | --- |
| **Renewal scope**: which objects must be re-hashed | All archive objects held in storage and covered by the middleware (A4.8-1, §2.4.4) | How the work is ordered and divided in time: we saw no rule on object order | Exceptions or qualifications in text we did not read |
| **Hash-tree construction scope**: how many trees | New hash values are organised in hash tree(s) according to the ERS standards | One **or several** trees (§4.8 opening). Additional parallel trees with other hash algorithms are recommended (§2.4.4, A4.8-7) | How objects may be partitioned across non-redundant trees during one renewal, and any constraints on that |
| **Evidence group**: which objects share a proof structure | Follows ERS (RFC 4998 §4.2, RFC 6283): a reduced hash tree proves membership under a timestamped root | A tree may cover one data object, a data object group, or many objects | Grouping policies of actual products |
| **Timestamp issuance scope**: how many timestamps | The closing archive timestamp(s) must meet the guideline's requirements on qualified timestamps | "One or several new ArchiveTimeStamps" (A4.8-3 in English V1.3, **as verified by the Research Lead**) | Whether timestamps for different trees must be requested together |
| **Independent commitment unit**: what can become final on its own | No sentence we read states that the entire renewal is one atomic transaction | Separate trees with separate timestamps could in principle be closed at different times | Whether the guideline, its conformance tests (TR-ESOR-C) or certification practice treat partial completion as acceptable |
| **Time at which renewed evidence becomes usable** | Evidence over an object cannot exist before a timestamp over a root that covers it. §2.4.4 warns of a protection gap while renewal runs | Anywhere between per-tree closing and a single closing at the end, depending on the construction | When certified products actually expose renewed evidence records to verifiers. **No operational measurement was found** |

## How the models map onto this

| Model | Status in the paper |
| --- | --- |
| G1, per object | A model. Expressible in ERS as read; inefficient in timestamps; no evidence of operational use |
| G2, fixed groups | A model. ERS supports data object groups; the choice of PyPI projects as groups is ours |
| G3, sequential batches | A model compatible with "one or several hash trees". Not shown to be a certified procedure |
| G4, whole archive | **A limiting case** motivated by the requirement to re-hash all covered objects and by the described protection gap. Not the only conformant structure and not an observed one |

## Before submission

1. A person with the current PDF (German is authoritative for the German guideline) reads §2.4.4 and §4.8 end to end,
   including footnotes, and confirms the rows above.
2. Confirm whether a version later than 1.3 is in force.
