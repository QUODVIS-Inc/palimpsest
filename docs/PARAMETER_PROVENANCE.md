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
