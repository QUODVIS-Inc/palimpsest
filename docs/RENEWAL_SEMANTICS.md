# PAL-22: what "renewing a record" means in actual systems

Question: the integrity model spends one unit of a yearly capacity per record renewed, and treats a signature break
and a hash break identically. For which real operations is that a reasonable description?

Sources were read on 16 December 2026. "Permits" is what the specification allows; "systems" is what a named system or
guideline does. Where neither could be established from a primary source, the cell says **unverified**.

## The operations

| operation | read the archived data? | read evidence? | batchable? | per-record work | likely dominant resource | natural unit | measurable as | in the current model |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Timestamp renewal** (ERS) | no | yes: the last timestamp of each record | yes: one token can cover many records through a hash tree | hash the old timestamp; store a reduced hash path | evidence I/O; TSA requests only per batch | batch | records per evidence pass; tokens issued | **poor fit.** A per-record `C` does not bind by construction |
| **Hash-tree renewal** (ERS) | **yes, every object** | yes: the whole sequence of each record | the new token, yes; the rehashing, no | read and hash the object and its evidence sequence | storage read I/O, then hash CPU | bytes | bytes read per day | **partial fit.** Per-record work is real, but cost is proportional to size, not 1 per record |
| **Individual evidence renewal** (e.g. a PAdES-B-LTA document time-stamp) | yes: the token covers the file's byte range | yes: validation material in the file | not in this format | read the file, obtain a token, write an incremental update | TSA requests and file I/O | records, and bytes | tokens per day, bytes per day | **best fit** for a per-record `C`, especially if TSA quota binds |
| **Data-object rehashing** (alone) | yes | no | n/a (no token by itself) | read and hash | read I/O | bytes | bytes per day | a component of hash-tree renewal. On its own it proves nothing about time of existence |
| **Signature algorithm migration** (issuer or TSA moves to a new scheme) | no | no | n/a | none for existing records until they are renewed | engineering and procurement lead time | calendar time | date the TSA offers the scheme | corresponds to the readiness time `z - L + D`, not to `C` |
| **Hash algorithm migration** | yes, when carried out for existing records: it is hash-tree renewal | yes | as hash-tree renewal | as hash-tree renewal | read I/O | bytes | as hash-tree renewal | as hash-tree renewal |
| **Key rewrapping** | no (wrapped keys only) | no | unverified in general; depends on key hierarchy | unwrap and wrap one key | KMS/HSM operations | keys | keys per second | **not an integrity operation.** Belongs to the confidentiality track |
| **Full re-encryption** | yes, read and write | no | no | read, decrypt, encrypt, write | read and write I/O | bytes | bytes per day | **not an integrity operation.** Changes ciphertext; does not by itself extend evidence of existence |

"Likely dominant resource" is reasoning from the operation's steps. None of it has been measured by this project.

## Primary sources, by claim

| claim | source and location |
| --- | --- |
| Two renewal modes exist; which is required depends on what weakened. Timestamp renewal for a compromised TSU key or weakened algorithms of the timestamp; hash-tree renewal when the hash algorithm of the trees weakens, where timestamp renewal is not sufficient | RFC 4998 §1.2, §5.2 |
| Timestamp renewal does not access the archived objects and may put many old timestamps under one new hash tree | RFC 4998 §5.2 |
| Hash-tree renewal hashes the data objects again and binds in the previous Archive Timestamp Sequence | RFC 4998 §5.2, steps 1–6 (see also reported erratum 7411 on the concatenation in these steps; status "Reported") |
| Renewal is to take place before the algorithms or certificates of the latest Archive Timestamp weaken or become invalid | RFC 4998 §5; RFC 6283 §4 |
| The XML syntax has the same division, with the same data-access difference and optional batching of timestamp renewal | RFC 6283 §4.2.1, §4.2.2 |
| A TSA sees only a hash and must not examine it, so a token costs the TSA the same whether it covers one record or a tree over millions | RFC 3161 §2.1 items 6 and 8 (the cost remark is our inference) |
| Tokens should be time-stamped again later to renew trust in the TSA's signature | RFC 3161 §4 |
| A long-term archive must work efficiently for large numbers of objects, should minimise the number of timestamps, and should minimise access to archived objects except when hash algorithms become insecure | RFC 4810 §5 (Informational) |
| Maintenance is to be performed on a schedule that considers algorithm strength | RFC 4810 §6 |
| A preservation service with storage must augment evidence before it can no longer be used; augmentation may add timestamps or renew hash trees; no fixed interval is prescribed in the clauses read | ETSI TS 119 511 V1.2.1, clause 7.15 (OVR-7.15-03), clause 7.14 |
| Protocols for preservation services, including evidence-record-based profiles | ETSI TS 119 512 V1.2.1. Table of contents and scope only; **clause-level behaviour unverified** |
| A B-LTA document time-stamp is embedded in the PDF and computed over a byte range covering the entire document | ETSI EN 319 142-1 V1.1.1, clause 5.4.3, clause 6.1 |
| German federal guideline: timestamp renewal needs no access to archive objects; hash-tree renewal needs fast read access to all of them, **can take on the order of months for very large archives**, creates a protection gap meanwhile, and parallel trees with different hash families are recommended | BSI TR-03125 Anlage M.3 V1.2.1, §2.4.3, §2.4.4, requirements A4.7-x and A4.8-x |
| LINCOS separates timestamp renewal (evidence service alone) from commitment renewal (owner retrieves the document), with periods of 2 and 10 years in its evaluation | Geihs, dissertation, TU Darmstadt 2018, §7.2.1, §7.4. The AsiaCCS 2017 paper itself was not re-read for this table |
| ELSA batches timestamp renewal over a dataset and recommits every file at commitment renewal | Muth et al. 2020 (arXiv:1810.11888) |
| How often operating archives actually renew, at what throughput, and in what order | **unverified.** No primary operational measurement was found |

## Audit of the assumption "a signature break and a hash break cost the same"

**It does not hold for ERS.** In `integrity_oracle`, a policy's target is a pair (successor signature, successor hash)
and reaching it costs one capacity unit per record whichever component broke. Under RFC 4998 the two cases differ in
kind: a signature-side break is handled by timestamp renewal, which reads no data and batches; a hash-tree break is
handled by hash-tree renewal, which reads every byte.

This matters for how existing results may be described, because **every headline grid (PAL-15, PAL-19, PAL-21) breaks
a signature algorithm (`ecdsa-p256`) and applies a per-record capacity of 1–300 records a year.** That combination
describes individually time-stamped documents (PAdES-B-LTA and similar). It does not describe signature-side renewal
of an ERS archive, where one pass over the evidence and one token can renew everything and the choice of order has no
effect.

## What the specifications permit and what systems do

The RFCs permit batching; they do not require it (RFC 6283 §4.2.1 words it as an optional optimisation). Whether a
particular deployment batches, and across how many records, is a property of the deployment. So "batchable" above
rules out assuming a per-record bottleneck; it does not establish that no deployment has one.

## Time scale

The model's clock is in years. TR-03125's "months" for hash-tree renewal of a very large archive is less than one
model step. A capacity constraint spread over years is therefore an assumption about an archive that needs several
years for one full pass, or about being warned late. Neither has been shown to be typical.

## Proposed design change for P1

1. Split the integrity track in two: **signature-side** (batch renewal: the questions are readiness and whether one
   evidence pass fits before the break) and **hash-side** (throughput in bytes read per year, with a distribution of
   object sizes).
2. State ordering results for per-record unit-cost renewal only, and name the setting (per-document timestamps).
3. For the hash side, start from unequal costs, where latest-expiration-first is already known to fail
   (`HETEROGENEOUS_RETENTION.md`).
4. Report capacity as "years needed for one full pass, divided by years of effective warning" rather than as records
   per year, so that it can be compared with a measurement if one is obtained.
