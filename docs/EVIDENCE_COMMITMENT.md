# When does a re-hashed object become protected? (PAL-42)

Written 2026-12-16. Read this before any result about renewal order.

## Summary

Re-hashing an object protects nothing by itself. The object is protected when a new archive timestamp covering it
exists. Every renewal-order result in this repository up to Directive 5.2 assumed that this happens object by object. If
instead renewed evidence for all objects becomes usable at one common commitment event, **the order of objects does not
change how many are protected at any break time** (assumptions: `COMMITMENT_PROPOSITION.md`).

We analyze whole-archive commitment as a limiting case motivated by the hash-tree renewal procedures described in BSI
TR-03125. The guideline requires re-hashing all covered objects and speaks of one or several hash trees; it is not read
here as mandating a single commitment. See `STANDARDS_INTERPRETATION.md`. (Corrected in Directive 6.0; the first version
of this file stated the guideline's requirement more strongly.)

## Four structures

| | New evidence exists for an object when | Can reordering objects help? |
| --- | --- | --- |
| **G1** | that object has been processed | Yes |
| **G2** | every member of its fixed unit has been processed | Reordering *units* can. Reordering members inside a unit cannot |
| **G3** | the batch it happened to fall into is full and closed | Yes; batch composition is decided by the order |
| **G4** | every object in the archive has been processed | No, if the set of objects processed is fixed. See the exception |

Figure: `figures/d53/fig1_commitment.svg`.

## What the sources say

Three levels are kept apart: a standard **permits** it, a public library **can express** it, someone **does** it.

| | Permitted by the standard as read | Expressible with a public library | Described or required by an operational guideline | Observed in operation |
| --- | --- | --- | --- | --- |
| G1 | RFC 6283 §4.2.2 begins by selecting the archive objects to renew, and an evidence record belongs to one archive object. We read this as allowing a renewal that covers one object. RFC 4998 §5.2 is worded in terms of the objects referred to by the initial Archive Timestamp; we read it the same way for a record over one object, with less confidence | Bouncy Castle `bf18de6`: `ERSEvidenceRecord.generateHashRenewalRequest` and `renewHash` take one `ERSData` | No. One timestamp per object is at odds with RFC 4810 §5 (minimise the number of timestamps) | **Not established** |
| G2 | Yes: a data object group is hashed and proved as a unit (RFC 4998 §4.2, RFC 6283) | Bouncy Castle: the `ERSData` can be a group | Not examined separately | **Not established** |
| G3 | Sharing one new timestamp among several objects through reduced hash trees is the normal construction in both RFCs. Renewing an archive in several instalments is not forbidden by the clauses read and not described by them either | Requires integrator code | Not as such. TR-03125 foresees separate hash trees for separate tenants, which partitions an archive by owner | **Not established** |
| G4 | Yes | Yes | **Not as a mandate.** TR-03125 M.3 requires new hash values for all covered archive objects (A4.8-1), speaks of one or several hash trees (§4.8), warns of a protection gap while renewal runs and recommends redundant trees (§2.4.4). G4 is a limiting case motivated by this text | Conforming products exist; **no measurement of a renewal and no observation of its commitment structure was found** |

### How these sources were read

- RFC 4998 and RFC 6283: the published texts, through a fetch tool that returns extracted text.
- Bouncy Castle: source at commit `bf18de6`, read directly. Nothing was compiled or run. EU DSS at `9f3af8f` offers
  renewal digest builders (`buildHashTreeRenewalDigestGroup`) and no scheduler.
- **BSI TR-03125 M.3: indexed excerpts of the official PDFs (V1.2.1 and V1.3) returned by web search.** Direct download
  of the PDF was blocked from this environment and was not worked around. The excerpts include §2.4.4, A4.8-1 and the
  sentences paraphrased above. The full normative text, including any exception or footnote qualifying "all objects",
  has **not** been read end to end. A reviewer with the PDF should check §2.4.4 before this is cited in a paper.
- No claim here is legal advice about conformance.

## Results

`scripts/pal42.py`, `results/pal42.json`. 41,000 observed file sizes, no retention expiry, no commit latency. Points of
objects protected, smallest-first minus a size-free order.

Host profile (read + hash measured on one VM, size-dependent share 0.97):

| lambda (full pass / window) | G1 | G3, B=100 | G3, B=1,000 | G3, B=10,000 | **G4** |
| --: | --: | --: | --: | --: | --: |
| 0.75 | +4.0 | +4.0 | +3.9 | +6.7 | **0** |
| 1 | +11.9 | +11.9 | +11.8 | +17.0 | **0** |
| 1.5 | +31.3 | +31.3 | +31.1 | +36.9 | **0** |
| 2 | +46.4 | +46.4 | +46.5 | +46.4 | **0** |
| 4 | +66.4 | +66.4 | +66.4 | +59.1 | **0** |

High-latency profile (200 ms per object, share 0.07): G1 gains 1.1 to 3.9 points, G4 gains 0.

G2, with the 1,500 PyPI projects as units, host profile, lambda = 2: ordering units by processing time per file protects
95.2%; a random unit order protects 47.7% on average over 2,000 orders (95% of orders between 12.3% and 84.6%); changing
only the order *inside* units changes nothing. The 25.0% first reported for a random unit order was a single draw
(PAL-49, `REFERENCE_ORDER_AUDIT.md`). The "size-free order" of the table above is one size-independent random order
(seed 53); the mean gain over 2,000 orders at lambda = 2 is +47.0 for G1.

The expectation written down beforehand that the G3 gain shrinks as B grows was **not** borne out: at B = 10,000 (five
batches) it is larger than G1 at lambda up to 1.5. With few, large batches the size-aware order also moves whole batch
boundaries before the break.

### Commit latency

If closing a unit costs time (`tau`), small units become expensive. Host, lambda = 2, `tau` = 1% of the window per
timestamp: with B = 100 (410 timestamps) smallest-first protects 23.9% and the size-free order 16.6%; with B = 1,000 it
is 91.8% against 40.9%. So "commit more often" is not free, and G1 is not automatically the best structure.

## The exception under G4

If objects whose retention ends during the pass may be skipped, the order changes *which* objects are skipped, hence
the length of the pass, hence the single commit time. Two objects: A takes 10 and is kept until 100; B takes 1 and is
kept until 5; the hash breaks at 10.5. A first: B's retention has ended when it is reached, the tree closes at 10, A is
protected. B first: the tree closes at 11, A is not protected. (`tests/test_directive53.py`.)

This is latest-expiration-first doing its usual work: put last what can be dropped.

## What follows for this project

1. Results about the value of renewal order are conditional on G1, G2 with several units, or G3 with several batches.
   They must not be stated for "ERS" or for TR-ESOR without that condition.
2. For a G4 archive the levers are the ones that shorten or advance the full pass: start earlier, more throughput,
   parallel trees. The question becomes `P(full pass + closing time < time to break)`.
3. The most decision-relevant choice may be the structure itself: splitting one tree into several changes the outcome
   by more than any ordering rule can inside G4. This repository has not evaluated the security, audit or conformance
   consequences of splitting, and does not recommend it.
