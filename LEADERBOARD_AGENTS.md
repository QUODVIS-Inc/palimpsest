# Leaderboard: confidentiality track, AGENTS

Palimpsest 0.6.0. Entries are decision makers (AI models or programs) that operate the archive through the agent interface (`palimpsest/agents.py`); schemes are ranked separately in RESULTS_CONF.md. The four `agent:` baselines are scripted and reproduce schemes exactly (shown in brackets; tests/test_agents.py), so an agent's place can be read against the scheme leaderboard too.

Ranking: owner availability first, then exposed share (mean, 95% bootstrap interval), then KEM operations. Entries whose intervals overlap are not distinguishable on this set.

## Pack `medical-jp` (60 scenarios, seed 2026)

| rank | agent | exposed share | P(any exposure) | availability | KEM ops / record | decisions | invalid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `agent:hybrid-from-start` [= c3_xwing_combiner] | 0.15 [0.07, 0.24] | 0.15 [0.08, 0.26] | 1.00 | 1.00 | 1800 | 0 |
| 2 | `agent:follow-policy` [= c4_policy_migrate] | 0.40 [0.30, 0.49] | 0.70 [0.57, 0.80] | 1.00 | 1.58 | 1800 | 0 |
| 3 | `agent:react-on-warning` [= c1_x25519_rewrap] | 0.44 [0.34, 0.54] | 0.67 [0.54, 0.77] | 1.00 | 1.44 | 1800 | 0 |
| 4 | `agent:legacy` [= c0_x25519] | 0.68 [0.55, 0.78] | 0.70 [0.57, 0.80] | 1.00 | 1.00 | 1800 | 0 |

## Pack `ledger-jp` (60 scenarios, seed 2026)

| rank | agent | exposed share | P(any exposure) | availability | KEM ops / record | decisions | invalid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `agent:hybrid-from-start` [= c3_xwing_combiner] | 0.03 [0.01, 0.06] | 0.12 [0.06, 0.22] | 1.00 | 1.00 | 1800 | 0 |
| 2 | `agent:follow-policy` [= c4_policy_migrate] | 0.20 [0.14, 0.26] | 0.57 [0.44, 0.68] | 1.00 | 1.57 | 1800 | 0 |
| 3 | `agent:react-on-warning` [= c1_x25519_rewrap] | 0.23 [0.17, 0.29] | 0.60 [0.47, 0.71] | 1.00 | 1.45 | 1800 | 0 |
| 4 | `agent:legacy` [= c0_x25519] | 0.43 [0.34, 0.51] | 0.72 [0.59, 0.81] | 1.00 | 1.00 | 1800 | 0 |

## Pack `llm-ops` (60 scenarios, seed 2026)

| rank | agent | exposed share | P(any exposure) | availability | KEM ops / record | decisions | invalid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `agent:hybrid-from-start` [= c3_xwing_combiner] | 0.02 [0.00, 0.05] | 0.05 [0.02, 0.14] | 1.00 | 1.00 | 1800 | 0 |
| 2 | `agent:follow-policy` [= c4_policy_migrate] | 0.15 [0.10, 0.21] | 0.47 [0.35, 0.59] | 1.00 | 1.54 | 1800 | 0 |
| 3 | `agent:react-on-warning` [= c1_x25519_rewrap] | 0.21 [0.15, 0.27] | 0.53 [0.41, 0.65] | 1.00 | 1.48 | 1800 | 0 |
| 4 | `agent:legacy` [= c0_x25519] | 0.39 [0.31, 0.47] | 0.73 [0.61, 0.83] | 1.00 | 1.00 | 1800 | 0 |

## Submitting an agent

Run `python -m palimpsest.evaluate agent --agent ... --pack <pack>` on each pack and send the three `report.json` files with the model name and version, the provider, the date and the prompt if it differs from the built-in one. LLM entries are rerun by the maintainer before listing when the model is available to them.
