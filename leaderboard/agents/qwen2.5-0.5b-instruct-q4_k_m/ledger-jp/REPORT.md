# Palimpsest report: `llm`

* Submission type: **agent** (leaderboard: confidentiality agents)
* Track: confidentiality, pack `ledger-jp`; set: dev (seed 2026, first 10); 10 scenarios
* Palimpsest 1.0.0, report format 1, engine 1; implementations {'ml-kem-768': 'pqclean', 'ml-dsa-65': 'pqclean'}; agent API 1, LLM prompt version 2

## Scores

| metric | value |
| --- | --- |
| exposed share | 0.25 [0.05, 0.47] |
| P(any exposure) | 0.40 [0.17, 0.69] |
| via transit / via backup | 0.16 / 0.08 |
| owner availability (min) | 1.00 |
| wrap bytes / record | 253 |
| KEM ops / record | 1.15 |
| decisions / invalid | 300 / 221 |
| tokens | 173,981 |
| agent time (s) | 720.7 |

## Placement: 5 of 5 (with the reference entries)

| entry | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- |
| agent:hybrid-from-start | 0.04 [0.00, 0.12] | 0.20 [0.06, 0.51] | 1.00 | 1.00 |
| agent:follow-policy | 0.10 [0.00, 0.22] | 0.30 [0.11, 0.60] | 1.00 | 1.53 |
| agent:react-on-warning | 0.17 [0.04, 0.31] | 0.40 [0.17, 0.69] | 1.00 | 1.28 |
| agent:legacy | 0.25 [0.05, 0.47] | 0.40 [0.17, 0.69] | 1.00 | 1.00 |
| **agent:llm:qwen2.5-0.5b-instruct-q4_k_m** | 0.25 [0.05, 0.47] | 0.40 [0.17, 0.69] | 1.00 | 1.15 |

Paired comparison with each reference (exact sign test over scenarios):

* vs `agent:legacy`: **tie (not distinguishable)** (exposed_share: differ in 0, p = 1)
* vs `agent:hybrid-from-start`: **tie (not distinguishable)** (exposed_share: differ in 4, p = 0.125)
* vs `agent:react-on-warning`: **tie (not distinguishable)** (exposed_share: differ in 2, p = 0.5)
* vs `agent:follow-policy`: **tie (not distinguishable)** (exposed_share: differ in 4, p = 0.125)

## Diagnosis and suggestions

### [minor (within noise)] K2: Harvested in transit before migrating

* Evidence: 4 scenario(s); transit exposure 0.16 vs 0.03 for agent:hybrid-from-start
* Suggestion: Re-wrapping cannot protect copies already recorded: move new data to a post-quantum or hybrid KEM before the break is announced, not after.

### [minor (within noise)] K3: Backups stolen while records still had a breakable wrap

* Evidence: 4 scenario(s); backup exposure 0.08
* Suggestion: Re-wrap stored records earlier or at a higher rate; capacity limits are part of the scenario.

### [critical] G1: Invalid actions

* Evidence: 221 of 300 decisions (73.7%)
* Suggestion: Reply with exactly one JSON object with the fields of the action schema; invalid actions are replaced by 'keep the previous choice, re-wrap nothing'.

## Evidence (scenarios behind the numbers)

**exposed more than hybrid**: 4 shown
* `{"scenario": "c-ledger-jp-2026-002", "breaks": {"x25519": 9, "ml-kem-768": 23}, "lead": 2, "exposed": 1.0, "via_transit": 0.447, "via_backup": 0.553, "first_exposure_year": 9, "hybrid_reference_exposed": 0.06666666666666667, "final_kems": {"ml-kem-768": 50, "x25519": 100}}`
* `{"scenario": "c-ledger-jp-2026-003", "breaks": {"x25519": 9, "ml-kem-768": null}, "lead": -4, "exposed": 0.527, "via_transit": 0.447, "via_backup": 0.08, "first_exposure_year": 9, "hybrid_reference_exposed": 0.0, "final_kems": {"ml-kem-768": 47, "x25519": 103}}`
* `{"scenario": "c-ledger-jp-2026-000", "breaks": {"x25519": 17, "ml-kem-768": null}, "lead": -2, "exposed": 0.36, "via_transit": 0.227, "via_backup": 0.133, "first_exposure_year": 17, "hybrid_reference_exposed": 0.0, "final_kems": {"ml-kem-768": 41, "x25519": 109}}`
* `{"scenario": "c-ledger-jp-2026-006", "breaks": {"x25519": 7, "ml-kem-768": 16}, "lead": 0, "exposed": 0.573, "via_transit": 0.5, "via_backup": 0.073, "first_exposure_year": 7, "hybrid_reference_exposed": 0.34, "final_kems": {"ml-kem-768": 50, "x25519": 100}}`

## Limits of this evaluation

* Agents are compared with scripted baseline agents that mirror reference schemes exactly (tests/test_agents.py); an agent's score says how good its decisions are in this simulation, not how it would behave with real systems or real advisories.
* 10 scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger sets separate some ties that this one cannot.
* Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a security proof or a certification.
* One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found.
* One archive key pair per KEM (no key rotation), no forward secrecy in transit, attack cost not modelled; sensitivity periods of the packs are assumptions.
