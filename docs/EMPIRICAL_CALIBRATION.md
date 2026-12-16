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

## 2. The sample and the measurements

Numbers: `results/pal25.json`, recomputed in CI from the committed sample and raw timings.

**Sizes.** 41,000 files from 1,500 randomly drawn projects, 119.7 GB. Median 120 KB, mean 2.92 MB, 95th percentile
13.5 MB, maximum 109 MB. Standard deviation of log size 2.45. The largest 10% of files hold 85% of the bytes. (The
synthetic PAL-31 archives used a log-size standard deviation of 0.5 or 1.5, so the observed sample is more dispersed.)

**Host.** Firecracker VM, 2 logical cores of an Intel Xeon at 2.10 GHz, 7 GB RAM, ext4 on a virtual block device whose
underlying medium is unknown, Linux, Python 3.13.18, OpenSSL 3.5.9. Raw samples and host description:
`data/measurements/host_primitives.json`.

| Operation, 256 MiB file, median | MB/s |
| -- | --: |
| SHA-256, bytes in memory, one thread | 1,317 |
| read, warm page cache | 8,078 |
| read, after per-file `fadvise(DONTNEED)` | 2,603 |
| read + SHA-256, warm page cache | 1,142 |
| read + SHA-256, after `fadvise(DONTNEED)` | 1,082 |

| Operation | Result |
| -- | -- |
| 8,192 files of 16 KiB, read + SHA-256, after `fadvise` | 139 MB/s |
| 2 files of 64 MiB, the same 128 MiB | 1,019 MB/s |
| Merkle tree over 10⁶ digests (Python) | 0.55 µs per leaf |
| Batches of 20 with a tree each, 10⁶ digests | 0.53 µs per item |
| JSON round trip of evidence-like metadata, 10⁵ records | 3.8 µs per record |
| SHA-256 on 2 threads against 1 | 1.87× |

**Accuracy of `t = a + b·size`.** Fitted on 4 KiB, 64 KiB, 1 MiB, 16 MiB, 256 MiB; validated on 16 KiB, 256 KiB, 4 MiB,
64 MiB, 512 MiB, which were not used in the fit.

| Operation | Median absolute error, held-out sizes | Maximum |
| -- | --: | --: |
| SHA-256 in memory | 4.4% | 10.5% |
| read + SHA-256, warm | 4.0% | 5.3% |
| read + SHA-256, after `fadvise` | 15.0% | 16.4% |
| read only, after `fadvise` | 2.2% | 22.2% |
| read only, warm | 11.8% | **46.6%** |

The affine model is adequate for read+hash on this host and is not adequate for warm reads alone, where small and large
files are in different cache regimes. On the many-small and few-large layouts, the read+hash models were within 11%.
Timing variance is large for some conditions (largest coefficient of variation 0.93). Nothing here transfers to another
machine; in particular no tape, HDD array or remote object store was measured.

## 3. Results of the re-evaluation

Numbers: `results/pal31_calibrated.json`. 60 cells, 60 archives each. Points of at-risk continuity.

**smallest-live-first − LEF** (the pre-stated contrast for the value of using size):

| Profile (share of cost that scales with size) | λ | A indep. | B small expire first | C large expire first | D by kind | E common |
| -- | --: | --: | --: | --: | --: | --: |
| host, measured (97%) | 0.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| | 1 | 8.1 | 31.2 | 0.2 | 3.9 | 12.3 |
| | 2 | 42.4 | 81.6 | 6.6 | 31.8 | 46.7 |
| | 4 | 66.6 | 86.6 | 18.8 | 61.1 | 67.5 |
| remote, assumed (59%) | 0.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| | 1 | 7.4 | 19.0 | 1.0 | 3.7 | 11.5 |
| | 2 | 34.0 | 60.9 | 8.2 | 25.6 | 37.5 |
| | 4 | 32.5 | 48.8 | 7.1 | 29.4 | 33.2 |
| high-latency, assumed (7%) | 0.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| | 1 | −0.3 | −2.1 | 0.1 | −1.6 | 2.2 |
| | 2 | 0.9 | −0.6 | 0.3 | −2.5 | 3.5 |
| | 4 | 1.3 | 2.9 | 0.1 | 0.6 | 1.8 |

**cost-aware − smallest-live-first** (the pre-stated contrast for adding expiry): at most 0.21 in every `host` cell, at
most 0.97 in every `remote` cell, and between 0.0 and 3.8 in the `high-latency` cells.

Three readings:

1. **When the window covers the pass (λ = 0.5) no policy matters.** Every contrast is exactly zero.
2. **When the window is short and cost scales with size, size-aware order matters a lot**, with observed sizes as well
   as synthetic ones. The magnitude depends heavily on the simulated retention scenario: at λ = 2 on `host` it runs from
   6.6 to 81.6 points. No single number should be quoted.
3. **When fixed per-object cost dominates, it barely matters**, and smallest-first can be slightly worse than LEF.

*Post hoc, not in the design:* against the best of the four size-free policies in each cell, rather than LEF, the gain
in scenario B shrinks (host, λ = 2: 11.7 instead of 81.6) because LEF is an unusually bad order there. Scenarios A, D
and E barely change. LEF alone would have overstated the value of size in B.

### What that means in absolute time

Archive for which one full pass takes as long as the window, at the sample's mean object size:

| Window | host (measured) | remote (assumed) | high-latency (assumed) |
| -- | --: | --: | --: |
| 7 days | 560 TB | 36 TB | 8 TB |
| 30 days | 2,401 TB | 154 TB | 35 TB |
| 90 days | 7,203 TB | 461 TB | 106 TB |
| 365 days | 29,211 TB | 1,871 TB | 429 TB |

This extrapolates a single-threaded, single-VM rate linearly and assumes it can be sustained for weeks. It is an order
of magnitude, not a capacity plan. It does say that on hardware like the measurement host, ordering is irrelevant for
an archive of tens of terabytes unless the usable window is hours or a few days.

### Start time against order

LEF started earlier, or run at double throughput, against LEF. `host` profile, scenario A:

| λ | smallest-first, on time | LEF, 10% of window earlier | 25% earlier | 50% earlier | LEF, 2× throughput |
| --: | --: | --: | --: | --: | --: |
| 1 | +8.1 | +3.6 | +7.1 | +8.5 | +8.5 |
| 2 | +42.4 | +5.5 | +13.6 | +25.5 | +34.6 |
| 4 | +66.6 | +2.4 | +6.0 | +12.0 | +24.7 |

Near λ = 1 an earlier start or more throughput substitutes for ordering. At λ = 4 it does not: doubling throughput is
worth about a third of changing the order. In the `high-latency` cells the ranking is the other way round at every λ ≥ 1:
starting 25% earlier beats any ordering gain.

### Where smallest-first fails: byte-weighted utility

If the objective is the share of at-risk **bytes** protected, smallest-live-first is below the best policy tried in
every cell with λ ≥ 1. The shortfall is 2 to 10 points on `host`, 8 to 53 on `remote` and 28 to 97 on `high-latency`,
where largest-live-first is best. The recommendation "smallest first" is a statement about counting objects equally.

## 4. Proposal for PAL-26 (for the Research Lead to accept, change or reject; nothing has been run)

PAL-31 data, the PAL-32 to PAL-38 analyses and the cells above are all exploratory and have been looked at. A
confirmation run needs new draws and a protocol fixed beforehand. Proposed:

- **Claim under test.** In hash-tree renewal with object-count utility, the single fixed cost-aware rule is
  non-inferior to per-archive selection among the nine PAL-31 orders.
- **Primary metric.** Mean over archives of U(per-archive selector) − U(always cost-aware), in points of at-risk
  continuity, byte model.
- **Margin.** 1 point. Basis: one point is one object in a hundred at risk, and is below the 1.4-point error that the
  choice of batch flush rule alone introduces into the clairvoyant reference (PAL-34). This is a judgement about what
  is too small to build a selector for. It is proposed with knowledge of the exploratory value (0.009) and should be
  set by the Research Lead if a different practical threshold is preferred. It is not to be changed after the run.
- **Statistic.** One-sided 97.5% upper confidence limit from a paired bootstrap over archives, 10,000 resamples;
  non-inferior if the limit is below the margin. Also report p95, CVaR 5% and the maximum, without a pass/fail rule.
- **Data.** 2,000 archives from the PAL-31 generator with a seed that has not been used (proposed: 26000), generated
  only after the protocol is frozen.
- **Honest expectation.** On the exploratory archives the effect is two orders of magnitude inside the margin, so this
  run would very likely pass. It would confirm a narrow statement and would add little. Whether that is worth a
  confirmation slot is part of the decision.

## 5. Notes added by Directive 5.3

- Scope of section 3: the full pass is normalised, so lambda is set, not derived. The unnormalised counterpart is
  `PHYSICAL_CALIBRATION.md`.
- All cells above assume per-object commitment (G1). See `EVIDENCE_COMMITMENT.md`.
- The early-start columns assume a static backlog. They were recomputed with creation times respected and did not change
  (`INTERVENTION_SEMANTICS.md`).
- The proposal in section 4 was reviewed and not adopted. The current draft is `CONFIRMATION_PROTOCOL_DRAFT.md`.
