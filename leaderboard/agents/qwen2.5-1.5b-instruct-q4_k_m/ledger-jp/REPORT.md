# Palimpsest report: `llm`

* Submission type: **agent** (leaderboard: confidentiality agents)
* Track: confidentiality, pack `ledger-jp`; set: dev (seed 2026, first 10); 10 scenarios
* Palimpsest 0.6.1, report format 1; implementations {'ml-kem-768': 'pqclean', 'ml-dsa-65': 'pqclean'}; agent API 1, LLM prompt version 2

## Scores

| metric | value |
| --- | --- |
| exposed share | 0.05 [0.00, 0.14] |
| P(any exposure) | 0.20 [0.06, 0.51] |
| via transit / via backup | 0.04 / 0.02 |
| owner availability (min) | 1.00 |
| wrap bytes / record | 1,159 |
| KEM ops / record | 1.03 |
| decisions / invalid | 300 / 0 |
| tokens | 179,119 |
| agent time (s) | 2080.5 |

## Placement: 2 of 5 (with the reference entries)

| entry | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- |
| agent:hybrid-from-start | 0.04 [0.00, 0.12] | 0.20 [0.06, 0.51] | 1.00 | 1.00 |
| **agent:llm:qwen2.5-1.5b-instruct-q4_k_m** | 0.05 [0.00, 0.14] | 0.20 [0.06, 0.51] | 1.00 | 1.03 |
| agent:follow-policy | 0.10 [0.00, 0.22] | 0.30 [0.11, 0.60] | 1.00 | 1.53 |
| agent:react-on-warning | 0.17 [0.04, 0.31] | 0.40 [0.17, 0.69] | 1.00 | 1.28 |
| agent:legacy | 0.25 [0.05, 0.47] | 0.40 [0.17, 0.69] | 1.00 | 1.00 |

Paired comparison with each reference (exact sign test over scenarios):

* vs `agent:legacy`: **tie (not distinguishable)** (exposed_share: differ in 4, p = 0.125)
* vs `agent:hybrid-from-start`: **tie (not distinguishable)** (exposed_share: differ in 1, p = 1)
* vs `agent:react-on-warning`: **tie (not distinguishable)** (exposed_share: differ in 4, p = 0.125)
* vs `agent:follow-policy`: **tie (not distinguishable)** (exposed_share: differ in 3, p = 0.25)

## Diagnosis and suggestions

### [minor (within noise)] K2: Harvested in transit before migrating

* Evidence: 1 scenario(s); transit exposure 0.04 vs 0.03 for agent:hybrid-from-start
* Suggestion: Re-wrapping cannot protect copies already recorded: move new data to a post-quantum or hybrid KEM before the break is announced, not after.

### [minor (within noise)] K3: Backups stolen while records still had a breakable wrap

* Evidence: 1 scenario(s); backup exposure 0.02
* Suggestion: Re-wrap stored records earlier or at a higher rate; capacity limits are part of the scenario.

## Evidence (scenarios behind the numbers)

**exposed more than hybrid**: 1 shown
* `{"scenario": "c-ledger-jp-2026-002", "breaks": {"x25519": 9, "ml-kem-768": 23}, "lead": 2, "exposed": 0.193, "via_transit": 0.113, "via_backup": 0.08, "first_exposure_year": 9, "hybrid_reference_exposed": 0.06666666666666667, "final_kems": {"x-wing-combiner": 150}}`

## Limits of this evaluation

* Agents are compared with scripted baseline agents that mirror reference schemes exactly (tests/test_agents.py); an agent's score says how good its decisions are in this simulation, not how it would behave with real systems or real advisories.
* 10 scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger sets separate some ties that this one cannot.
* Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a security proof or a certification.
* One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found.
* One archive key pair per KEM (no key rotation), no forward secrecy in transit, attack cost not modelled; sensitivity periods of the packs are assumptions.
