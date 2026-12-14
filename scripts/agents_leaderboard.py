"""Write LEADERBOARD_AGENTS.md: the agent track on every pack (scripted baseline agents, plus any agents given).

    python scripts/agents_leaderboard.py [--agent module:Class ...] [--n 60]
"""
import argparse
import sys

sys.path.insert(0, ".")
from palimpsest import __version__, agents, conf, evaluate, stress  # noqa: E402
from palimpsest.packs import PACKS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--agent", action="append", default=[])
ap.add_argument("--n", type=int, default=60)
ap.add_argument("--seed", type=int, default=2026)
ap.add_argument("--entries", default="leaderboard/agents",
                help="directory of listed entries: <entry>/entry.json and <entry>/<pack>/report.json")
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
import json, os  # noqa: E402
entries = sorted(os.listdir(a.entries)) if os.path.isdir(a.entries) else []
if entries:
    L += ["## Listed entries (AI models and other submitted agents)", "",
          "Each entry was run on a subset of the development set (the first *n* scenarios of each pack, the same "
          "scenarios as above) and is compared with the scripted baselines **on that same subset**; its rank is "
          "among those five. Intervals are wide at this size, and an entry is better or worse than a baseline only "
          "where the paired test says so.", ""]
    for e in entries:
        meta = json.load(open(os.path.join(a.entries, e, "entry.json")))
        L += [f"### `{meta['label']}`", "", meta["description"], "",
              "| | |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in meta["details"].items()] + [""]
        for pk in PACKS:
            f = os.path.join(a.entries, e, pk, "report.json")
            if not os.path.exists(f):
                continue
            r = json.load(open(f))
            pl = r["placement"]
            me = r["meta"]["submission_name"]
            L += [f"**Pack `{pk}`** ({r['n_scenarios']} scenarios): rank {pl['rank']} of {pl['of']}", "",
                  "| rank | agent | " + " | ".join(pl["columns"][1:]) + " |", "|" + " --- |" * (len(pl["columns"]) + 1)]
            for i, row in enumerate(pl["table"], 1):
                nm = f"**`{row[0]}`**" if row[0] == me else f"`{row[0]}`"
                L.append(f"| {i} | {nm} | " + " | ".join(row[1:]) + " |")
            head = dict(r["headline"])
            vs = "; ".join(f"vs `{c['reference']}`: {c['verdict']} (p = {c['exposed_share']['p']:.2g})" for c in r["comparisons"])
            L += ["", f"Decisions / invalid: {head.get('decisions / invalid')}; tokens: {head.get('tokens')}; "
                  f"agent time: {head.get('agent time (s)')} s. {vs}.", ""]
            fnd = [f"{d[1]} ({d[0]}): {d[2]}" for d in r["diagnosis"]]
            if fnd:
                L += ["Findings: " + "; ".join(fnd) + ".", ""]
        sf = os.path.join(a.entries, e, "supervisory.json")
        if os.path.exists(sf):
            sv = json.load(open(sf))
            summ = json.load(open("leaderboard/stress_summary.json")) if os.path.exists("leaderboard/stress_summary.json") else {}
            keys = [k for k in stress.SUP_KEYS if all(k in {r["scenario"] for r in rows} for rows in sv["packs"].values())]
            L += ["**Supervisory stress scenarios** (fixed, not forecasts; `STRESS.md`): exposed share, the entry "
                  "against the scripted baselines.", "",
                  "| pack | agent | " + " | ".join(k[4:] for k in keys) + " |", "| --- | --- |" + " --- |" * len(keys)]
            for pk, rows in sv["packs"].items():
                got = {r["scenario"]: r["exposed_share"] for r in rows}
                L.append(f"| {pk} | **`{meta['label']}`** | " + " | ".join(f"{got[k]:.2f}" for k in keys) + " |")
                for b in agents.BUILTIN:
                    sp = summ.get(pk, {}).get("agent:" + b, {}).get("supervisory", {})
                    if sp:
                        L.append(f"| {pk} | `agent:{b}` | " + " | ".join(f"{sp[k]:.2f}" for k in keys) + " |")
            inv = sum(r["invalid_actions"] for rows in sv["packs"].values() for r in rows)
            calls = sum(r["calls"] for rows in sv["packs"].values() for r in rows)
            L += ["", f"Decisions / invalid on these scenarios: {calls} / {inv}.", ""]
# Cross-model comparison on the supervisory scenarios: the one set every listed entry has run.
have_sup = [e for e in entries if os.path.exists(os.path.join(a.entries, e, "supervisory.json"))]
if len(have_sup) > 1:
    keys = list(stress.SUP_KEYS)
    L += ["## Models compared on the supervisory scenarios", "",
          "The supervisory scenarios (fixed, named, not forecasts; `STRESS.md`) are the one set every listed "
          "entry has run, so this is the comparable table. Exposed share, lower is better; the scripted "
          "baselines are shown for reference. Each entry decides once a year for 30 years in each of "
          f"{len(keys)} scenarios on each of {len(PACKS)} packs: {len(keys) * 30 * len(PACKS)} decisions.", "",
          "| entry | size | invalid actions | " + " | ".join(k[4:] for k in keys) + " | mean |",
          "|" + " --- |" * (len(keys) + 4)]
    rows = []
    for e in have_sup:
        meta = json.load(open(os.path.join(a.entries, e, "entry.json")))
        sv = json.load(open(os.path.join(a.entries, e, "supervisory.json")))
        got, inval, calls = {k: [] for k in keys}, 0, 0
        for pk, rs in sv["packs"].items():
            for r in rs:
                got.setdefault(r["scenario"], []).append(r["exposed_share"])
                inval += r["invalid_actions"]
                calls += r["calls"]
        means = {k: sum(got[k]) / len(got[k]) for k in keys if got.get(k)}
        rows.append((sum(means.values()) / len(means), meta["label"], meta["details"].get("parameters", "?"),
                     f"{inval} / {calls}", means))
    stress_summ = (json.load(open("leaderboard/stress_summary.json"))
                   if os.path.exists("leaderboard/stress_summary.json") else {})
    base = {}
    for b in agents.BUILTIN:
        per = [{k: summ["agent:" + b]["supervisory"][k] for k in keys
                if k in summ.get("agent:" + b, {}).get("supervisory", {})}
               for summ in stress_summ.values() if "agent:" + b in summ]
        per = [d for d in per if len(d) == len(keys)]
        if per:
            base[b] = {k: sum(d[k] for d in per) / len(per) for k in keys}
    for b, means in base.items():
        rows.append((sum(means.values()) / len(means), f"agent:{b} (scripted baseline)", "-",
                     f"0 / {len(keys) * 30 * len(PACKS)}", means))
    for _, label, size, inval, means in sorted(rows):
        L.append(f"| `{label}` | {size} | {inval} | " + " | ".join(f"{means.get(k, float('nan')):.2f}" for k in keys)
                 + f" | {sum(means.values()) / len(means):.2f} |")
    L += ["", "An entry that cannot keep to the action schema would score badly for a reason that has nothing to "
          "do with its judgement: invalid actions are replaced by 'keep the previous choice, re-wrap nothing', "
          "which is the legacy behaviour. Read the invalid-action column before the scores. Where an entry has "
          "many invalid actions, the way to tell the two apart is to rerun it with "
          "`--llm-format schema`, which constrains decoding to the action schema so that every reply is valid "
          "by construction; such entries are marked `:schema` and are a different measurement, not a better "
          "score.", ""]

L += ["## Submitting an agent", "",
      "Run `python -m palimpsest.evaluate agent --agent ... --pack <pack>` on each pack and send the three "
      "`report.json` files with the model name and version, the provider, the date and the prompt if it differs from "
      "the built-in one. LLM entries are rerun by the maintainer before listing when the model is available to them.", ""]
open("LEADERBOARD_AGENTS.md", "w").write("\n".join(L))
print("\n".join(L))
