# Weakness catalog

Each entry names a way a long-term archive can fail, the conditions under which the model shows it, the numbers behind that (taken from docs/legacy/RESULTS.md, docs/legacy/RESULTS_V3.md and docs/legacy/RESULTS_LEGAL.md, which are generated from the files in `results/`), what to check in a real implementation, and what helps. All numbers are outcomes of the simulation model, not measurements of any real service. "Tool check" says what the real BSI ERVerifyTool run in `conformance/` shows about the mechanism.

Terms: lead = years between the operator learning of a break and the break; margin < 0 = the verifier's policy lags the true break; false accept = a rewritten or forged record is accepted; false reject = a genuine record is rejected.

| ID | Weakness | Hits | Tool check |
| --- | --- | --- | --- |
| W1 | Re-signing without binding to time | `s3_naive_resign` | not applicable (no standard evidence format) |
| W2 | Verifier policy later than the real break | all schemes with a time check | the tool applies the same rule (see W3) |
| W3 | Policy date too early or too tight | per-record schemes, ERS | reproduced, `ers_der_check.py` |
| W4 | Renewal not finished before the break (late warning) | all renewing schemes | not applicable |
| W5 | Renewal capacity | per-record schemes more than ERS | not applicable |
| W6 | Timestamp authority outage in the renewal window | all TSA-based schemes | not applicable |
| W7 | Timestamp authority adopts new algorithms late | all TSA-based schemes | not applicable |
| W8 | Evidence that links records to each other (hash-tree renewal) breaks as a whole | `ers_rfc4998` | reproduced, `ers_der_check.py` |

## W1. Re-signing without binding to time

**Conditions.** A scheme replaces the old signature with a new one over the record and the old signature, but nothing proves when the new signature was made.
**Mechanism.** After the old algorithm is broken, the adversary can produce an old-looking signature and then re-sign it honestly with the new algorithm. The verifier sees a valid new signature over a valid-looking old one.
**Evidence.** `s3_naive_resign` accepts forgeries in every legal scenario and in 30 of 43 development scenarios where the verifier policy is on time or early; the time-bound schemes accept none of those 43 (Wilson upper bound 0.08). In the 60 development scenarios the share of scenarios with a false accept is 0.65 [0.52, 0.76] for `s3_naive_resign` against 0.00 [0.00, 0.06] for the time-bound schemes.
**Check in an implementation.** Does every renewal carry a trusted time that the verifier compares with the break date of the algorithm being replaced?
**Helps.** A timestamp, or a chain whose links are checked in time order (RFC 4998 section 5.3).

## W2. Verifier policy later than the real break

**Conditions.** The verifier stops accepting an algorithm only after the break has happened (margin < 0).
**Mechanism.** The adversary rewrites a stored record in the gap. A later honest renewal then covers the rewrite, so the rewritten record carries a chain that is valid by the verifier's own policy.
**Evidence.** Development set 0.3, margin < 0: `s3t_resign_timed`, `lta_per_record` and `ers_rfc4998` accept a rewrite in 15 of 17 scenarios (0.88 [0.66, 0.97]); with margin >= 0 they accept in 0 of 43. In the legal scenarios the three time-bound schemes have a false accept in 6 of 6 scenarios where the policy date is strictly later than the break, and in none of the 32 where it is earlier (Wilson upper bound 0.11).
**Check in an implementation.** Where does the verifier get the date after which it rejects an algorithm, and who can move it? Is it earlier than the earliest credible break?
**Helps.** Policy dates set from the conservative end of published guidance; dropping an algorithm on a warning, not on a confirmed break.

## W3. Policy date too early or too tight

**Conditions.** The verifier rejects an algorithm from a fixed date (for example the dates in NIST IR 8547, BSI TR-02102-1 or the UK and Japanese roadmaps, see README) and records that were not renewed before that date become unverifiable.
**Mechanism.** Everything that was not moved to a new algorithm before the date is rejected, genuine or not.
**Evidence.** docs/legacy/RESULTS_LEGAL.md: at lead 0, the per-record schemes reject 36% of genuine claims for the 2031 date and 28% for the 2035 and 2036 dates; `ers_rfc4998` rejects 0%.
**Tool check.** The tool's algorithm catalog gives SHA-1 an end date of 2015-12-31 and judges an algorithm at the time of the next timestamp. `ers_der_check.py` shows the same rule on real DER: a SHA-1 chain renewed into SHA-256 on 2012-06-01 and on 2015-12-31 is suitable, one renewed on 2016-01-01 and on 2020-06-01 is not, and so is a chain that is only timestamp-renewed with SHA-1. The date boundary is inclusive of the end date, which is the mapping this model uses for "by end of X".
**Check in an implementation.** Is the policy date applied at the time of the next timestamp, or at the time of verification? The two give different answers for old records.
**Helps.** Hash-tree renewal into the new algorithm before the date, in batches.

## W4. Renewal not finished before the break

**Conditions.** The operator learns of the break late (lead <= 0).
**Mechanism.** Records are still protected by the broken algorithm when the break arrives, so verification fails for them or, with a lenient verifier, accepts forgeries.
**Evidence.** Development set, lead <= 0 (21 scenarios): every scheme that rejects forgeries rejects 0.95 [0.86, 1.00] of genuine claims in the 10 years after the break and 0.98 [0.95, 1.00] over 30 years; lenient `s0_lenient` accepts forgeries in 1.00 [0.85, 1.00] of scenarios. With lead > 0 (39 scenarios) the false rejects drop (see docs/legacy/RESULTS.md section A).
**Check in an implementation.** How long does a full renewal of the archive take, and when does the operator get a warning?
**Helps.** Advisory feeds, renewal started on the first credible warning.

## W5. Renewal capacity

**Conditions.** Records per year that can be renewed is small compared with the archive size.
**Mechanism.** Per-record schemes need one operation per record and algorithm change; ERS shares one timestamp across a batch.
**Evidence.** Scenarios with capacity <= 10 (renewal takes 15+ years), margin >= 0: false rejects in the 30-year window are 0.95 [0.84, 1.00] for `s3t_resign_timed`, 1.00 [1.00, 1.00] for `lta_per_record` and 0.53 [0.27, 0.80] for `ers_rfc4998` (n=15 each). Named scenario `heavy-load`: at lead +2 and +10, `ers_rfc4998` rejects 0.00 of genuine claims while the other time-bound schemes reject 1.00. Signing operations per record in the development set: 2.36 for the per-record schemes, 0.03 for `ers_rfc4998`.
**Check in an implementation.** Measure signing operations and wall-clock time of a full renewal on a copy of the archive.
**Helps.** Batching under shared timestamps (RFC 4998 hash trees).

## W6. Timestamp authority outage in the renewal window

**Conditions.** The timestamp authority issues no tokens for some years and no second authority is available.
**Mechanism.** Renewals due in the outage are late; if they pass the policy date the records are lost (see W3).
**Evidence.** Margin >= 0 scenarios, false rejects in the 30-year window: with an outage 0.53 [0.29, 0.76] (`s3t_resign_timed`), 0.89 [0.73, 1.00] (`lta_per_record`), 0.59 [0.33, 0.80] (`ers_rfc4998`), n=15; without an outage 0.65, 0.74 and 0.43 (n=28). The named scenario `outage-in-renewal` shows each scheme's result at leads -3 to +10.
**Check in an implementation.** Is there a fallback authority, and are its tokens accepted by the verifier?
**Helps.** More than one authority; renewal ahead of the policy date.

## W7. Timestamp authority adopts new algorithms late

**Conditions.** The authority signs with an algorithm the operator has already moved away from.
**Mechanism.** The operator cannot obtain a token with the new algorithm in time.
**Evidence.** Development set, TSA lags by 2 or more years (30 scenarios): see docs/legacy/RESULTS.md section A; named scenario `tsa-slow`.
**Check in an implementation.** Which algorithms does the authority offer now, and what is its published plan?
**Helps.** Contract terms, a second authority.

## W8. Evidence that links records to each other

**Conditions.** Hash-tree renewal puts all records into one new tree whose leaf for each record is H(H(data) || H(earlier chains)).
**Mechanism.** The new chain is only as good as the link to the old chains. A change in any earlier chain, or in the data, breaks the link.
**Tool check.** `ers_der_check.py`: the real tool accepts a valid chain after one and two hash-tree renewals (SHA-512, SHA3-512) and rejects it when the data change, when a tree entry is replaced, when a renewal hashes something else, and when the link to the earlier chains is wrong (16 of 16 cases agree with the expected verdict). The tool does not check timestamp certificate paths or revocation offline, so it cannot show a forged token with a valid chain.
**Check in an implementation.** Does the verifier recompute the link over the whole earlier sequence, in DER, or does it trust a stored flag?
**Helps.** Using an independent verifier on exported evidence records.

## What this catalog does not cover

Key compromise of the operator, loss of the stored data itself, and weaknesses of the verifier's own code are outside the model. Post-quantum timestamp tokens (ML-DSA) were not exported to DER or checked with the tool, because the tool cannot read a token without a certificate and no library here builds an ML-DSA certificate.
