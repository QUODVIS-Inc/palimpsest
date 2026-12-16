# Empirical calibration (PAL-25) and calibrated re-evaluation of PAL-31

## 1. Design of the re-evaluation

Written and committed before `scripts/pal31_calibrated.py` was first run. Exploratory: it does not use, and must not
be used to tune, the confirmation experiment PAL-26.

**What is from data, what is measured, what is assumed**

| Input | Source | Status |
| -- | -- | -- |
| Object sizes | Resampled with replacement from 41,000 PyPI file sizes (`data/pypi_sample/`) | observed, but not a preservation archive |
| Cost profile `host` | `t = a + b·size` fitted to read+SHA-256 after `fadvise(DONTNEED)` on the measurement host | measured, host-specific |
| Cost profile `remote` | a = 20 ms, b = 1 / (100 MB/s) | **assumed** |
| Cost profile `high-latency` | a = 200 ms, b = 1 / (200 MB/s) | **assumed** |
| Retention deadlines | five simulated scenarios, below (Tier 4) | **simulated** |
| Break times | uniform on [0.5w, 1.5w], w = full pass / λ, λ ∈ {0.5, 1, 2, 4} | **assumed** |

Retention scenarios, in units where the full pass takes 4: **A** expiry uniform on [0.5, 20], independent of size;
**B** same marginal, positive rank correlation with size (small objects expire first); **C** same marginal, negative
rank correlation (large objects expire first); **D** by file kind (wheel: uniform on [0.5, 6], other: [4, 12], sdist:
[10, 20]; the mapping is invented); **E** one common expiry of 20 for every object.

**Cells.** 3 profiles × 5 scenarios × 4 values of λ = 60 cells; 60 archives of 1,000 objects per cell, seed 39; 200
break times per archive. Every policy is evaluated on the same archives and break times.

**Policies.** oldest-live-first, random-live, earliest-expiration-first, latest-expiration-first (LEF),
smallest-live-first, cost-aware (size divided by the share of 40 training break times before the object's expiry).
No policy is selected per archive (PAL-38 found that selection adds 0.009 points over cost-aware).

**Primary quantity.** At-risk continuity: the share of objects with expiry after the break whose renewal committed
strictly before the break, averaged over break times with at least one object at risk.

**Contrasts.** smallest − LEF (value of using size); cost-aware − smallest (value of adding expiry to size).

**Start time against order.** On the same archives, LEF started earlier by 10%, 25% and 50% of *w*, and LEF with
throughput doubled, are compared with smallest-live-first started on time.

**Secondary utility.** The same policies scored by the share of at-risk *bytes* protected, plus largest-live-first,
to look for cases where smallest-first fails.

**Not adjustable after seeing results:** the cells, the policies, the primary quantity and the two contrasts. Anything
added later is to be labelled post hoc.
