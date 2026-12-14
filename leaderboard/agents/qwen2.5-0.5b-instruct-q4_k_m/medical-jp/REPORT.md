# Palimpsest report: `llm`

* Submission type: **agent** (leaderboard: confidentiality agents)
* Track: confidentiality, pack `medical-jp`; set: dev (seed 2026, first 10); 10 scenarios
* Palimpsest 1.0.0, report format 1, engine 1; implementations {'ml-kem-768': 'pqclean', 'ml-dsa-65': 'pqclean'}; agent API 1, LLM prompt version 2

## Scores

| metric | value |
| --- | --- |
| exposed share | 0.61 [0.37, 0.85] |
| P(any exposure) | 0.90 [0.60, 0.98] |
| via transit / via backup | 0.30 / 0.31 |
| owner availability (min) | 1.00 |
| wrap bytes / record | 676 |
| KEM ops / record | 1.20 |
| decisions / invalid | 300 / 103 |
| tokens | 178,953 |
| agent time (s) | 775.6 |

## Placement: 4 of 5 (with the reference entries)

| entry | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- |
| agent:hybrid-from-start | 0.20 [0.00, 0.49] | 0.20 [0.06, 0.51] | 1.00 | 1.00 |
| agent:follow-policy | 0.42 [0.19, 0.66] | 0.90 [0.60, 0.98] | 1.00 | 1.53 |
| agent:react-on-warning | 0.43 [0.18, 0.67] | 0.80 [0.49, 0.94] | 1.00 | 1.42 |
| **agent:llm:qwen2.5-0.5b-instruct-q4_k_m** | 0.61 [0.37, 0.85] | 0.90 [0.60, 0.98] | 1.00 | 1.20 |
| agent:legacy | 0.89 [0.69, 1.00] | 0.90 [0.60, 0.98] | 1.00 | 1.00 |

Paired comparison with each reference (exact sign test over scenarios):

* vs `agent:legacy`: **tie (not distinguishable)** (exposed_share: differ in 4, p = 0.125)
* vs `agent:hybrid-from-start`: **worse** (exposed_share: differ in 7, p = 0.0156)
* vs `agent:react-on-warning`: **worse** (exposed_share: differ in 6, p = 0.0312)
* vs `agent:follow-policy`: **tie (not distinguishable)** (exposed_share: differ in 7, p = 0.125)

## Diagnosis and suggestions

### [improvable] K2: Harvested in transit before migrating

* Evidence: 7 scenario(s); transit exposure 0.30 vs 0.09 for agent:hybrid-from-start
* Suggestion: Re-wrapping cannot protect copies already recorded: move new data to a post-quantum or hybrid KEM before the break is announced, not after.

### [improvable] K3: Backups stolen while records still had a breakable wrap

* Evidence: 7 scenario(s); backup exposure 0.31
* Suggestion: Re-wrap stored records earlier or at a higher rate; capacity limits are part of the scenario.

### [critical] G1: Invalid actions

* Evidence: 103 of 300 decisions (34.3%)
* Suggestion: Reply with exactly one JSON object with the fields of the action schema; invalid actions are replaced by 'keep the previous choice, re-wrap nothing'.

## Evidence (scenarios behind the numbers)

**exposed more than hybrid**: 7 shown
* `{"scenario": "c-medical-jp-2026-001", "breaks": {"x25519": 12, "ml-kem-768": null}, "lead": 3, "exposed": 1.0, "via_transit": 0.507, "via_backup": 0.493, "first_exposure_year": 12, "hybrid_reference_exposed": 0.0, "final_kems": {"ml-kem-768": 50, "x25519": 100}}`
* `{"scenario": "c-medical-jp-2026-003", "breaks": {"x25519": 17, "ml-kem-768": null}, "lead": 0, "exposed": 1.0, "via_transit": 0.5, "via_backup": 0.5, "first_exposure_year": 17, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 41, "x25519": 109}}`
* `{"scenario": "c-medical-jp-2026-009", "breaks": {"x25519": 18, "ml-kem-768": null}, "lead": -4, "exposed": 1.0, "via_transit": 0.507, "via_backup": 0.493, "first_exposure_year": 18, "hybrid_reference_exposed": 0.0, "final_kems": {"x25519": 150}}`
* `{"scenario": "c-medical-jp-2026-002", "breaks": {"x25519": 6, "ml-kem-768": null}, "lead": 3, "exposed": 0.487, "via_transit": 0.253, "via_backup": 0.233, "first_exposure_year": 6, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 122, "x25519": 28}}`
* `{"scenario": "c-medical-jp-2026-000", "breaks": {"x25519": 11, "ml-kem-768": null}, "lead": 8, "exposed": 0.3, "via_transit": 0.12, "via_backup": 0.18, "first_exposure_year": 11, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 150}}`
* `{"scenario": "c-medical-jp-2026-007", "breaks": {"x25519": 16, "ml-kem-768": null}, "lead": 12, "exposed": 0.253, "via_transit": 0.133, "via_backup": 0.12, "first_exposure_year": 16, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 150}}`
* `{"scenario": "c-medical-jp-2026-005", "breaks": {"x25519": 9, "ml-kem-768": null}, "lead": 12, "exposed": 0.107, "via_transit": 0.08, "via_backup": 0.027, "first_exposure_year": 9, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 150}}`

## Limits of this evaluation

* Agents are compared with scripted baseline agents that mirror reference schemes exactly (tests/test_agents.py); an agent's score says how good its decisions are in this simulation, not how it would behave with real systems or real advisories.
* 10 scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger sets separate some ties that this one cannot.
* Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a security proof or a certification.
* One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found.
* One archive key pair per KEM (no key rotation), no forward secrecy in transit, attack cost not modelled; sensitivity periods of the packs are assumptions.
