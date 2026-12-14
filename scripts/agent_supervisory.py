"""Run one agent on the four supervisory stress scenarios of every pack (palimpsest.stress) and save the result
next to the entry, for LEADERBOARD_AGENTS.md. Cheap enough for slow agents: 12 scenarios, 360 decisions.

    python scripts/agent_supervisory.py --agent llm --llm-model M --llm-base-url URL --entry leaderboard/agents/<entry>
"""
import argparse
import json
import os
import sys

sys.path.insert(0, ".")
from palimpsest import __version__, agents, conf, stress  # noqa: E402
from palimpsest.packs import PACKS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--agent", required=True)
ap.add_argument("--llm-model")
ap.add_argument("--llm-base-url")
ap.add_argument("--llm-format", choices=["free", "schema"], default="free")
ap.add_argument("--entry", required=True)
a = ap.parse_args()
name = agents.make_agent_scheme(a.agent, llm_model=a.llm_model, llm_base_url=a.llm_base_url,
                               llm_format=a.llm_format)
out = {"version": __version__, "stress_version": stress.STRESS_VERSION, "agent": name,
       "format_mode": a.llm_format, "packs": {}}
for p in PACKS:
    rows = []
    for sc in stress.supervisory(p):
        c = conf.run_one(sc, name)
        rows.append({"scenario": sc.name, "exposed_share": c["metrics"]["exposed_share"],
                     "owner_availability": c["metrics"]["owner_availability"],
                     "time_to_crypto_swap": c["metrics"]["time_to_crypto_swap"],
                     "invalid_actions": c["agent"]["invalid_actions"], "calls": c["agent"]["calls"],
                     "decisions": c["agent"]["log"]})
        print(p, sc.name, rows[-1]["exposed_share"], rows[-1]["invalid_actions"], flush=True)
    out["packs"][p] = rows
os.makedirs(a.entry, exist_ok=True)
json.dump(out, open(os.path.join(a.entry, "supervisory.json"), "w"), indent=0, default=str)
