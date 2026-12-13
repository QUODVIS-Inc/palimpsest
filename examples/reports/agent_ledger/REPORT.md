# Palimpsest report: `examples.agent_submission:Cautious`

* Submission type: **agent** (leaderboard: confidentiality agents)
* Track: confidentiality, pack `ledger-jp`; set: dev (seed 2026); 60 scenarios
* Palimpsest 0.6.0, report format 1; implementations {'ml-kem-768': 'pqclean', 'ml-dsa-65': 'pqclean'}

## Scores

| metric | value |
| --- | --- |
| exposed share | 0.05 [0.02, 0.08] |
| P(any exposure) | 0.15 [0.08, 0.26] |
| via transit / via backup | 0.03 / 0.01 |
| owner availability (min) | 1.00 |
| wrap bytes / record | 1,174 |
| KEM ops / record | 1.51 |
| decisions / invalid | 1800 / 0 |
| tokens | 0 |
| agent time (s) | 0.0 |

## Placement: 2 of 5 (with the reference entries)

| entry | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- |
| agent:hybrid-from-start | 0.03 [0.01, 0.06] | 0.12 [0.06, 0.22] | 1.00 | 1.00 |
| **agent:examples.agent_submission:Cautious** | 0.05 [0.02, 0.08] | 0.15 [0.08, 0.26] | 1.00 | 1.51 |
| agent:follow-policy | 0.20 [0.14, 0.26] | 0.57 [0.44, 0.68] | 1.00 | 1.57 |
| agent:react-on-warning | 0.23 [0.17, 0.29] | 0.60 [0.47, 0.71] | 1.00 | 1.45 |
| agent:legacy | 0.43 [0.34, 0.51] | 0.72 [0.59, 0.81] | 1.00 | 1.00 |

Paired comparison with each reference (exact sign test over scenarios):

* vs `agent:legacy`: **better** (exposed_share: differ in 45, p = 8.65e-10)
* vs `agent:hybrid-from-start`: **tie (not distinguishable)** (exposed_share: differ in 3, p = 0.25)
* vs `agent:react-on-warning`: **better** (exposed_share: differ in 35, p = 4.18e-07)
* vs `agent:follow-policy`: **better** (exposed_share: differ in 34, p = 7.66e-07)

## Diagnosis and suggestions

### [minor (within noise)] K1: Exposed when only ML-KEM breaks

* Evidence: 3 scenario(s), e.g. c-ledger-jp-2026-029
* Suggestion: Use a hybrid KEM (X25519 + ML-KEM, e.g. X-Wing) so that one broken component is not enough.

### [minor (within noise)] K2: Harvested in transit before migrating

* Evidence: 3 scenario(s); transit exposure 0.03 vs 0.02 for agent:hybrid-from-start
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

* Agents are compared with scripted baseline agents that mirror reference schemes exactly (tests/test_agents.py); an agent's score says how good its decisions are in this simulation, not how it would behave with real systems or real advisories.
* 60 scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger sets separate some ties that this one cannot.
* Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a security proof or a certification.
* One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found.
* One archive key pair per KEM (no key rotation), no forward secrecy in transit, attack cost not modelled; sensitivity periods of the packs are assumptions.
