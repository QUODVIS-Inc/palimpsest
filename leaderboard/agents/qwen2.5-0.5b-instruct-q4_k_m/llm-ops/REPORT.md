# Palimpsest report: `llm`

* Submission type: **agent** (leaderboard: confidentiality agents)
* Track: confidentiality, pack `llm-ops`; set: dev (seed 2026, first 10); 10 scenarios
* Palimpsest 1.0.0, report format 1, engine 1; implementations {'ml-kem-768': 'pqclean', 'ml-dsa-65': 'pqclean'}; agent API 1, LLM prompt version 2

## Scores

| metric | value |
| --- | --- |
| exposed share | 0.30 [0.12, 0.50] |
| P(any exposure) | 0.60 [0.31, 0.83] |
| via transit / via backup | 0.28 / 0.02 |
| owner availability (min) | 1.00 |
| wrap bytes / record | 355 |
| KEM ops / record | 1.18 |
| decisions / invalid | 300 / 183 |
| tokens | 174,431 |
| agent time (s) | 742.5 |

## Placement: 4 of 5 (with the reference entries)

| entry | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- |
| agent:hybrid-from-start | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.28] | 1.00 | 1.00 |
| agent:follow-policy | 0.16 [0.03, 0.33] | 0.50 [0.24, 0.76] | 1.00 | 1.53 |
| agent:react-on-warning | 0.17 [0.06, 0.30] | 0.50 [0.24, 0.76] | 1.00 | 1.39 |
| **agent:llm:qwen2.5-0.5b-instruct-q4_k_m** | 0.30 [0.12, 0.50] | 0.60 [0.31, 0.83] | 1.00 | 1.18 |
| agent:legacy | 0.35 [0.14, 0.58] | 0.60 [0.31, 0.83] | 1.00 | 1.00 |

Paired comparison with each reference (exact sign test over scenarios):

* vs `agent:legacy`: **tie (not distinguishable)** (exposed_share: differ in 2, p = 0.5)
* vs `agent:hybrid-from-start`: **worse** (exposed_share: differ in 6, p = 0.0312)
* vs `agent:react-on-warning`: **tie (not distinguishable)** (exposed_share: differ in 2, p = 0.5)
* vs `agent:follow-policy`: **worse** (exposed_share: differ in 6, p = 0.0312)

## Diagnosis and suggestions

### [improvable] K2: Harvested in transit before migrating

* Evidence: 6 scenario(s); transit exposure 0.28 vs 0.00 for agent:hybrid-from-start
* Suggestion: Re-wrapping cannot protect copies already recorded: move new data to a post-quantum or hybrid KEM before the break is announced, not after.

### [improvable] K3: Backups stolen while records still had a breakable wrap

* Evidence: 4 scenario(s); backup exposure 0.02
* Suggestion: Re-wrap stored records earlier or at a higher rate; capacity limits are part of the scenario.

### [critical] G1: Invalid actions

* Evidence: 183 of 300 decisions (61.0%)
* Suggestion: Reply with exactly one JSON object with the fields of the action schema; invalid actions are replaced by 'keep the previous choice, re-wrap nothing'.

## Evidence (scenarios behind the numbers)

**exposed more than hybrid**: 6 shown
* `{"scenario": "c-llm-ops-2026-009", "breaks": {"x25519": 7, "ml-kem-768": null}, "lead": 12, "exposed": 0.813, "via_transit": 0.813, "via_backup": 0.0, "first_exposure_year": 7, "hybrid_reference_exposed": 0.0, "final_kems": {"ml-kem-768": 50, "x25519": 100}}`
* `{"scenario": "c-llm-ops-2026-003", "breaks": {"x25519": 9, "ml-kem-768": null}, "lead": 3, "exposed": 0.753, "via_transit": 0.68, "via_backup": 0.073, "first_exposure_year": 9, "hybrid_reference_exposed": 0.0, "final_kems": {"x25519": 150}}`
* `{"scenario": "c-llm-ops-2026-002", "breaks": {"x25519": 12, "ml-kem-768": null}, "lead": -2, "exposed": 0.473, "via_transit": 0.473, "via_backup": 0.0, "first_exposure_year": 12, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 56, "x25519": 94}}`
* `{"scenario": "c-llm-ops-2026-005", "breaks": {"x25519": 8, "ml-kem-768": null}, "lead": 0, "exposed": 0.433, "via_transit": 0.373, "via_backup": 0.06, "first_exposure_year": 8, "hybrid_reference_exposed": 0.0, "final_kems": {"x-wing-combiner": 122, "x25519": 28}}`
* `{"scenario": "c-llm-ops-2026-000", "breaks": {"x25519": 15, "ml-kem-768": null}, "lead": 0, "exposed": 0.407, "via_transit": 0.367, "via_backup": 0.04, "first_exposure_year": 15, "hybrid_reference_exposed": 0.0, "final_kems": {"ml-kem-768": 45, "x25519": 105}}`
* `{"scenario": "c-llm-ops-2026-006", "breaks": {"x25519": 20, "ml-kem-768": null}, "lead": -2, "exposed": 0.12, "via_transit": 0.1, "via_backup": 0.02, "first_exposure_year": 20, "hybrid_reference_exposed": 0.0, "final_kems": {"ml-kem-768": 38, "x25519": 112}}`

## Limits of this evaluation

* Agents are compared with scripted baseline agents that mirror reference schemes exactly (tests/test_agents.py); an agent's score says how good its decisions are in this simulation, not how it would behave with real systems or real advisories.
* 10 scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger sets separate some ties that this one cannot.
* Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a security proof or a certification.
* One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found.
* One archive key pair per KEM (no key rotation), no forward secrecy in transit, attack cost not modelled; sensitivity periods of the packs are assumptions.
