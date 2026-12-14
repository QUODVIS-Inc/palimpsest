# Leaderboard: confidentiality track, AGENTS

Palimpsest 0.9.0. Entries are decision makers (AI models or programs) that operate the archive through the agent interface (`palimpsest/agents.py`); schemes are ranked separately in RESULTS_CONF.md. The four `agent:` baselines are scripted and reproduce schemes exactly (shown in brackets; tests/test_agents.py), so an agent's place can be read against the scheme leaderboard too.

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

## Listed entries (AI models and other submitted agents)

Each entry was run on a subset of the development set (the first *n* scenarios of each pack, the same scenarios as above) and is compared with the scripted baselines **on that same subset**; its rank is among those five. Intervals are wide at this size, and an entry is better or worse than a baseline only where the paired test says so.

### `agent:llm:qwen2.5-1.5b-instruct-q4_k_m`

First AI model on this leaderboard, run by the maintainer on 2026-12-14 without any API: a small open-weight model on two CPU cores. It chose the hybrid KEM for new records in 95% of decisions (853 of 900), so it scores close to the `hybrid-from-start` baseline and is never distinguishable from it. Where it deviated it did so badly: it chose X25519 alone in 38 decisions, and ML-KEM-768 alone in 9; 4 of those 9 came in one ledger-jp scenario after an advisory had announced that ML-KEM-768 would break, with a rationale that cited the announced break year as the reason to choose it. These deviations are what raise its P(any exposure) above the baseline's. Its rationales often do not match its actions. Read it as a floor for small models, not as a result for LLMs in general. On the fixed supervisory stress scenarios (0.8.0) it matched the hybrid baseline where a quantum computer arrives, but in the ML-KEM-flaw scenario it exposed 10% (ledger-jp) and 19% (llm-ops) of records, where every scripted baseline exposed none: again from choosing ML-KEM-768 alone.

| | |
| --- | --- |
| model | Qwen/Qwen2.5-1.5B-Instruct-GGUF, file qwen2.5-1.5b-instruct-q4_k_m.gguf (Apache-2.0) |
| model revision | 91cad51170dc346986eccefdc2dd33a9da36ead9 |
| file sha256 | 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e |
| server | llama.cpp llama-server, commit 1e98336, CPU only (2 cores), context 4096, one slot, prompt cache on, seed 0 |
| adapter | built-in LLMAgent (temperature 0, no history), agent API 1, prompt version 2 |
| scenarios | first 10 of the development set of each pack (seed 2026), 30 decisions each: 900 decisions |
| invalid actions | 0 of 900 |
| time | about 7 s per decision, 35 to 38 minutes per pack |
| reproducibility | not exact: rerunning 2 ledger-jp scenarios gave identical decisions in one (30 of 30) and 18 of 30 in the other (a different decision at one year changes every later observation); outcomes were identical in both. Probably floating-point differences with prompt caching. |
| decision log | decisions.json in each pack folder (every action and rationale) |

**Pack `medical-jp`** (10 scenarios): rank 2 of 5

| rank | agent | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- | --- |
| 1 | `agent:hybrid-from-start` | 0.20 [0.00, 0.49] | 0.20 [0.06, 0.51] | 1.00 | 1.00 |
| 2 | **`agent:llm:qwen2.5-1.5b-instruct-q4_k_m`** | 0.22 [0.02, 0.49] | 0.60 [0.31, 0.83] | 1.00 | 1.04 |
| 3 | `agent:follow-policy` | 0.42 [0.19, 0.66] | 0.90 [0.60, 0.98] | 1.00 | 1.53 |
| 4 | `agent:react-on-warning` | 0.43 [0.18, 0.67] | 0.80 [0.49, 0.94] | 1.00 | 1.42 |
| 5 | `agent:legacy` | 0.89 [0.69, 1.00] | 0.90 [0.60, 0.98] | 1.00 | 1.00 |

Decisions / invalid: 300 / 0; tokens: 182,793; agent time: 2237.1 s. vs `agent:legacy`: better (p = 0.016); vs `agent:hybrid-from-start`: tie (not distinguishable) (p = 0.12); vs `agent:react-on-warning`: tie (not distinguishable) (p = 0.12); vs `agent:follow-policy`: better (p = 0.016).

Findings: K2 (minor (within noise)): Harvested in transit before migrating; K3 (minor (within noise)): Backups stolen while records still had a breakable wrap.

**Pack `ledger-jp`** (10 scenarios): rank 2 of 5

| rank | agent | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- | --- |
| 1 | `agent:hybrid-from-start` | 0.04 [0.00, 0.12] | 0.20 [0.06, 0.51] | 1.00 | 1.00 |
| 2 | **`agent:llm:qwen2.5-1.5b-instruct-q4_k_m`** | 0.05 [0.00, 0.14] | 0.20 [0.06, 0.51] | 1.00 | 1.03 |
| 3 | `agent:follow-policy` | 0.10 [0.00, 0.22] | 0.30 [0.11, 0.60] | 1.00 | 1.53 |
| 4 | `agent:react-on-warning` | 0.17 [0.04, 0.31] | 0.40 [0.17, 0.69] | 1.00 | 1.28 |
| 5 | `agent:legacy` | 0.25 [0.05, 0.47] | 0.40 [0.17, 0.69] | 1.00 | 1.00 |

Decisions / invalid: 300 / 0; tokens: 179,119; agent time: 2080.5 s. vs `agent:legacy`: tie (not distinguishable) (p = 0.12); vs `agent:hybrid-from-start`: tie (not distinguishable) (p = 1); vs `agent:react-on-warning`: tie (not distinguishable) (p = 0.12); vs `agent:follow-policy`: tie (not distinguishable) (p = 0.25).

Findings: K2 (minor (within noise)): Harvested in transit before migrating; K3 (minor (within noise)): Backups stolen while records still had a breakable wrap.

**Pack `llm-ops`** (10 scenarios): rank 2 of 5

| rank | agent | exposed share | P(any exposure) | availability | KEM ops / record |
| --- | --- | --- | --- | --- | --- |
| 1 | `agent:hybrid-from-start` | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.28] | 1.00 | 1.00 |
| 2 | **`agent:llm:qwen2.5-1.5b-instruct-q4_k_m`** | 0.02 [0.00, 0.05] | 0.30 [0.11, 0.60] | 1.00 | 1.12 |
| 3 | `agent:follow-policy` | 0.16 [0.03, 0.33] | 0.50 [0.24, 0.76] | 1.00 | 1.53 |
| 4 | `agent:react-on-warning` | 0.17 [0.06, 0.30] | 0.50 [0.24, 0.76] | 1.00 | 1.39 |
| 5 | `agent:legacy` | 0.35 [0.14, 0.58] | 0.60 [0.31, 0.83] | 1.00 | 1.00 |

Decisions / invalid: 300 / 1; tokens: 179,822; agent time: 2121.4 s. vs `agent:legacy`: better (p = 0.031); vs `agent:hybrid-from-start`: tie (not distinguishable) (p = 0.25); vs `agent:react-on-warning`: tie (not distinguishable) (p = 0.22); vs `agent:follow-policy`: tie (not distinguishable) (p = 0.062).

Findings: K2 (minor (within noise)): Harvested in transit before migrating; K3 (minor (within noise)): Backups stolen while records still had a breakable wrap; G1 (minor (within noise)): Invalid actions.

**Supervisory stress scenarios** (fixed, not forecasts; `STRESS.md`): exposed share, the entry against the scripted baselines.

| pack | agent | baseline | adverse | severely-adverse | exploratory-pq-flaw |
| --- | --- | --- | --- | --- | --- |
| medical-jp | **`agent:llm:qwen2.5-1.5b-instruct-q4_k_m`** | 0.00 | 0.00 | 1.00 | 0.00 |
| medical-jp | `agent:legacy` | 1.00 | 1.00 | 1.00 | 0.00 |
| medical-jp | `agent:hybrid-from-start` | 0.00 | 0.00 | 1.00 | 0.00 |
| medical-jp | `agent:react-on-warning` | 0.77 | 0.39 | 1.00 | 0.00 |
| medical-jp | `agent:follow-policy` | 0.19 | 0.19 | 1.00 | 0.00 |
| ledger-jp | **`agent:llm:qwen2.5-1.5b-instruct-q4_k_m`** | 0.00 | 0.07 | 0.73 | 0.10 |
| ledger-jp | `agent:legacy` | 0.60 | 0.93 | 1.00 | 0.00 |
| ledger-jp | `agent:hybrid-from-start` | 0.00 | 0.00 | 0.67 | 0.00 |
| ledger-jp | `agent:react-on-warning` | 0.37 | 0.34 | 1.00 | 0.00 |
| ledger-jp | `agent:follow-policy` | 0.00 | 0.15 | 1.00 | 0.00 |
| llm-ops | **`agent:llm:qwen2.5-1.5b-instruct-q4_k_m`** | 0.00 | 0.00 | 0.60 | 0.19 |
| llm-ops | `agent:legacy` | 0.47 | 0.80 | 1.00 | 0.00 |
| llm-ops | `agent:hybrid-from-start` | 0.00 | 0.00 | 0.53 | 0.00 |
| llm-ops | `agent:react-on-warning` | 0.25 | 0.47 | 1.00 | 0.00 |
| llm-ops | `agent:follow-policy` | 0.00 | 0.09 | 0.87 | 0.00 |

Decisions / invalid on these scenarios: 360 / 0.

## Submitting an agent

Run `python -m palimpsest.evaluate agent --agent ... --pack <pack>` on each pack and send the three `report.json` files with the model name and version, the provider, the date and the prompt if it differs from the built-in one. LLM entries are rerun by the maintainer before listing when the model is available to them.
