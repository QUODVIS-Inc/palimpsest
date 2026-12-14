# Asking for review

Palimpsest has had no external review. This file holds what to send and where, so that asking is a matter of
copying a paragraph rather than composing one each time. Nothing here has been sent; the maintainer decides what
goes out.

## What to ask for

Not "please endorse this". The useful question is narrower, and it is the one the benchmark is least able to
answer about itself:

> Is there a condition under which this benchmark would rank a scheme in a way you believe is wrong?

A single concrete answer to that — a wrong verdict, a scenario that could not happen, a statistic used in a way
that does not support the claim — is worth more than a general opinion, and there is an issue template for it
("Benchmark problem").

## Where it is on topic

| Venue | Why | What they would care about |
| --- | --- | --- |
| IETF **LTANS** (long-term archive and notary services) | RFC 4998 evidence records and RFC 3161 timestamps are implemented here as reference schemes | Whether the evidence-record semantics and the renewal model match the RFCs, and whether the verifier's policy is realistic |
| NIST **pqc-forum** | The scenarios are anchored to FIPS 203/204 and NIST IR 8547 dates | Whether the migration dates and the break families are stated correctly, and whether anything reads as a security claim about the algorithms |
| **Open Quantum Safe** community | The protocol track overlaps their measurements, but theirs are real and this one is modelled | Whether the network model is too crude to be useful, and what a testbed would show instead |
| Digital preservation community (iPRES, Open Preservation Foundation) | The people who actually operate archives with retention measured in decades | Whether the packs' retention and sensitivity periods and the operator's capacity resemble real archives |
| An AI-evaluation venue (workshop or benchmark track) | The agent track and the report-card design | Whether the agent environment leaks information, and whether the leaderboard separates submission kinds adequately |

## The paragraph to send

> I have built an open benchmark for the post-quantum transition and I am looking for the flaw in it rather than
> for approval. It runs archive schemes, decision-making agents and TLS handshake configurations through every
> break year on a grid — with real signatures, real encryption and measured message sizes — and reports the
> earliest break year from which each is safe in every condition, so that no assumption about when cryptography
> breaks is needed. It deliberately does not measure whether any algorithm is secure, and does not evaluate
> side-channel or fault-injection resistance. The one question I would most like answered: is there a condition
> under which it would rank a scheme in a way you believe is wrong? Code, results and a technical report:
> https://github.com/QUODVIS-Inc/palimpsest (Apache-2.0; archived with a DOI).

## Before sending

* [ ] `docs/PAPER.md` reads correctly to someone who has not seen the repository.
* [ ] Every claim in the report traces to a file in `results/` or a test (`REPRODUCE.md` lists the hashes).
* [ ] The limitations section says what you would be embarrassed for a reviewer to discover unaided.
* [ ] The research-preview notice is on the README, the report and every release.
* [ ] You are prepared for the answer to be that something is wrong, and to publish the correction.

## After

Record each response in `QUALITY.md`, including the ones that disagree, and link the issue if there is one. A
benchmark that lists its criticisms is more credible than one that lists its endorsements.
