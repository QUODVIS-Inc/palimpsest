#!/usr/bin/env bash
# Regenerate every result document from scratch, then record what produced them.
#
#   ./scripts/reproduce.sh            # everything except the agent entries (about an hour on two cores)
#   ./scripts/reproduce.sh --quick    # the fast parts only (minutes): protocol, implementation checks, estimates
#
# Agent entries are not regenerated: they need a model server, and a local model at temperature 0 is not
# byte-reproducible (REPRODUCE.md explains). To rerun one, start an OpenAI-compatible server and use
# scripts/agent_supervisory.py and palimpsest.evaluate with the model file named in that entry's entry.json.
set -euo pipefail
cd "$(dirname "$0")/.."
QUICK=0
[ "${1:-}" = "--quick" ] && QUICK=1

step() { printf '\n== %s  (%s)\n' "$1" "$(date +%T)"; }

step "tests"
python -m pytest -q

step "protocol track"
python -m palimpsest.protocol

step "implementation checks"
python -m palimpsest.implcheck

step "published estimates"
python -m palimpsest.estimates

if [ "$QUICK" = "0" ]; then
  step "confidentiality stress sets"
  python -m palimpsest.stress --schemes all+agents

  step "integrity stress sets"
  python -m palimpsest.stress_integrity

  step "worst-case search beyond the grids"
  python scripts/worst_case.py

  step "agent leaderboard (from the entries already recorded)"
  python scripts/agents_leaderboard.py

  cp results/stress_summary.json results/stress_integrity_summary.json leaderboard/
fi
cp results/protocol_summary.json leaderboard/

step "provenance"
python scripts/h1.py                                  # H1.md
python scripts/pal06.py                               # DOMINANCE.md
python scripts/h2.py                                  # H2.md, H3 tables
python scripts/audit_agents.py                        # AGENT_AUDIT.md
python scripts/h456.py                                # H456.md (about 5 minutes)
python scripts/audit_demo.py                          # AUDIT.md
python scripts/figures.py                             # figures/*.svg
python scripts/check_stale.py                         # every document is current
python -m palimpsest.provenance

printf '\nDone. Compare provenance.json with the one in the repository; any difference in a document hash\n'
printf 'means that document changed. Result files under results/ are not tracked (see .gitignore).\n'
