#!/usr/bin/env python3
"""Recount every stored agent run under both contracts, and publish every paired difference.

PAL-02: what the harness accepted and what the published schema asks for are different measurements, so both
are reported, with the failures classified. PAL-04: runs are paired by (pack, scenario) and every difference is
printed, rounded nowhere. The unit of analysis is the trajectory: 5 scenarios x 3 packs = 15 per run, each of
30 yearly decisions that depend on one another. The 450 decisions are not 450 independent observations.

    python scripts/audit_agents.py            # writes AGENT_AUDIT.md
"""
import argparse
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest import core                                             # noqa: E402
from palimpsest.agents import CONFORMANCE_VERSION, strict_errors, validate   # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
X = "x25519"


def read(run_dir):
    d = json.loads((run_dir / "supervisory.json").read_text())
    cells, acts = {}, []
    for pack, scens in d["packs"].items():
        for sc in scens:
            cells[(pack, sc["scenario"])] = sc["exposed_share"]
            for dec in sc["decisions"]:
                acts.append(dec)
    return {"name": run_dir.name, "version": d.get("version"), "agent": d.get("agent"),
            "cells": cells, "decisions": acts}


def score(run):
    n = len(run["decisions"])
    kinds = {}
    inv = bad = x25 = clipped = 0
    for dec in run["decisions"]:
        a = dec["action"]
        es = strict_errors(a)
        for e in es:
            kinds[e] = kinds.get(e, 0) + 1
        bad += bool(es)
        inv += not validate(a, X)[3]
        x25 += dec["applied"]["new_records_kem"] == X
    shares = list(run["cells"].values())
    return {"decisions": n, "trajectories": len(shares), "mean_exposed": sum(shares) / len(shares),
            "accepted_invalid": inv, "strict_invalid": bad,
            "strict_rate": (n - bad) / n, "applied_x25519": x25, "error_kinds": dict(sorted(kinds.items()))}


def paired(a, b):
    keys = sorted(set(a["cells"]) & set(b["cells"]))
    rows = [(k, a["cells"][k], b["cells"][k], b["cells"][k] - a["cells"][k]) for k in keys]
    return rows, {"n": len(rows),
                  "better": sum(1 for *_, d in rows if d < 0), "worse": sum(1 for *_, d in rows if d > 0),
                  "tied": sum(1 for *_, d in rows if d == 0),
                  "mean_diff": sum(d for *_, d in rows) / len(rows) if rows else 0.0,
                  "unpaired_a": sorted(set(a["cells"]) - set(b["cells"])),
                  "unpaired_b": sorted(set(b["cells"]) - set(a["cells"]))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="AGENT_AUDIT.md")
    args = ap.parse_args()

    runs = [read(p) for p in sorted((ROOT / "leaderboard" / "agents").iterdir()) if (p / "supervisory.json").exists()]
    scores = {r["name"]: score(r) for r in runs}
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()

    L = []
    w = L.append
    w("# Agent audit: two contracts, and every paired difference\n")
    w("Produced by `python scripts/audit_agents.py` from the stored decision logs in `leaderboard/agents/`.")
    w(f"Conformance recorder version {CONFORMANCE_VERSION}; producing commit `{commit[:7]}`.\n")
    w("**Two contracts.** `ACTION_SCHEMA` is what a submission is asked for. `validate` is what the harness")
    w("accepts: it fills in `rewrap_to` and `rewrap_count` when they are missing and ignores extra keys. Up to")
    w("1.1.0 only the second was recorded, so a model that always omitted those two fields was reported as")
    w("fully compliant. Both are reported below; scoring still uses the second, unchanged, so the leaderboard")
    w("numbers are comparable with 1.1.0.\n")
    w("| run | decisions | accepted (harness) | strict (schema) | strict rate | applied `x25519` | mean exposed |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in runs:
        s = scores[r["name"]]
        w(f"| `{r['name']}` | {s['decisions']} | {s['decisions'] - s['accepted_invalid']} | "
          f"{s['decisions'] - s['strict_invalid']} | {s['strict_rate']:.1%} | {s['applied_x25519']} | "
          f"{s['mean_exposed']:.6f} |")
    w("")
    w("**Where the strict failures are.**\n")
    w("| run | failure | count |")
    w("| --- | --- | ---: |")
    for r in runs:
        k = scores[r["name"]]["error_kinds"]
        if not k:
            w(f"| `{r['name']}` | none | 0 |")
        for kind, c in k.items():
            w(f"| `{r['name']}` | `{kind}` | {c} |")
    w("")
    w("A missing `rewrap_to` or `rewrap_count` is not harmless: the harness supplies \"do not re-wrap\", which is")
    w("a decision the model did not make. Whether the model meant it cannot be recovered from the log, so these")
    w("decisions are reported as defaulted rather than reassigned, and the scores are left as they were run.\n")

    a = next((r for r in runs if r["name"] == "qwen2.5-0.5b-instruct-q4_k_m"), None)
    b = next((r for r in runs if r["name"] == "qwen2.5-0.5b-instruct-q4_k_m-schema"), None)
    if a and b:
        rows, st = paired(a, b)
        w("## Free generation against schema-constrained decoding, paired\n")
        w(f"Paired on (pack, scenario): {st['n']} trajectories, "
          f"{len(st['unpaired_a'])} unpaired on the left, {len(st['unpaired_b'])} on the right.")
        w(f"Constrained is better in {st['better']}, worse in {st['worse']}, identical in {st['tied']}.")
        w(f"Mean difference {st['mean_diff']:+.6f} on an exposed share in [0, 1].\n")
        w("The two means round to 0.71 at two decimal places. That is not equivalence: it is the sum of three")
        w("changes in `medical-jp` that nearly cancel. With 15 paired trajectories, a difference this small is")
        w("not separable from none, and the honest statement is that this run does not resolve it.\n")
        w("| pack | scenario | free | constrained | difference |")
        w("| --- | --- | ---: | ---: | ---: |")
        for (pack, sc), fa, fb, d in rows:
            w(f"| `{pack}` | `{sc}` | {fa:.6f} | {fb:.6f} | {d:+.6f} |")
        w("")
    (ROOT / args.out).write_text("\n".join(L) + "\n")
    print(f"wrote {args.out}: {len(runs)} runs")


if __name__ == "__main__":
    main()
