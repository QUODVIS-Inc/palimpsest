"""Write LEADERBOARD_AGENTS.md: the agent track on every pack (scripted baseline agents, plus any agents given).

    python scripts/agents_leaderboard.py [--agent module:Class ...] [--n 60]
"""
import argparse
import sys

sys.path.insert(0, ".")
from palimpsest import __version__, agents, conf, evaluate  # noqa: E402
from palimpsest.packs import PACKS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--agent", action="append", default=[])
ap.add_argument("--n", type=int, default=60)
ap.add_argument("--seed", type=int, default=2026)
a = ap.parse_args()
names = [agents.make_agent_scheme("builtin:" + b) for b in agents.BUILTIN] + [agents.make_agent_scheme(x) for x in a.agent]
L = ["# Leaderboard: confidentiality track, AGENTS", "",
     f"Palimpsest {__version__}. Entries are decision makers (AI models or programs) that operate the archive through "
     "the agent interface (`palimpsest/agents.py`); schemes are ranked separately in RESULTS_CONF.md. The four "
     "`agent:` baselines are scripted and reproduce schemes exactly (shown in brackets; tests/test_agents.py), so an "
     "agent's place can be read against the scheme leaderboard too.", "",
     "Ranking: owner availability first, then exposed share (mean, 95% bootstrap interval), then KEM operations. "
     "Entries whose intervals overlap are not distinguishable on this set.", ""]
for pk in PACKS:
    scs = conf.generate(pk, a.seed, a.n)
    cells = [conf.run_one(sc, n) for sc in scs for n in names]
    card = evaluate.conf_card(cells, names[0], names[1:], "agent")
    L += [f"## Pack `{pk}` ({a.n} scenarios, seed {a.seed})", "",
          "| rank | agent | exposed share | P(any exposure) | availability | KEM ops / record | decisions | invalid |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    by = {}
    for c in cells:
        st = by.setdefault(c["scheme"], [0, 0])
        st[0] += c["agent"]["calls"]
        st[1] += c["agent"]["invalid_actions"]
    for i, row in enumerate(card["placement"]["table"], 1):
        b = row[0].split(":", 1)[1]
        mirror = f" [= {agents.MIRRORS[b]}]" if b in agents.MIRRORS else ""
        L.append(f"| {i} | `{row[0]}`{mirror} | " + " | ".join(row[1:]) + f" | {by[row[0]][0]} | {by[row[0]][1]} |")
    L.append("")
L += ["## Submitting an agent", "",
      "Run `python -m palimpsest.evaluate agent --agent ... --pack <pack>` on each pack and send the three "
      "`report.json` files with the model name and version, the provider, the date and the prompt if it differs from "
      "the built-in one. LLM entries are rerun by the maintainer before listing when the model is available to them.", ""]
open("LEADERBOARD_AGENTS.md", "w").write("\n".join(L))
print("\n".join(L))
