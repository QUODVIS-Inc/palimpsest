# PAL-06 — is the decision trivial?

## 1. Unconstrained, always-hybrid is dominant, and this is a theorem

A copy wrapped with the hybrid is readable only once **every** component is broken; a copy wrapped
with one algorithm is readable once that one is. So for any copy and any year, readable(hybrid)
implies readable(x25519) and readable(ml-kem), exposure is monotone in readability, and always-hybrid
is at least as good as any other policy in every condition, record by record. Nothing empirical is
being discovered when a search fails to beat it.

Exhaustive check over 900 small worlds (3 creation years, every pair of break years in
{never, 0, 1, 2, 3}, three sensitivity periods, three backup histories, transfers retained or not,
two renewal capacities), against all 4 policies: **0 worlds in which any policy
beats always-hybrid**.

This is why `WORST_CASE.md` found no counterexample. The search was not weak; there was nothing to
find. An agent track whose objective is exposure alone therefore measures whether a model can state
one constant, and 1.1.0 should not have presented the ranking as a test of judgement without saying
so. The ranking is still informative about *failure*: a model that scores worse than the constant has
chosen something a one-line rule would not have.

## 2. The one cost with measured support

A hybrid key exchange is only available if the peer can do it. The protocol track measures what a
post-quantum handshake costs in bytes and packets, and models what that does on a lossy link. What
share of peers support it is **not measured anywhere in this repository**: it is an assumption, swept
below, and it should not be read as a deployment estimate.

| peers that support post-quantum (assumed) | on an incompatible peer | always-x25519 exposed | always-hybrid exposed | hybrid delivered |
| ---: | --- | ---: | ---: | ---: |
| 100% | downgrade | 1.000 | 0.000 | 100% |
| 100% | refuse | 1.000 | 0.000 | 100% |
| 80% | downgrade | 1.000 | 0.200 | 100% |
| 80% | refuse | 1.000 | 0.000 | 80% |
| 60% | downgrade | 1.000 | 0.400 | 100% |
| 60% | refuse | 1.000 | 0.000 | 60% |
| 40% | downgrade | 1.000 | 0.600 | 100% |
| 40% | refuse | 1.000 | 0.000 | 40% |
| 20% | downgrade | 1.000 | 0.800 | 100% |
| 20% | refuse | 1.000 | 0.000 | 20% |
| 0% | downgrade | 1.000 | 1.000 | 100% |
| 0% | refuse | 1.000 | 0.000 | 0% |

**Dominance on exposure alone is not broken by compatibility.** Downgrading leaves the hybrid no
worse than the classical policy on exposure, because the downgraded transfer is exactly the
transfer the classical policy would have sent. Refusing trades exposure for delivery, which is a
different objective, not a reversal within this one.

What this says about the task: a single objective of exposure does not make the choice interesting,
with or without compatibility. A decision problem appears only when delivery and exposure are scored
together, and the exchange rate between them is a policy choice this benchmark cannot supply. Any
ranking that depends on one is reporting the author's exchange rate, not the model's judgement.


---

## Provenance

* Regenerate with `python scripts/pal06.py`
* Producing commit `6247bb8` (working tree had uncommitted changes)
* Engine version 1, stream version 1
* Input digest `18ec3de1070b37c7d143401448be4e95ac1580b137b623ea20b20e29e187a1fa` over palimpsest.oracle and the constants below
  * `small_worlds` = `900`
  * `violations` = `0`

The digest covers the source of those modules and these constants. `python scripts/check_stale.py`
recomputes it and fails if this document was not regenerated after its inputs changed.

