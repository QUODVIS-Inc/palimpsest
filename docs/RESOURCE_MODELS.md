# PAL-24: resource-sensitive renewal models

Code: `palimpsest/resources.py`. Examples and checks: `python scripts/pal24.py` writes `results/pal24.json`;
`tests/test_resources.py`. All parameter values in this document are synthetic (class D). The yearly record-count model
in `integrity_oracle.py` is unchanged.

## 1. Which break calls for which renewal

"A hash algorithm broke" and "a signature algorithm broke" are not enough to determine the work. What matters is where
the algorithm is used. For an ERS evidence record (RFC 4998 §1.2, §5.2):

| what weakened | where it is used | renewal required | reads the data objects? | profile |
| --- | --- | --- | --- | --- |
| signature algorithm or key | the TSA's signature on the latest token | timestamp renewal | no | A |
| hash algorithm | only inside the TSA's signature on the latest token | timestamp renewal | no | A |
| hash algorithm | the hash trees over the data objects (and so the token's message imprint) | hash-tree renewal | **yes, all objects under it** | B |
| hash algorithm | both of the above | hash-tree renewal, with a token that does not use it | yes | B |
| signature or hash algorithm | a per-document time-stamp (PAdES-B-LTA, EN 319 142-1 cl. 5.4.3) | a new document time-stamp over the file | yes, that file | C |
| a hash algorithm the archive uses only for something that is not evidence (e.g. deduplication) | — | none, for evidence continuity | — | none |

## 2. One executor, three profiles

Work items are processed in some order, grouped into batches. A batch is **committed** at

    (time its last item finishes) + (tree construction) + (token latency)

and a record is continuous through a break at `z` iff the commit time of its batch is strictly before `z`.

| | item | per-item work | batch |
| --- | --- | --- | --- |
| A, aggregated timestamp renewal | an existing latest timestamp and the records under it | evidence read + per-record evidence update | many items per token |
| B, hash-tree renewal | a data object | read stage (size / bandwidth + per-object overhead) and hash stage (size / throughput), serial or pipelined | many items per token |
| C1, document, equal cost | a document | a constant | one |
| C2, document, fixed + size | a document | fixed + size / bandwidth | one |
| C3, document, heterogeneous | a document | arbitrary | one |

**Partial completion.** Objects that have been read and hashed but whose batch has no token yet are not protected. In
the example in `results/pal24.json`, 100 objects are all hashed by day 100, the break is on day 100.5 and a token takes
a day: a single batch protects 0 objects and batches of 10 protect 90.

**Not modelled:** TSA rate limits, token failure and retry, validation-data collection, write bandwidth for updated
evidence, contention with production traffic, outages inside the event-driven executor.

## 3. Profile A is not O(1)

One million records, one token, illustrative unit costs (evidence read 17 ms, per-record update 1.7 ms):

| records under each existing timestamp | evidence reads | days to commit |
| ---: | ---: | ---: |
| 1 | 1,000,000 | 0.231 |
| 100 | 10,000 | 0.033 |
| 10,000 | 100 | 0.0310 |
| 1,000,000 | 1 | 0.0310 |

The number of evidence reads is set by how the previous evidence was built, over six orders of magnitude here. Whether
that matters depends on unit costs that have not been measured (PAL-25).

## 4. When order stops mattering

120 work items of equal duration (60 protecting one record each, 60 protecting nine), break after 80 items' worth of time:

| items per batch | protected, small groups first | protected, large groups first |
| ---: | ---: | ---: |
| 1 | 240 | 560 |
| 10 | 240 | 560 |
| 30 | 60 | 540 |
| 60 | 60 | 540 |
| 120 (one batch) | 0 | 0 |

With a single batch and serial processing, the commit time is a sum and **no order can change anything**: the outcome is
all or nothing. Negative result for ordering, and it covers the most natural way to use ERS.

With a single batch and pipelined I/O and CPU, order matters again, through the makespan (a two-machine flow shop):
20 I/O-heavy and 20 CPU-heavy objects commit at 40.25 or 25.25 depending on which go first, and at 50 either way when
serial. The relevant classical rule there is Johnson's, not anything about retention dates.

## 5. Profile C: what survives of I3 and I4

I3 and I4 are results for C1.

**Theorem I5 (agreeable costs).** *Records all exist when renewal starts; one executor; each record commits when it
finishes (plus a constant latency). Record `j` has cost `p_j > 0` and retention end `e_j`. Suppose `e_i > e_j` implies
`p_i <= p_j`. Then the order "latest retention end first, ties by smaller cost" maximises the number of at-risk records
(`e_j > z`) committed strictly before `z`, for every `z` simultaneously.*

**Proof.** For any `z` the at-risk records `{ j : e_j > z }` form a prefix of this order, and by the hypothesis that
prefix is in non-decreasing order of cost. For jobs available together on one machine, shortest-first maximises the
number completed before any common deadline (exchange argument). The order does not use `z`. ∎

* **Assumptions used:** no release dates; no batching; agreeability.
* **Validation:** equals the best of all `n!` orders on 400 random instances of up to 6 records at four break times each
  (test); 0 of 40,000 agreeable instances below the known-`z` optimum, against 6,544 of 40,000 when the same costs and
  dates are paired without the condition.
* **For C2** the condition reads: documents kept longer are not larger.
* **Prior work:** shortest processing time for the number of jobs completed by a common due date is textbook
  (a special case of Moore 1968). Nothing here is new mathematics.
* **Operational reading:** an operator can test the condition on their own inventory by sorting it by retention end and
  checking whether size is non-decreasing down the list. If it is not, the guarantee is gone.

**Counterexamples without agreeability.**

* *No order is optimal for every break time.* Renewal starts at 4.5. A has cost 2 and is kept to 10; B has cost 1 and is
  kept to 6. A break at 5.9 is survived by one record only under B-then-A; a break at 7.0 only under A-then-B. So there
  is no analogue of I4 for general costs, under any priority rule that does not know `z`.
* *Latest-first can be worse by any factor.* One record of cost `n` kept to 10 and `n` records of cost 1 kept to 9,
  break at `n + 0.5`: latest-first protects 1, the optimum protects `n`.

## 6. Normalised workload

    lambda = T_full_pass / W_eff

where `T_full_pass` is the time to process every item once with nothing else waiting. Conventions: with no items lambda
is undefined (`None`); with items and `W_eff <= 0` it is infinite.

For equal costs `1/C` and a fixed set `J` present at the start, `lambda = |J| / (C W_eff) = 1 / rho`, and Theorem I2
reduces to `K = min(|J|, C W_eff)`, i.e. the saved share is `min(1, 1/lambda)`. **That is the only case in which lambda
determines the outcome.** All five rows below have `lambda = 1` and 100 records:

| archive | protected | what lambda does not see |
| --- | ---: | --- |
| equal cost, all present, commit per record | 100 | — |
| equal cost, all present, one batch, token takes a day | 0 | commitment |
| one large and 99 small objects, large first | 49 | size distribution and order |
| the same objects, small first | 99 | order |
| equal cost, half the records arrive on day 80 | 70 | release times (the second term of the I2 min-cut) |

Rows 3 and 4 are scored at 99.5 and the others at the end of day 100.

Relation to I2: lambda is the reciprocal of the `t = s` term of the min-cut, normalised. I2 takes the minimum over all
`t`; lambda keeps one term. It is therefore usable as a screening number and not as a feasibility condition.

## 7. Correspondence with standards, and where it ends

| model element | grounded in | not grounded |
| --- | --- | --- |
| two kinds of renewal, and which reads data | RFC 4998 §1.2, §5.2; RFC 6283 §4.2; TR-03125 M.3 §2.4.3–2.4.4 | — |
| batching under one token | RFC 4998 §5.2; RFC 6283 §4.2.1 (optional) | batch sizes used by deployments |
| protection only from the new token | the structure of an Archive Timestamp (RFC 4998 §4.2, §5.2) | token latency values |
| per-document token over the whole file | EN 319 142-1 cl. 5.4.3 | fixed and per-byte cost values |
| serial or overlapped read and hash | implementation choice; not specified by the standards | which is typical |
| priority order as the operator's decision | nothing found | whether operators choose an order at all |

The last row matters: no source read so far describes an operator choosing a renewal order.
