# Contributing to Palimpsest

Issues and pull requests go to GitHub: https://github.com/QUODVIS-Inc/palimpsest. The Hugging Face dataset
`quodvis/palimpsest` is a copy updated with each release; please do not open discussions there.

## Submitting an entry: first decide what you are submitting

| You have... | Submit it as | Template |
| --- | --- | --- |
| Code that implements archive behaviour (signing, renewal, wrapping, verification), whoever or whatever wrote it | **Scheme** | "Scheme submission" |
| A decision maker that operates the archive year by year: an AI model, a rule engine, a runbook as code | **Agent** | "Agent submission" |
| A handshake configuration: which key exchange and certificate algorithms, and what to do with a peer that cannot do them | **Config** (protocol track) | "Config submission" |

Each kind is ranked on its own leaderboard and never against another kind (`palimpsest/tracks.py`). If you are
unsure, open the issue anyway and say so.

**Not accepted.** Palimpsest evaluates defences, so there is no attack track and no attack submissions; and it
makes no claim about side-channel or fault-injection resistance, which need physical measurement
(`IMPLEMENTATIONS.md` says what the implementation checks do cover).

### Scheme

1. Implement `palimpsest.api` (integrity) or subclass `palimpsest.conf.ConfScheme` (confidentiality). See
   `examples/conf_submission.py` and `examples/`.
2. Run `python -m palimpsest.evaluate scheme --track ... --plugin module:Class` (integrity: add `--sandbox DIR`).
3. Open a "Scheme submission" issue with the code (or a link to it) and the generated `report.json`.

### Config (protocol track)

1. Define a `palimpsest.protocol.HandshakeConfig` (see `examples/protocol_submission.py`).
2. Run `python -m palimpsest.evaluate config --track protocol --plugin module:Name`.
3. Open a "Config submission" issue with the config and the generated `report.json`. Say whether your
   configuration falls back when the peer has no post-quantum support: a fallback always connects and is always
   a downgrade.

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
