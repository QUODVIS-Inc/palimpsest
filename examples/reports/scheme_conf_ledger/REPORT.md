# Palimpsest report: `examples.conf_submission:MlKemThenHybrid`

* Submission type: **scheme** (leaderboard: confidentiality schemes)
* Track: confidentiality, pack `ledger-jp`; set: dev (seed 2026, first 60); 60 scenarios
* Palimpsest 0.7.0, report format 1; implementations {'ml-kem-768': 'pqclean', 'ml-dsa-65': 'pqclean'}

## Scores

| metric | value |
| --- | --- |
| exposed share | 0.05 [0.02, 0.08] |
| P(any exposure) | 0.15 [0.08, 0.26] |
| via transit / via backup | 0.03 / 0.01 |
| owner availability (min) | 1.00 |
| wrap bytes / record | 1,169 |
| KEM ops / record | 1.35 |

## Placement: 2 of 7 (with the reference entries)

| entry | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- |
| c3_xwing_combiner | 0.03 [0.01, 0.06] | 0.12 [0.06, 0.22] | 1.00 | 1.00 |
| **example_mlkem_then_hybrid** | 0.05 [0.02, 0.08] | 0.15 [0.08, 0.26] | 1.00 | 1.35 |
| c5_mlkem_rewrap | 0.05 [0.02, 0.08] | 0.15 [0.08, 0.26] | 1.00 | 1.44 |
| c2_mlkem | 0.05 [0.02, 0.09] | 0.17 [0.09, 0.28] | 1.00 | 1.00 |
| c4_policy_migrate | 0.20 [0.14, 0.26] | 0.57 [0.44, 0.68] | 1.00 | 1.57 |
| c1_x25519_rewrap | 0.23 [0.17, 0.29] | 0.60 [0.47, 0.71] | 1.00 | 1.45 |
| c0_x25519 | 0.43 [0.34, 0.51] | 0.72 [0.59, 0.81] | 1.00 | 1.00 |

Paired comparison with each reference (exact sign test over scenarios):

* vs `c0_x25519`: **better** (exposed_share: differ in 45, p = 8.65e-10)
* vs `c1_x25519_rewrap`: **better** (exposed_share: differ in 35, p = 4.18e-07)
* vs `c2_mlkem`: **tie (not distinguishable)** (exposed_share: differ in 2, p = 0.5)
* vs `c3_xwing_combiner`: **tie (not distinguishable)** (exposed_share: differ in 3, p = 0.25)
* vs `c4_policy_migrate`: **better** (exposed_share: differ in 34, p = 7.66e-07)
* vs `c5_mlkem_rewrap`: **tie (not distinguishable)** (exposed_share: differ in 0, p = 1)

## Stress test: every break year, no prior (544 scenarios, stress sets 1; see STRESS.md)

| entry | safe from (quantum) | safe from (ML-KEM flaw) | safe from (both) | grid mean q / f / b | GRI-weighted opt. / pess. | supervisory: baseline / adverse / sev. adverse / ML-KEM flaw | time to crypto-swap med. / worst |
| --- | --- | --- | --- | --- | --- | --- | --- |
| c3_xwing_combiner | any (from 2028) | any (from 2028) | 2050 | 0.00 / 0.00 / 0.51 | 0.000 / 0.000 | 0.00 / 0.00 / 0.67 / 0.00 | 0 y / 0 y |
| c4_policy_migrate | 2040 | any (from 2028) | 2050 | 0.09 / 0.00 / 0.51 | 0.154 / 0.101 | 0.00 / 0.15 / 1.00 / 0.00 | 0 y / 9 y |
| c1_x25519_rewrap | 2050 | any (from 2028) | 2050 | 0.24 / 0.00 / 0.51 | 0.293 / 0.297 | 0.37 / 0.34 / 1.00 / 0.00 | 1 y / 14 y |
| c5_mlkem_rewrap | any (from 2028) | 2050 | 2050 | 0.00 / 0.24 / 0.51 | 0.000 / 0.000 | 0.00 / 0.00 / 0.67 / 0.35 | 0 y / 0 y |
| **example_mlkem_then_hybrid** | any (from 2028) | 2050 | 2050 | 0.00 / 0.24 / 0.51 | 0.000 / 0.000 | 0.00 / 0.00 / 0.67 / 0.35 | 0 y / 0 y |
| c0_x25519 | 2050 | any (from 2028) | 2050 | 0.51 / 0.00 / 0.51 | 0.743 / 0.592 | 0.60 / 0.93 / 1.00 / 0.00 | never / never |
| c2_mlkem | any (from 2028) | 2050 | 2050 | 0.00 / 0.51 / 0.51 | 0.000 / 0.000 | 0.00 / 0.00 / 0.67 / 0.98 | 0 y / 0 y |

## Diagnosis and suggestions

### [minor (within noise)] K1: Exposed when only ML-KEM breaks

* Evidence: 3 scenario(s), e.g. c-ledger-jp-2026-029
* Suggestion: Use a hybrid KEM (X25519 + ML-KEM, e.g. X-Wing) so that one broken component is not enough.

### [minor (within noise)] K2: Harvested in transit before migrating

* Evidence: 3 scenario(s); transit exposure 0.03 vs 0.02 for c3_xwing_combiner
* Suggestion: Re-wrapping cannot protect copies already recorded: move new data to a post-quantum or hybrid KEM before the break is announced, not after.

### [minor (within noise)] K3: Backups stolen while records still had a breakable wrap

* Evidence: 3 scenario(s); backup exposure 0.01
* Suggestion: Re-wrap stored records earlier or at a higher rate; capacity limits are part of the scenario.

## Evidence (scenarios behind the numbers)

**exposed more than hybrid**: 3 shown
* `{"scenario": "c-ledger-jp-2026-029", "breaks": {"x25519": null, "ml-kem-768": 8}, "lead": -4, "exposed": 0.547, "via_transit": 0.373, "via_backup": 0.173, "first_exposure_year": 8, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 150}}`
* `{"scenario": "c-ledger-jp-2026-018", "breaks": {"x25519": null, "ml-kem-768": 20}, "lead": -4, "exposed": 0.22, "via_transit": 0.14, "via_backup": 0.08, "first_exposure_year": 20, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 150}}`
* `{"scenario": "c-ledger-jp-2026-025", "breaks": {"x25519": 15, "ml-kem-768": 8}, "lead": 0, "exposed": 0.613, "via_transit": 0.48, "via_backup": 0.133, "first_exposure_year": 8, "hybrid_reference_exposed": 0.4066666666666667, "final_kems": {"x-wing-combiner": 150}}`

## Limits of this evaluation

* 60 scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger sets separate some ties that this one cannot.
* Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a security proof or a certification.
* One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found.
* One archive key pair per KEM (no key rotation), no forward secrecy in transit, attack cost not modelled; sensitivity periods of the packs are assumptions.
