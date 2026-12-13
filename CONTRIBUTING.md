# Contributing to Palimpsest

Issues and pull requests go to GitHub: https://github.com/QUODVIS-Inc/palimpsest. The Hugging Face dataset
`quodvis/palimpsest` is a copy updated with each release; please do not open discussions there.

## Submitting an entry: first decide what you are submitting

| You have... | Submit it as | Template |
| --- | --- | --- |
| Code that implements archive behaviour (signing, renewal, wrapping, verification), whoever or whatever wrote it | **Scheme** | "Scheme submission" |
| A decision maker that operates the archive year by year: an AI model, a rule engine, a runbook as code | **Agent** | "Agent submission" |

Schemes and agents are ranked on separate leaderboards. If you are unsure, open the issue anyway and say so.

### Scheme

1. Implement `palimpsest.api` (integrity) or subclass `palimpsest.conf.ConfScheme` (confidentiality). See
   `examples/conf_submission.py` and `examples/sub_ref/`.
2. Run `python -m palimpsest.evaluate scheme --track ... --plugin module:Class` (integrity: add `--sandbox DIR`).
3. Open a "Scheme submission" issue with the code (or a link to it) and the generated `report.json`.

### Agent

1. Implement `act(observation) -> action` (`palimpsest/agents.py`, agent API 1), or use the built-in LLM adapter.
   See `examples/agent_submission.py`.
2. Run `python -m palimpsest.evaluate agent --agent ... --pack <pack>` for each of `medical-jp`, `ledger-jp`,
   `llm-ops`.
3. Open an "Agent submission" issue with the three `report.json` files, the model name and version, the provider,
   the date, and the prompt if you changed it. Never post API keys.

The maintainer reruns submissions before listing them (LLM entries when the model is available to the
maintainer). A listed entry links to its issue.

## Reporting a problem with the benchmark itself

Use "Benchmark problem" for a wrong verdict, an unrealistic scenario, a leak of hidden information to agents, a
statistic that is misused, or anything that makes a ranking misleading. These reports are the most valuable
contributions at this stage.

## Development

```bash
pip install -e ".[test]"
python -m pytest -q
```

Code is Apache-2.0; result files are CC BY 4.0. Changes to scenarios or metrics bump the minor version and are
listed in `CHANGELOG.md`.
