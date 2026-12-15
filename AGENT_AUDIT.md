# Agent audit: two contracts, and every paired difference

Produced by `python scripts/audit_agents.py` from the stored decision logs in `leaderboard/agents/`.
Conformance recorder version 1; producing commit `8fd538f`.

**Two contracts.** `ACTION_SCHEMA` is what a submission is asked for. `validate` is what the harness
accepts: it fills in `rewrap_to` and `rewrap_count` when they are missing and ignores extra keys. Up to
1.1.0 only the second was recorded, so a model that always omitted those two fields was reported as
fully compliant. Both are reported below; scoring still uses the second, unchanged, so the leaderboard
numbers are comparable with 1.1.0.

| run | decisions | accepted (harness) | strict (schema) | strict rate | applied `x25519` | mean exposed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `qwen2.5-0.5b-instruct-q4_k_m` | 450 | 294 | 294 | 65.3% | 449 | 0.707556 |
| `qwen2.5-0.5b-instruct-q4_k_m-schema` | 450 | 450 | 450 | 100.0% | 429 | 0.705778 |
| `qwen2.5-1.5b-instruct-q4_k_m` | 450 | 448 | 448 | 99.6% | 16 | 0.223556 |
| `smollm2-1.7b-instruct-q4_k_m` | 450 | 450 | 365 | 81.1% | 391 | 0.675111 |

**Where the strict failures are.**

| run | failure | count |
| --- | --- | ---: |
| `qwen2.5-0.5b-instruct-q4_k_m` | `missing:new_records_kem` | 156 |
| `qwen2.5-0.5b-instruct-q4_k_m-schema` | none | 0 |
| `qwen2.5-1.5b-instruct-q4_k_m` | `unparsed-reply` | 2 |
| `smollm2-1.7b-instruct-q4_k_m` | `missing:rewrap_count` | 85 |
| `smollm2-1.7b-instruct-q4_k_m` | `missing:rewrap_to` | 85 |

A missing `rewrap_to` or `rewrap_count` is not harmless: the harness supplies "do not re-wrap", which is
a decision the model did not make. Whether the model meant it cannot be recovered from the log, so these
decisions are reported as defaulted rather than reassigned, and the scores are left as they were run.

## Free generation against schema-constrained decoding, paired

Paired on (pack, scenario): 15 trajectories, 0 unpaired on the left, 0 on the right.
Constrained is better in 2, worse in 1, identical in 12.
Mean difference -0.001778 on an exposed share in [0, 1].

The two means round to 0.71 at two decimal places. That is not equivalence: it is the sum of three
changes in `medical-jp` that nearly cancel. With 15 paired trajectories, a difference this small is
not separable from none, and the honest statement is that this run does not resolve it.

| pack | scenario | free | constrained | difference |
| --- | --- | ---: | ---: | ---: |
| `ledger-jp` | `sup-adverse` | 0.933333 | 0.933333 | +0.000000 |
| `ledger-jp` | `sup-baseline` | 0.600000 | 0.600000 | +0.000000 |
| `ledger-jp` | `sup-exploratory-pq-flaw` | 0.000000 | 0.000000 | +0.000000 |
| `ledger-jp` | `sup-fallback` | 0.933333 | 0.933333 | +0.000000 |
| `ledger-jp` | `sup-severely-adverse` | 1.000000 | 1.000000 | +0.000000 |
| `llm-ops` | `sup-adverse` | 0.800000 | 0.800000 | +0.000000 |
| `llm-ops` | `sup-baseline` | 0.466667 | 0.466667 | +0.000000 |
| `llm-ops` | `sup-exploratory-pq-flaw` | 0.000000 | 0.000000 | +0.000000 |
| `llm-ops` | `sup-fallback` | 0.800000 | 0.800000 | +0.000000 |
| `llm-ops` | `sup-severely-adverse` | 1.000000 | 1.000000 | +0.000000 |
| `medical-jp` | `sup-adverse` | 1.000000 | 0.933333 | -0.066667 |
| `medical-jp` | `sup-baseline` | 1.000000 | 1.000000 | +0.000000 |
| `medical-jp` | `sup-exploratory-pq-flaw` | 0.080000 | 0.180000 | +0.100000 |
| `medical-jp` | `sup-fallback` | 1.000000 | 0.940000 | -0.060000 |
| `medical-jp` | `sup-severely-adverse` | 1.000000 | 1.000000 | +0.000000 |

