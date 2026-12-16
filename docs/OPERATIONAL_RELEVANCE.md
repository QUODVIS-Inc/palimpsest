# Can an operator choose the order? (PAL-37)

Checked 2026-12-16 by reading RFC 4998 and the source of three public codebases at the commits listed below. No
operator was interviewed, no deployment was observed, and no vendor was contacted.

Four levels are kept separate:

1. the standard **permits** it
2. a public implementation **implements** it
3. an operator can **configure** it without writing code
4. it is **used in the field**

## The first distinction: which renewal

RFC 4998, Section 5.2, defines two operations.

- **Timestamp renewal** hashes the previous archive timestamp and timestamps that hash. The archived data objects
  are not read. Several old timestamps may be collected under one new hash tree.
- **Hash-tree renewal**, needed when the hash algorithm itself weakens, reads and re-hashes every data object that
  still exists.

The size-dependent cost in this project's byte model exists only in the second operation. For timestamp renewal
the per-record cost does not grow with the object's size, so smallest-first has no mechanism there. **Every claim
about the value of size information is therefore a claim about hash-tree renewal (or another migration that reads
the content), not about evidence renewal in general.** Earlier documents in this repository did not make this
restriction explicit.

## Evidence by decision

| Decision | 1. Permitted | 2. Implemented | 3. Operator-configurable | 4. Used in the field |
| -- | -- | -- | -- | -- |
| Which objects go into one hash tree (batch composition) | Yes for timestamp renewal (explicit). RFC 4998 does not spell out multi-record hash-tree renewal | Bouncy Castle: the caller decides what is passed to `addData` / `addAllData` for an initial tree. Its `generateHashRenewalRequest` takes one `ERSData` | Not as a setting. It is an API choice for an integrator | Not established |
| Order of objects inside one tree | Irrelevant to completion time: all members are covered by the same timestamp. Bouncy Castle sorts the hashes | n/a | n/a | n/a |
| Order in which records or trees are renewed | Not restricted by RFC 4998 as far as read | Bouncy Castle and EU DSS provide per-record operations or digest builders and no scheduler. Order is whatever the calling program does | Not in these libraries | Not established |
| Batch size | Permitted | Caller-determined in Bouncy Castle | Not as an ERS setting. Archivematica has a `batch_size` option, but it is for its own job processing, not for evidence trees | Not established |
| Parallelism | Permitted | Archivematica: `concurrent_packages`, default half the CPU count | **Yes** (Archivematica, for ingest-type processing) | Exists as a shipped option. Use for renewal not established |
| Priority between waiting work items | Permitted | Archivematica: fixed priority by package type (DIP, then SIP, then transfer), FIFO within a type (`server/queues.py`, `_get_package_job_nowait`) | **No** setting for size-based or deadline-based order was found in the code read | Not established |
| Start date of a migration | Permitted (the operator decides when to begin) | Outside these libraries | Yes in the trivial sense: a cron entry or a change ticket | Not established from public sources |
| Incremental migration (renew part now, part later) | Permitted | Per-record APIs make it possible | Integrator-level | Not established |
| Evidence-renewal scheduling as a product feature | Permitted | Not found in the three codebases read. Archivematica has no RFC 4998 renewal in the code searched | No | Not established |

## Sources read

| Source | Version | What was read |
| -- | -- | -- |
| RFC 4998 | https://www.rfc-editor.org/rfc/rfc4998.txt, read 2026-12-16 | Section 5.2 |
| Bouncy Castle `bcgit/bc-java` | commit `bf18de6` (2026-12-12) | `pkix/.../tsp/ers/`, mainly `ERSArchiveTimeStampGenerator.java`, `ERSEvidenceRecord.java` |
| EU DSS `esig/dss` | commit `9f3af8f` (2026-10-14) | `dss-evidence-record-*` modules, `EvidenceRecordRenewalDigestBuilder.java` |
| Archivematica `artefactual/archivematica` | commit `440605e` (2026-12-07) | `src/archivematica/MCPServer/server/queues.py`, `settings/common.py` |

Commercial long-term preservation products, BSI TR-ESOR conformant middleware and hospital or government
deployments were **not** examined. "Not established" in column 4 means no evidence was collected, not evidence of
absence.

## What this allows and does not allow us to say

- Allowed: an integrator who builds hash-tree renewal on top of a public ERS library controls the order in which
  records are renewed, because the libraries impose none.
- Allowed: the evaluation is relevant to the design of such a scheduler, under a deadline imposed by an algorithm
  deprecation.
- **Not allowed:** that archive operators today choose between smallest-first and earliest-expiry ordering.
- **Not allowed:** that Archivematica users could obtain an ordering gain by configuration.
- **Not allowed:** that the ordering results apply to routine timestamp renewal.

## Update, Directive 5.3: the unit of commitment

The table above asks whether an operator can choose the *order*. A prior question decides whether the order matters at
all: when the new evidence becomes usable. BSI TR-03125 Anlage M.3 requires re-hashing all covered objects and speaks of one
or several hash trees (`STANDARDS_INTERPRETATION.md`). In the limiting case of one commitment for the whole archive, no
object is protected until all are. Whether operating systems work that way was not established. Sources, levels of
evidence and results are in `EVIDENCE_COMMITMENT.md`.
