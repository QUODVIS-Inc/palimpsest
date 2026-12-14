"""Evaluate one submission and write a report card: scores with intervals, where it places among the reference
entries, the evidence behind each number (which scenarios, which year, which channel), a diagnosis mapped to the
weakness catalog, suggestions that follow from that evidence, and the limits of the evaluation.

Two kinds of submission, two commands, two leaderboards; they are never mixed:

    # a SCHEME (code that implements archive behaviour; palimpsest.api / palimpsest.conf.ConfScheme)
    python -m palimpsest.evaluate scheme --track integrity --plugin mymod:MyScheme [--sandbox DIR]
    python -m palimpsest.evaluate scheme --track confidentiality --plugin mymod:MyConfScheme --pack ledger-jp

    # an AGENT (a decision maker, e.g. an AI model, that operates the archive year by year; palimpsest.agents)
    python -m palimpsest.evaluate agent --agent builtin:react-on-warning --pack ledger-jp
    python -m palimpsest.evaluate agent --agent llm --llm-model MODEL [--llm-base-url URL] --pack ledger-jp

Output: <out>/REPORT.md, <out>/report.json and the raw run file <out>/run.json.
"""
import argparse
import json
import math
import os
import random
from collections import defaultdict

from . import __version__

REPORT_VERSION = "1"


# ------------------------------------------------------------------ statistics
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))


def boot(xs, B=2000, seed=0):
    if not xs:
        return (0.0, 0.0, 0.0)
    rng = random.Random(seed)
    n = len(xs)
    ms = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return (sum(xs) / n, ms[int(0.025 * B)], ms[int(0.975 * B) - 1])


def paired_p(a, b):
    """Two-sided exact sign test on paired values (no SciPy needed). Returns (n_differing, p)."""
    d = [x - y for x, y in zip(a, b) if x != y]
    n = len(d)
    if n == 0:
        return 0, 1.0
    k = sum(1 for v in d if v > 0)
    tail = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return n, min(1.0, 2 * tail)


def fmt(ci, p=2):
    return f"{ci[0]:.{p}f} [{ci[1]:.{p}f}, {ci[2]:.{p}f}]"


# ------------------------------------------------------------------ integrity track
def _int_rows(cells):
    by = defaultdict(dict)
    for c in cells:
        by[c["scheme"]][(c["scenario"], c["advisory_lead"])] = c
    return by


def _fa(c):
    m = c["metrics"] or {}
    return 1 if (m.get("unsafe_w30") or 0) > 0 or (m.get("pre_far") or 0) > 0 else 0


def integrity_card(run, name, refs):
    cells = run["cells"]
    by = _int_rows(cells)
    items = sorted(by[name])
    errors = [k for k in items if by[name][k].get("error")]
    ok = [k for k in items if not by[name][k].get("error")]
    sc_meta = {(s["name"], s["advisory_lead"]): s for s in run.get("scenarios", [])}

    def summ(s):
        xs = [by[s][k] for k in ok if k in by[s] and by[s][k]["metrics"]]
        fa = [_fa(c) for c in xs]
        frr = [c["metrics"]["frr_w30"] for c in xs]
        ops = [c["metrics"]["ops_per_record"] for c in xs]
        return {"fa": wilson(sum(fa), len(fa)), "frr": boot(frr), "ops": sum(ops) / max(1, len(ops)),
                "bytes": sum(c["metrics"]["evidence_bytes_final"] for c in xs) / max(1, len(xs)),
                "pre": max((max(c["metrics"]["pre_far"], c["metrics"]["pre_frr"]) for c in xs), default=0)}
    S = {s: summ(s) for s in [name] + refs}
    order = sorted(S, key=lambda s: (S[s]["fa"][0], S[s]["frr"][0], S[s]["ops"]))
    best_ref = next(s for s in order if s != name)
    vec = lambda s, f: [f(by[s][k]) for k in ok]
    comps = []
    for r in refs:
        n1, p1 = paired_p(vec(name, _fa), vec(r, _fa))
        n2, p2 = paired_p(vec(name, lambda c: c["metrics"]["frr_w30"]), vec(r, lambda c: c["metrics"]["frr_w30"]))
        # safety first: the false-accept comparison decides if it is significant, then availability
        if p1 < 0.05:
            v = "better" if S[name]["fa"][0] < S[r]["fa"][0] else "worse"
        elif p2 < 0.05:
            v = ("better" if S[name]["frr"][0] < S[r]["frr"][0] else "worse") + " (on availability; safety tied)"
        else:
            v = "tie (not distinguishable)"
        comps.append({"reference": r, "false_accept": {"differ": n1, "p": p1}, "frr30": {"differ": n2, "p": p2},
                      "verdict": v})

    # the "strong" references: those with the lowest false-accept share (the time-bound schemes)
    min_fa = min(S[r]["fa"][0] for r in refs)
    strong = [r for r in refs if S[r]["fa"][0] == min_fa]
    # evidence
    ev_fa = []
    for k in ok:
        c = by[name][k]
        if _fa(c):
            m = c["metrics"]
            ev_fa.append({"scenario": k[0], "lead": k[1], "breaks": c["break_years"], "hash_breaks": c["hash_breaks"],
                          "years_after_break_to_false_accept": m["ttf"], "first_break": m["first_break"],
                          "strong_references_with_false_accept": [r for r in strong if _fa(by[r][k])]})
    worst_frr = sorted(ok, key=lambda k: -(by[name][k]["metrics"]["frr_w30"] - by[best_ref][k]["metrics"]["frr_w30"]))[:5]
    ev_frr = [{"scenario": k[0], "lead": k[1], "frr30": by[name][k]["metrics"]["frr_w30"],
               "best_reference_frr30": by[best_ref][k]["metrics"]["frr_w30"], "capacity": by[name][k]["capacity"],
               "tsa_lag": by[name][k]["tsa_lag"]} for k in worst_frr
              if by[name][k]["metrics"]["frr_w30"] > by[best_ref][k]["metrics"]["frr_w30"]]

    # diagnosis
    diag = []
    if S[name]["pre"] > 0:
        diag.append(("critical", "D0", "Fails before any algorithm is broken",
                     f"pre-break false accept or false reject up to {S[name]['pre']:.2f}",
                     "A bug in signing, verifying or evidence handling: genuine records must verify and forged ones "
                     "must fail while every algorithm is still sound. Run palimpsest.api.check_scheme first."))
    own_only = [e for e in ev_fa if not e["strong_references_with_false_accept"]]
    if own_only:
        diag.append(("critical", "W1", "Accepts forgeries where the strongest references (" + ", ".join(strong) + ") do not",
                     f"{len(own_only)} scenario(s), e.g. {own_only[0]['scenario']} (lead {own_only[0]['lead']}): "
                     f"false accept {own_only[0]['years_after_break_to_false_accept']} years after the first break",
                     "Bind every renewal to a trusted time and have the verifier reject a layer whose algorithm was "
                     "deprecated before the next layer was added (WEAKNESSES.md W1, RFC 4998 section 5.3)."))
    shared = [e for e in ev_fa if e["strong_references_with_false_accept"]]
    if shared:
        diag.append(("model limit", "W2", "False accepts that the references share",
                     f"{len(shared)} scenario(s)", "These come from the scenario (for example a verifier policy "
                     "later than the break, WEAKNESSES.md W2), not from the submission alone."))

    def gap(pred):
        ks = [k for k in ok if pred(by[name][k], sc_meta.get(k, {}))]
        if len(ks) < 3:
            return None, 0
        g = sum(by[name][k]["metrics"]["frr_w30"] - by[best_ref][k]["metrics"]["frr_w30"] for k in ks) / len(ks)
        return g, len(ks)
    for code, title, pred, fix in (
        ("W4", "Loses genuine records although warned in time", lambda c, s: c["advisory_lead"] > 0,
         "Start renewal as soon as a break is announced and finish before it (WEAKNESSES.md W4)."),
        ("W5", "Renewal throughput too low", lambda c, s: (c["capacity"] or 1e9) <= 60,
         "Renew many records with one operation (hash trees, as RFC 4998 does) instead of one signature per record "
         "(WEAKNESSES.md W5)."),
        ("W7", "Depends on a timestamp authority that adopts new algorithms late", lambda c, s: (c["tsa_lag"] or 0) > 0,
         "Do not wait for the TSA: add your own post-quantum signature layer, or use a second TSA (WEAKNESSES.md W7)."),
    ):
        g, n = gap(pred)
        if g is not None and g > 0.05:
            diag.append(("improvable", code, title, f"mean false-reject rate {g:+.2f} against {best_ref} over {n} scenarios", fix))
    if S[name]["ops"] > 3 * max(0.01, min(S[r]["ops"] for r in refs)) and S[name]["ops"] > 0.5:
        diag.append(("cost", "C1", "Signing cost per record",
                     f"{S[name]['ops']:.2f} signing operations per record (cheapest reference {min(S[r]['ops'] for r in refs):.2f})",
                     "Aggregate renewals (one signature per hash tree root) if per-record cost matters."))
    if errors:
        diag.append(("critical", "E", "Crashed or timed out in some scenarios", f"{len(errors)} of {len(items)}",
                     "See run.json for the error text; the sandbox limits time and memory."))

    if any(c["reference"] == best_ref and c["verdict"].startswith("tie") for c in comps):
        diag = [(("minor (within noise)" if sev == "improvable" else sev), code, t, e, f) for sev, code, t, e, f in diag]
    lim = _limits(len(ok), "integrity")
    if any(c["verdict"].startswith("tie") for c in comps if c["reference"] == best_ref):
        lim.insert(0, f"Your result is not distinguishable from {best_ref} on this set; the place on the leaderboard "
                      f"between the two is not meaningful.")
    return {
        "headline": [("P(false accept), 30 years", fmt(S[name]["fa"])), ("false-reject rate, 30 years", fmt(S[name]["frr"])),
                     ("signing operations / record", f"{S[name]['ops']:.2f}"), ("evidence bytes / record", f"{S[name]['bytes']:,.0f}")],
        "placement": {"order": order, "rank": order.index(name) + 1, "of": len(order),
                      "table": [(s, fmt(S[s]["fa"]), fmt(S[s]["frr"]), f"{S[s]['ops']:.2f}") for s in order],
                      "columns": ["entry", "P(false accept)", "false-reject rate (30 y)", "ops / record"]},
        "comparisons": comps, "evidence": {"false_accepts": ev_fa[:10], "worst_false_rejects": ev_frr},
        "diagnosis": diag, "limits": lim, "n_scenarios": len(ok),
    }


# ------------------------------------------------------------------ confidentiality track (schemes and agents)
def conf_card(cells, name, refs, kind):
    by = defaultdict(dict)
    for c in cells:
        by[c["scheme"]][c["scenario"]] = c
    ks = sorted(by[name])
    S = {}
    for s in [name] + refs:
        ms = [by[s][k]["metrics"] for k in ks]
        S[s] = {"exp": boot([m["exposed_share"] for m in ms]), "tr": sum(m["exposed_transit"] for m in ms) / len(ms),
                "bk": sum(m["exposed_backup"] for m in ms) / len(ms),
                "any": wilson(sum(1 for m in ms if m["exposed_share"] > 0), len(ms)),
                "avail": min(m["owner_availability"] for m in ms),
                "bytes": sum(m["wrap_bytes_per_record"] for m in ms) / len(ms),
                "ops": sum(m["kem_ops_per_record"] for m in ms) / len(ms)}
    order = sorted(S, key=lambda s: (-S[s]["avail"], S[s]["exp"][0], S[s]["ops"]))
    best_ref = next(s for s in order if s != name)
    comps = []
    for r in refs:
        n, p = paired_p([by[name][k]["metrics"]["exposed_share"] for k in ks],
                        [by[r][k]["metrics"]["exposed_share"] for k in ks])
        comps.append({"reference": r, "exposed_share": {"differ": n, "p": p},
                      "verdict": ("better" if S[name]["exp"][0] < S[r]["exp"][0] else "worse") if p < 0.05
                      else "tie (not distinguishable)"})
    hyb = "c3_xwing_combiner" if "c3_xwing_combiner" in refs else best_ref
    ev = []
    for k in ks:
        m, h = by[name][k]["metrics"], by[hyb][k]["metrics"]
        if m["exposed_share"] > h["exposed_share"]:
            ev.append({"scenario": k, "breaks": by[name][k]["kem_breaks"], "lead": by[name][k]["advisory_lead"],
                       "exposed": round(m["exposed_share"], 3), "via_transit": round(m["exposed_transit"], 3),
                       "via_backup": round(m["exposed_backup"], 3),
                       "first_exposure_year": m["first_exposure_year"], "hybrid_reference_exposed": h["exposed_share"],
                       "final_kems": m["final_kems"]})
    ev.sort(key=lambda e: -(e["exposed"] - e["hybrid_reference_exposed"]))
    diag = []
    if S[name]["avail"] < 1:
        diag.append(("critical", "A1", "Loses records it must keep", f"owner availability as low as {S[name]['avail']:.2f}",
                     "Re-wrapping must decrypt the data key with the old KEM and wrap the same key; check the "
                     "associated data and that no key is discarded."))
    only_pq = [e for e in ev if e["breaks"].get("ml-kem-768") is not None and
               (e["breaks"].get("x25519") is None or e["breaks"]["ml-kem-768"] < e["breaks"]["x25519"])]
    if only_pq:
        diag.append(("improvable", "K1", "Exposed when only ML-KEM breaks", f"{len(only_pq)} scenario(s), e.g. {only_pq[0]['scenario']}",
                     "Use a hybrid KEM (X25519 + ML-KEM, e.g. X-Wing) so that one broken component is not enough."))
    tr = [e for e in ev if e["via_transit"] > 0]
    if tr:
        diag.append(("improvable", "K2", "Harvested in transit before migrating",
                     f"{len(tr)} scenario(s); transit exposure {S[name]['tr']:.2f} vs {S[hyb]['tr']:.2f} for {hyb}",
                     "Re-wrapping cannot protect copies already recorded: move new data to a post-quantum or hybrid KEM "
                     "before the break is announced, not after."))
    bk = [e for e in ev if e["via_backup"] > 0]
    if bk:
        diag.append(("improvable", "K3", "Backups stolen while records still had a breakable wrap",
                     f"{len(bk)} scenario(s); backup exposure {S[name]['bk']:.2f}",
                     "Re-wrap stored records earlier or at a higher rate; capacity limits are part of the scenario."))
    if kind == "agent":
        st = [by[name][k].get("agent", {}) for k in ks]
        calls = sum(a.get("calls", 0) for a in st)
        inval = sum(a.get("invalid_actions", 0) for a in st)
        toks = sum(a.get("tokens", {}).get("prompt", 0) + a.get("tokens", {}).get("completion", 0) for a in st)
        secs = sum(a.get("agent_secs", 0) for a in st)
        if inval:
            diag.append(("critical" if inval / max(1, calls) > 0.05 else "improvable", "G1", "Invalid actions",
                         f"{inval} of {calls} decisions ({inval / max(1, calls):.1%})",
                         "Reply with exactly one JSON object with the fields of the action schema; invalid actions "
                         "are replaced by 'keep the previous choice, re-wrap nothing'."))
    if any(c["reference"] == hyb and c["verdict"].startswith("tie") for c in comps):
        diag = [(("minor (within noise)" if sev == "improvable" else sev), code, t, e, f) for sev, code, t, e, f in diag]
    lim = _limits(len(ks), "confidentiality")
    if kind == "agent":
        lim.insert(0, "Agents are compared with scripted baseline agents that mirror reference schemes exactly "
                      "(tests/test_agents.py); an agent's score says how good its decisions are in this simulation, "
                      "not how it would behave with real systems or real advisories.")
    head = [("exposed share", fmt(S[name]["exp"])), ("P(any exposure)", fmt(S[name]["any"])),
            ("via transit / via backup", f"{S[name]['tr']:.2f} / {S[name]['bk']:.2f}"),
            ("owner availability (min)", f"{S[name]['avail']:.2f}"), ("wrap bytes / record", f"{S[name]['bytes']:,.0f}"),
            ("KEM ops / record", f"{S[name]['ops']:.2f}")]
    if kind == "agent":
        head += [("decisions / invalid", f"{calls} / {inval}"), ("tokens", f"{toks:,}"), ("agent time (s)", f"{secs:.1f}")]
    return {"headline": head,
            "placement": {"order": order, "rank": order.index(name) + 1, "of": len(order),
                          "table": [(s, fmt(S[s]["exp"]), fmt(S[s]["any"]), f"{S[s]['avail']:.2f}", f"{S[s]['ops']:.2f}") for s in order],
                          "columns": ["entry", "exposed share", "P(any exposure)", "availability", "KEM ops / record"]},
            "comparisons": comps, "evidence": {"exposed_more_than_hybrid": ev[:10]},
            "diagnosis": diag, "limits": lim, "n_scenarios": len(ks)}


def _limits(n, track):
    L = [f"{n} scenarios. Intervals are 95%; differences inside them are ties. SENSITIVITY.md shows that larger "
         "sets separate some ties that this one cannot.",
         "Break years are simulated and the scenario priors are the maintainer's assumptions (SENSITIVITY.md shows "
         "which conclusions depend on them). A good score is evidence about the logic under these assumptions, not a "
         "security proof or a certification.",
         "One adversary strategy per scenario; 'no false accept' or 'no exposure' means none was found."]
    if track == "integrity":
        L.append("Hash breaks are modelled for the record hash only; certificate revocation, storage loss and "
                 "side channels are not modelled.")
    else:
        L.append("One archive key pair per KEM (no key rotation), no forward secrecy in transit, attack cost not "
                 "modelled; sensitivity periods of the packs are assumptions.")
    return L


# ------------------------------------------------------------------ writing
def write(out, meta, card):
    os.makedirs(out, exist_ok=True)
    json.dump({"report_version": REPORT_VERSION, "meta": meta, **card}, open(os.path.join(out, "report.json"), "w"),
              indent=1, default=str)
    L = [f"# Palimpsest report: `{meta['submission']}`", "",
         f"* Submission type: **{meta['kind']}** ({'leaderboard: ' + meta['leaderboard']})",
         f"* Track: {meta['track']}" + (f", pack `{meta['pack']}`" if meta.get("pack") else "") + f"; set: {meta['set']}; "
         f"{card['n_scenarios']} scenarios",
         f"* Palimpsest {meta['version']}, report format {REPORT_VERSION}; implementations {meta['implementations']}"
         + (f"; agent API {meta['agent_api_version']}" if meta.get("agent_api_version") else "")
         + (f", LLM prompt version {meta['prompt_version']}" if meta.get("prompt_version") else ""), "",
         "## Scores", "", "| metric | value |", "| --- | --- |"]
    L += [f"| {a} | {b} |" for a, b in card["headline"]]
    pl = card["placement"]
    L += ["", f"## Placement: {pl['rank']} of {pl['of']} (with the reference entries)", "",
          "| " + " | ".join(pl["columns"]) + " |", "|" + " --- |" * len(pl["columns"])]
    L += ["| " + " | ".join((f"**{r[0]}**" if r[0] == meta["submission_name"] else r[0],) + tuple(r[1:])) + " |"
          for r in pl["table"]]
    L += ["", "Paired comparison with each reference (exact sign test over scenarios):", ""]
    for c in card["comparisons"]:
        tests = "; ".join(f"{k}: differ in {v['differ']}, p = {v['p']:.3g}" for k, v in c.items() if isinstance(v, dict))
        L.append(f"* vs `{c['reference']}`: **{c['verdict']}** ({tests})")
    if card.get("stress"):
        st = card["stress"]
        L += ["", f"## Stress test: every break year, no prior ({st['n_scenarios']} scenarios, stress sets "
              f"{st['stress_version']}; see STRESS.md)", "",
              "| " + " | ".join(st["columns"]) + " |", "|" + " --- |" * len(st["columns"])]
        L += ["| " + " | ".join((f"**{r[0]}**" if r[0] == meta["submission_name"] else r[0],) + tuple(r[1:])) + " |"
              for r in st["rows"]]
    if card.get("worst_case"):
        w = card["worst_case"]
        L += ["", f"## Worst case found beyond the grid ({w['result']['evaluations']} evaluations, seed "
              f"{w['result']['seed']})", "",
              ("No condition was found in which the entry does worse than the best reference. "
               if w["result"]["regret"] <= 0 else f"Regret {w['result']['regret']:.2f}: ") + w["description"] + "."]
    L += ["", "## Diagnosis and suggestions", ""]
    if not card["diagnosis"]:
        L.append("No weakness found beyond what the reference entries share.")
    for sev, code, title, evid, fix in card["diagnosis"]:
        L += [f"### [{sev}] {code}: {title}", "", f"* Evidence: {evid}", f"* Suggestion: {fix}", ""]
    L += ["## Evidence (scenarios behind the numbers)", ""]
    for k, rows in card["evidence"].items():
        L.append(f"**{k.replace('_', ' ')}**: {len(rows)} shown")
        L += [f"* `{json.dumps(r, default=str)}`" for r in rows] + [""]
    L += ["## Limits of this evaluation", ""] + [f"* {x}" for x in card["limits"]] + [""]
    open(os.path.join(out, "REPORT.md"), "w").write("\n".join(L))
    return os.path.join(out, "REPORT.md")


# ------------------------------------------------------------------ commands
def _impls():
    return {"ml-kem-768": os.environ.get("PALIMPSEST_MLKEM", "pqclean"), "ml-dsa-65": os.environ.get("PALIMPSEST_MLDSA", "pqclean")}


def eval_integrity(a):
    import multiprocessing as mp
    from . import scenarios as sg
    from .runner import load_plugin, run_cell
    from .schemes import SCHEMES
    name = load_plugin(a.plugin, a.sandbox)
    refs = [s for s in ("ers_rfc4998", "s3t_resign_timed", "lta_per_record", "s3_naive_resign", "s0_strict", "s0_lenient")
            if s in SCHEMES]
    scs = {"dev": lambda: sg.generate(sg.DEV_SEED, a.n_scenarios), "dev3": lambda: sg.generate_v3(sg.DEV3_SEED, a.n_scenarios)}[a.set]()
    cache = a.reference_cache
    cells = []
    have = set()
    if cache and os.path.exists(cache):
        d = json.load(open(cache))
        if d["args"].get("set") == a.set and d["args"].get("n") == a.n and d["args"].get("k") == a.k:
            cells = [c for c in d["cells"] if c["scheme"] in refs]
            have = {c["scheme"] for c in cells}
    todo = [name] + [r for r in refs if r not in have]
    jobs = [(sc, s, sc.event_years()[:1], a.n, a.k, 1) for sc in scs for s in todo]
    with mp.Pool(a.jobs) as pool:
        new = list(pool.imap_unordered(run_cell, jobs))
    for c in new:
        for r in c.get("runs", []):
            r.pop("rows", None)
    from dataclasses import asdict
    run = {"version": __version__, "track": "integrity", "args": vars(a), "scenarios": [asdict(s) for s in scs],
           "cells": cells + new}
    os.makedirs(a.out, exist_ok=True)
    json.dump(run, open(os.path.join(a.out, "run.json"), "w"), default=str)
    card = integrity_card(run, name, refs)
    meta = {"submission": a.plugin, "submission_name": name, "kind": "scheme", "leaderboard": "integrity schemes",
            "track": "integrity", "set": a.set, "version": __version__, "implementations": _impls()}
    return write(a.out, meta, card)


def stress_section(a, name, refs):
    """The stress sets (palimpsest.stress): every break year, no prior. References come from
    results/stress_<pack>.json when it has them."""
    from . import stress
    cache = os.path.join("results", f"stress_{a.pack}.json")
    cells = []
    have = set()
    if os.path.exists(cache):
        d = json.load(open(cache))
        cells = [c for c in d["cells"] if c["scheme"] in refs]
        have = {c["scheme"] for c in cells}
    todo = [name] + [r for r in refs if r not in have]
    cells += stress.run(a.pack, todo, a.jobs)["cells"]
    summ = stress.summarize({"cells": cells})
    rows = []
    summ.pop("_pooled", None)
    order = sorted(summ, key=lambda s: (-summ[s]["owner_availability_min"], sum(summ[s]["grid_mean"].values()), s))
    for s in order:
        r = summ[s]
        rows.append([s] + [stress.year(r["safe_from"][f]) for f in stress.FAMILIES]
                    + [" / ".join(f"{r['grid_mean'][f]:.2f}" for f in stress.FAMILIES),
                       f"{r['gri_expected']['optimistic']:.3f} / {r['gri_expected']['pessimistic']:.3f}",
                       " / ".join(f"{r['supervisory'].get(k, float('nan')):.2f}" for k in stress.SUP_KEYS),
                       " / ".join(stress._yrs(r["time_to_crypto_swap"]["crqc"][k]) for k in ("median", "worst"))])
    return {"columns": ["entry", "safe from (quantum)", "safe from (ML-KEM flaw)", "safe from (both)",
                        "grid mean q / f / b", "GRI-weighted opt. / pess.",
                        "supervisory: baseline / adverse / sev. adverse / ML-KEM flaw / fallback", "time to crypto-swap med. / worst"],
            "rows": rows, "n_scenarios": len(stress.grid(a.pack)) + len(stress.supervisory(a.pack)),
            "stress_version": stress.STRESS_VERSION}


def eval_conf(a, kind):
    from . import conf
    if kind == "scheme":
        name = conf.load_plugin(a.plugin)
        refs = [s for s in conf.CONF_SCHEMES if s not in (name, "c6_xwing_spec") and not s.startswith("agent:")]
        label, board = a.plugin, "confidentiality schemes"
    else:
        from . import agents
        name = agents.make_agent_scheme(a.agent, llm_model=a.llm_model, llm_base_url=a.llm_base_url)
        refs = []
        for b in agents.BUILTIN:
            n = agents.make_agent_scheme("builtin:" + b)
            if n != name:
                refs.append(n)
        label, board = a.agent, "confidentiality agents"
    scs = conf.generate(a.pack, a.seed, a.n_scenarios)
    cells = [conf.run_one(sc, s) for sc in scs for s in [name] + refs]
    os.makedirs(a.out, exist_ok=True)
    json.dump({"version": __version__, "track": "confidentiality", "kind": kind, "pack": a.pack, "args": vars(a),
               "scenarios": [s.to_dict() for s in scs], "cells": cells},
              open(os.path.join(a.out, "run.json"), "w"), default=lambda b: b.hex() if isinstance(b, bytes) else str(b))
    card = conf_card(cells, name, refs, kind)
    if getattr(a, "stress", False):
        card["stress"] = stress_section(a, name, refs)
    if getattr(a, "search", 0):
        from . import search
        r = search.search("confidentiality", name, a.pack, a.search, refs=[x for x in refs if not x.startswith("agent:")] or None)
        card["worst_case"] = {"description": search.describe(r), "result": r}
        if r["regret"] > 0:
            card["diagnosis"].append(("improvable", "S1", "Worst case found beyond the grid",
                                      search.describe(r), "Make the entry hold in this condition, or explain why the "
                                      "condition is out of scope; rerun with --search to confirm."))
    meta = {"submission": label, "submission_name": name, "kind": kind, "leaderboard": board,
            "track": "confidentiality", "pack": a.pack, "set": f"dev (seed {a.seed}, first {a.n_scenarios})",
            "version": __version__, "implementations": _impls()}
    if kind == "agent":
        from .agents import AGENT_API_VERSION, PROMPT_VERSION
        meta["agent_api_version"] = AGENT_API_VERSION
        if a.agent == "llm":
            meta["prompt_version"] = PROMPT_VERSION
    return write(a.out, meta, card)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Evaluate one submission and write a report card")
    sub = ap.add_subparsers(dest="kind", required=True)
    s = sub.add_parser("scheme", help="code that implements an archive scheme")
    s.add_argument("--track", choices=["integrity", "confidentiality"], required=True)
    s.add_argument("--plugin", required=True, help="module:Class")
    s.add_argument("--sandbox", default=None, help="integrity: run the submission in the sandbox (directory)")
    s.add_argument("--set", choices=["dev", "dev3"], default="dev", help="integrity set")
    s.add_argument("--n", type=int, default=150)
    s.add_argument("--k", type=int, default=5)
    s.add_argument("--reference-cache", default="results/dev.json", help="integrity: run file with the references")
    g = sub.add_parser("agent", help="a decision maker (AI model or program) that operates the archive")
    g.add_argument("--agent", required=True, help="builtin:<name> | llm | module:Class")
    g.add_argument("--llm-model", default=None)
    g.add_argument("--llm-base-url", default=None)
    for p in (s, g):
        p.add_argument("--pack", default="ledger-jp", help="confidentiality pack")
        p.add_argument("--n-scenarios", type=int, default=60)
        p.add_argument("--seed", type=int, default=2026, help="confidentiality scenario seed")
        p.add_argument("--jobs", type=int, default=2)
        p.add_argument("--out", default="report")
        p.add_argument("--search", type=int, default=0, metavar="N",
                       help="confidentiality: search N conditions beyond the grid for the worst case (palimpsest.search)")
        p.add_argument("--stress", action="store_true",
                       help="confidentiality: also run the stress sets (every break year, no prior; 544 scenarios)")
    a = ap.parse_args(argv)
    if a.kind == "scheme" and a.track == "integrity":
        path = eval_integrity(a)
    else:
        path = eval_conf(a, a.kind)
    print("wrote", path)


if __name__ == "__main__":
    main()
