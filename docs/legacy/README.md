# Superseded result sets

These are the results from versions 0.3 to 0.6, when break years were drawn from the maintainer's own
probabilities. They are kept because entries were ranked on them and because the sensitivity analysis in
`SENSITIVITY.md` is what justified removing those priors, not because they are the current answer.

**For current results use `STRESS.md`, `STRESS_INTEGRITY.md` and `STRESS_PROTOCOL.md` in the top directory.**
Those run every break year rather than assuming one, so they do not depend on any prior at all.

| File | What it was |
| --- | --- |
| `RESULTS.md`, `LEADERBOARD.md`, `LEADERBOARD_HELDOUT.md` | Integrity track on the development and held-out sets |
| `RESULTS_V3.md`, `LEADERBOARD_V3_DEV.md` | The v3 scenario generator (hash breaks, timestamp-authority lag) |
| `RESULTS_CONF.md` | Confidentiality track on the development sets |
| `RESULTS_LEGAL.md` | The legal-retention scenarios |
| `SENSITIVITY.md` | How much the conclusions depended on those priors, and the larger-scale runs that checked them. This is the evidence that led to the stress sets. |
