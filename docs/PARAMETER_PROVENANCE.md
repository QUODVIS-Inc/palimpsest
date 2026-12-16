# PAL-22: where each integrity-model parameter comes from

"Source" means a primary source supports the **existence or definition** of the quantity. It does not mean the
**values** used in any grid are supported. At present none of the grid values is calibrated.

| parameter | meaning | values in the headline grids | quantity supported by | values supported by | status |
| --- | --- | --- | --- | --- | --- |
| `z`, break year | first year the starting algorithm is forgeable | 2–30 | the premise of RFC 4998 §5 | nothing; scenario axis | assumed |
| `L`, warning lead | years between a credible warning and the break | 1–12 (PAL-19/21); −3–12 (PAL-15) | RFC 4998 §5 and ETSI TS 119 511 cl. 7.14 require acting on anticipated weakness | nothing | assumed |
| `D`, TSA lag | years from warning until successor tokens can be obtained | 0–4 | RFC 3161 tokens need a TSA offering the algorithm | nothing | assumed |
| readiness origin | when `D` starts counting | main: at the warning (A); sensitivity: not before the archive opens (B) | modelling choice | n/a | assumed; sensitivity in `BORN_BROKEN_AUDIT.md` |
| `C`, capacity | records renewed per year | 1–300, against 150 records | per-record work exists for PAdES-B-LTA (EN 319 142-1 cl. 5.4.3) and for data rehashing (RFC 4998 §5.2); it does **not** bind for batched timestamp renewal | nothing | assumed; **scope restricted**, see `RENEWAL_SEMANTICS.md` |
| `R`, retention | years a record must remain provable | 5, 10, 20 (PAL-19/21); 30 (PAL-15) | RFC 4810 §2 (archival period) | nothing in this repository; statutory periods have not been collected | assumed |
| cohorts and growth | how many records are created in which years | 15 equal cohorts in years 0–14 (PAL-19/21); 3 in years 0–2 (PAL-15) | n/a | nothing | assumed |
| equal renewal cost | every record costs one unit | yes | holds roughly for per-token limits; false for byte-bound rehashing | nothing | assumed; counterexample in `HETEROGENEOUS_RETENTION.md` |
| same cost for signature and hash breaks | one operation covers either | yes | **contradicted** for ERS by RFC 4998 §5.2 and TR-03125 M.3 §2.4.3–2.4.4 | n/a | **known mismatch** |
| post-break ingestion under the old algorithm | records keep arriving broken | yes (M0) | no source found that recommends or describes this as practice | n/a | **artifact-prone**; see `BORN_BROKEN_AUDIT.md` |
| successor never breaks | one break only | yes | simplification; RFC 4998 §7 recommends redundancy precisely because it can | n/a | assumed; PAL-27 |

What a calibration (PAL-25) would need, in order of value: (1) bytes per second sustained by a full rehash of a real
evidence-preserving archive, with its size distribution; (2) TSA token quota and price for per-document renewal;
(3) the distribution of retention end dates in one real archive; (4) historical lead times between a published
weakness and a practical break, for hash and signature algorithms separately.

## Parameters introduced in Phase P1-A

All of the following are **synthetic (class D)**. None is measured or taken from a deployment.

| parameter | where | values | status |
| --- | --- | --- | --- |
| evidence read and per-record update times | `scripts/pal24.py` | 2e-7 and 2e-8 days | invented, illustrative |
| read bandwidth, hash throughput, token latency | `scripts/pal24.py`, `palimpsest/resources.py` callers | small round numbers | invented, illustrative |
| scenario distribution for the time-resolution study | `scripts/pal30.py` | full pass 1 week–10 years, window 0.05–5 years | chosen; TR-03125 M.3 §2.4.4 supports only that "months" is a relevant scale |
| service readiness year | `scripts/pal30.py` | 0, 3, 8 | chosen |
| size dispersion, size–retention correlation, lambda, cost shares, batch size, break-time distribution | `scripts/pal31.py` | see `MODEL_MISSPECIFICATION.md` section 1 | chosen |

PAL-31 makes one calibration question more valuable than the others: the joint distribution of object size and
retention end date in a real archive. The estimated loss moves from 1.7 to 39.9 points across the chosen strata.

## Parameters introduced in Phase P1-B

| parameter | where | values | status |
| --- | --- | --- | --- |
| object sizes | `scripts/pal31_calibrated.py` | resampled from 41,000 PyPI file sizes | **observed**, but not from a preservation archive; see `DATA_SEARCH_LOG.md` |
| read + SHA-256 time, `host` profile | the same | `a` = 99 µs, `b` = 1.05 ns/byte | **measured** on one VM; held-out error 15% median |
| `remote` and `high-latency` profiles | the same | 20 ms + 100 MB/s; 200 ms + 200 MB/s | assumed |
| retention deadlines, five scenarios | the same | see `EMPIRICAL_CALIBRATION.md` section 1 | simulated (Tier 4); the by-kind mapping is invented |
| break-time distribution | the same | uniform, centred on full pass / λ | assumed |
| one-at-a-time factors of the physical experiment | `scripts/pal33.py` | see `NORMALIZATION_AUDIT.md` | chosen |
| batch sizes and token overheads | `scripts/pal34.py` | 1–100; 0.02–0.8 time units | chosen; no token latency was measured |

Item (1) of the calibration list above is now partly filled for a general-purpose VM and not at all for a real
evidence-preserving archive. Items (2), (3) and (4) are still empty.

## Parameters introduced in Directive 5.3

| Parameter | Values | Source | Class |
| --- | --- | --- | --- |
| Object sizes | 41,000 files | PyPI sample, PAL-25 | observed |
| Object counts 10^6 to 10^9 | resampled from the above, block-aggregated | chosen scale | extrapolated |
| Cost profiles (a, b) | host: fitted on one VM; remote: 20 ms, 100 MB/s; high-latency: 200 ms, 200 MB/s | `results/pal25.json`; assumed | measured (host) / assumed |
| Usable windows | 1 h to 365 d | chosen, exogenous | assumed |
| Break-time law | uniform on [0.5 W, 1.5 W], 401-point grid | chosen | assumed |
| Evidence units for G2 | the 1,500 PyPI projects | proxy for data-given groups | assumed |
| Batch sizes for G3 | 100, 1,000, 10,000 | chosen | assumed |
| Commit latency | 0; sensitivity at 0.1% and 1% of W per unit | chosen | assumed |
| Intervention sizes | start 10/25/50% of W earlier; x2 bandwidth; x1/2 overhead; ideal x2 | chosen | assumed |
| Retention periods, importance weights | as in PAL-31-calibrated; lognormal(0, 1) weights | simulated | synthetic |
