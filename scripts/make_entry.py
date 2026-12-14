"""Write the entry.json for a listed agent entry (the metadata a reader needs to judge and rerun it).

    python scripts/make_entry.py --entry leaderboard/agents/<alias> --model-file /path/to.gguf \
        --repo Org/Repo-GGUF --revision SHA --license apache-2.0 --parameters 1.5B [--note "..."]
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

ap = argparse.ArgumentParser()
ap.add_argument("--entry", required=True)
ap.add_argument("--model-file", required=True)
ap.add_argument("--repo", required=True)
ap.add_argument("--revision", default="")
ap.add_argument("--license", required=True)
ap.add_argument("--parameters", required=True)
ap.add_argument("--note", default="")
ap.add_argument("--description", default="")
ap.add_argument("--date", default="2026-12-14")
a = ap.parse_args()

h = hashlib.sha256()
with open(a.model_file, "rb") as f:
    for b in iter(lambda: f.read(1 << 20), b""):
        h.update(b)
commit = subprocess.run(["git", "-C", "/home/claude/llm/llama.cpp", "log", "-1", "--format=%h"],
                        capture_output=True, text=True).stdout.strip()
alias = os.path.basename(a.entry.rstrip("/"))
meta = {
    "label": f"agent:llm:{alias}",
    "description": a.description,
    "details": {
        "model": f"{a.repo}, file {os.path.basename(a.model_file)} ({a.license})",
        "parameters": a.parameters,
        "model revision": a.revision or "(repository main at the time of the run)",
        "file sha256": h.hexdigest(),
        "server": f"llama.cpp llama-server, commit {commit}, CPU only (2 cores), context 4096, one slot, "
                  "prompt cache on, seed 0",
        "adapter": "built-in LLMAgent (temperature 0, no history), agent API 1, prompt version 2",
        "run by": f"the maintainer, {a.date}, with no API access",
    },
}
if a.note:
    meta["details"]["note"] = a.note
os.makedirs(a.entry, exist_ok=True)
json.dump(meta, open(os.path.join(a.entry, "entry.json"), "w"), indent=1, ensure_ascii=False)
print("wrote", os.path.join(a.entry, "entry.json"))
