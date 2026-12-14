"""Sensitivity of the results to the scenario priors (the author's assumptions), and larger sets for statistical power.

Run from the repository root:

    python quality/sensitivity.py priors    # every prior varied one at a time; writes results/sens_*.json
    python quality/sensitivity.py scale     # 200 integrity scenarios, 500 confidentiality scenarios per pack, and a
                                            # targeted set where ML-KEM breaks first; writes results/scale_*.json
    python quality/sensitivity.py report    # SENSITIVITY.md from the files above

The integrity track uses 100 records and 3 attacked records per run here (the published sets use 150 and 5), so
its numbers are comparable within this file, not with RESULTS.md; the baseline is rerun at the same size.
"""
import itertools
import json
import multiprocessing as mp
import os
import sys
import time

sys.path.insert(0, os.getcwd())

from palimpsest import conf, priors                      # noqa: E402
from palimpsest.runner import run_cell                    # noqa: E402
from palimpsest.schemes import SCHEMES                    # noqa: E402

R = "results/"
INT_N, INT_K = 100, 3
CONF_SCHEMES = [s for s in conf.CONF_SCHEMES if s != "c6_xwing_spec"]   # identical outcomes to c3, slow (pure Python)

INTEGRITY_VARIANTS = {
    "baseline": {},
    "quantum-early (ECDSA breaks in years 3-10)": {"classical_break": (3, 10)},
    "quantum-late (years 15-35)": {"classical_break": (15, 35)},
    "ML-DSA fragile (breaks in 70%)": {"pq_break_prob": 0.7},
    "ML-DSA never breaks": {"pq_break_prob": 0.0},
    "no hash breaks": {"modes": ("alg",)},
    "warnings late (lead -6 to 0)": {"leads": (-6, -4, -2, 0)},
    "warnings early (lead 5 to 15)": {"leads": (5, 8, 12, 15)},
    "low renewal capacity (5-30/yr)": {"capacities": (5, 10, 30)},
    "slow TSAs (lag 2-6 years)": {"tsa_lags": (2, 4, 6)},
}
CONF_VARIANTS = {
    "baseline": {},
    "quantum computer likely (95%)": {"crqc_prob": 0.95},
    "quantum computer unlikely (40%)": {"crqc_prob": 0.4},
    "quantum-early (X25519 breaks in years 3-10)": {"classical_break": (3, 10)},
    "quantum-late (years 15-35)": {"classical_break": (15, 35)},
    "ML-KEM robust (breaks in 10%)": {"pq_break_prob": 0.1},
    "ML-KEM fragile (breaks in 60%)": {"pq_break_prob": 0.6},
    "warnings late (lead -6 to 0)": {"leads": (-6, -4, -2, 0)},
    "warnings early (lead 5 to 15)": {"leads": (5, 8, 12, 15)},
    "low re-wrap capacity (5-10/yr)": {"capacities": (5, 10)},
}
MEDICAL_SENSITIVITY = {"sensitivity 100 years (pack)": None, "sensitivity 30 years": 30, "sensitivity 10 years": 10}


def run_integrity(scs, n=INT_N, k=INT_K, jobs=2):
    work = [(sc, s, sc.event_years()[:1], n, k, 1) for sc in scs for s in SCHEMES]
    with mp.Pool(jobs) as pool:
        cells = list(pool.imap_unordered(run_cell, work))
    for c in cells:
        for r in c.get("runs", []):
            r.pop("rows", None)
    return cells


def _conf(job):
    return conf.run_one(*job)


def run_conf(scs, jobs=2):
    with mp.Pool(jobs) as pool:
        return list(pool.imap_unordered(_conf, [(sc, s) for sc in scs for s in CONF_SCHEMES]))


def save(name, cells, meta):
    json.dump({"meta": meta, "cells": cells}, open(R + name, "w"), default=str)


def do_priors():
    for i, (nm, ov) in enumerate(INTEGRITY_VARIANTS.items()):
        t = time.time()
        save(f"sens_int_{i:02d}.json", run_integrity(priors.integrity(2026, 60, **ov)), {"variant": nm, "overrides": ov})
        print(f"integrity {nm}: {time.time() - t:.0f}s", flush=True)
    for pack in ("ledger-jp", "llm-ops", "medical-jp"):
        for i, (nm, ov) in enumerate(CONF_VARIANTS.items()):
            save(f"sens_conf_{pack}_{i:02d}.json", run_conf(priors.confidentiality(pack, 2026, 60, **ov)),
                 {"variant": nm, "overrides": ov, "pack": pack})
        print(f"confidentiality {pack} done", flush=True)
    for i, (nm, sy) in enumerate(MEDICAL_SENSITIVITY.items()):
        save(f"sens_med_{i:02d}.json", run_conf(priors.confidentiality("medical-jp", 2026, 60, sensitivity_years=sy)),
             {"variant": nm, "pack": "medical-jp"})
    print("medical sensitivity done", flush=True)


def do_scale():
    t = time.time()
    save("scale_int_200.json", run_integrity(priors.integrity(4242, 200), n=150, k=5), {"variant": "200 scenarios"})
    print(f"integrity 200: {time.time() - t:.0f}s", flush=True)
    for pack in ("ledger-jp", "llm-ops", "medical-jp"):
        save(f"scale_conf_{pack}_500.json", run_conf(priors.confidentiality(pack, 4242, 500)), {"pack": pack})
        save(f"scale_conf_{pack}_pqfirst.json", run_conf(priors.confidentiality(pack, 4243, 150, pq_first_only=True)),
             {"pack": pack, "variant": "ML-KEM breaks first"})
        print(f"confidentiality {pack} done", flush=True)


# ------------------------------------------------------------------ report
def _int_summary(cells):
    by = {}
    for c in cells:
        m = c["metrics"]
        by.setdefault(c["scheme"], []).append((1 if (m["unsafe_w30"] > 0 or m["pre_far"] > 0) else 0, m["frr_w30"]))
    return {s: (sum(a for a, _ in v) / len(v), sum(b for _, b in v) / len(v)) for s, v in by.items()}


def _conf_summary(cells):
    by = {}
    for c in cells:
        by.setdefault(c["scheme"], []).append(c["metrics"]["exposed_share"])
    return {s: (sum(v) / len(v),) for s, v in by.items()}


def _order(summ):
    return sorted(summ, key=lambda s: summ[s])


def _tau(a, b):
    from scipy import stats
    keys = sorted(a)
    return stats.kendalltau([a[k][0] * 10 + a[k][-1] for k in keys], [b[k][0] * 10 + b[k][-1] for k in keys]).statistic


def _paired(cells, metric, a, b, item=lambda c: c["scenario"] + "@" + str(c.get("advisory_lead"))):
    from scipy import stats
    x = {item(c): metric(c) for c in cells if c["scheme"] == a}
    y = {item(c): metric(c) for c in cells if c["scheme"] == b}
    d = [x[k] - y[k] for k in x if x[k] != y[k]]
    if len(d) < 6:
        return len(d), 1.0
    return len(d), stats.wilcoxon(d).pvalue


def report():
    from scipy import stats
    L = ["# Sensitivity to the author's priors, and power at larger scale", "",
         "Generated by `quality/sensitivity.py`. Each prior of the scenario generators is changed on its own and "
         "everything else is kept; the scheme ranking is compared with the baseline (Kendall tau of the ranking "
         "score: false-accept share first, then false-reject rate, for integrity; exposed share for "
         "confidentiality). Integrity runs here use 100 records and 3 attacked records, so they are comparable within "
         "this file only.", ""]
    # integrity priors
    rows, base = [], None
    for i in range(len(INTEGRITY_VARIANTS)):
        d = json.load(open(R + f"sens_int_{i:02d}.json"))
        s = _int_summary(d["cells"])
        base = base or s
        rows.append((d["meta"]["variant"], s))
    L += ["## Integrity track", "", "| prior changed | order (best first) | Kendall tau vs baseline | time-bound schemes: false-accept share | s3_naive_resign false-accept share |",
          "| --- | --- | --- | --- | --- |"]
    tb = ("ers_rfc4998", "s3t_resign_timed", "lta_per_record")
    for nm, s in rows:
        L.append(f"| {nm} | {' > '.join(_order(s))} | {_tau(base, s):.2f} | "
                 f"{max(s[x][0] for x in tb):.2f} | {s['s3_naive_resign'][0]:.2f} |")
    L.append("")
    # confidentiality priors
    for pack in ("ledger-jp", "llm-ops", "medical-jp"):
        rows, base = [], None
        for i in range(len(CONF_VARIANTS)):
            d = json.load(open(R + f"sens_conf_{pack}_{i:02d}.json"))
            s = _conf_summary(d["cells"])
            base = base or s
            rows.append((d["meta"]["variant"], s))
        L += [f"## Confidentiality track, pack `{pack}`", "",
              "| prior changed | order (least exposed first) | Kendall tau vs baseline | X-Wing combiner | ML-KEM alone | X25519 alone |",
              "| --- | --- | --- | --- | --- | --- |"]
        for nm, s in rows:
            L.append(f"| {nm} | {' < '.join(_order(s))} | {_tau(base, s):.2f} | {s['c3_xwing_combiner'][0]:.3f} | "
                     f"{s['c2_mlkem'][0]:.3f} | {s['c0_x25519'][0]:.3f} |")
        L.append("")
    L += ["## Medical pack: sensitivity period", "", "| sensitivity period | order | items where all schemes tie | X25519 alone | X-Wing combiner |",
          "| --- | --- | --- | --- | --- |"]
    for i in range(len(MEDICAL_SENSITIVITY)):
        d = json.load(open(R + f"sens_med_{i:02d}.json"))
        s = _conf_summary(d["cells"])
        per = {}
        for c in d["cells"]:
            per.setdefault(c["scenario"], set()).add(round(c["metrics"]["exposed_share"], 6))
        ties = sum(1 for v in per.values() if len(v) == 1)
        L.append(f"| {d['meta']['variant']} | {' < '.join(_order(s))} | {ties} of {len(per)} | {s['c0_x25519'][0]:.3f} | {s['c3_xwing_combiner'][0]:.3f} |")
    L.append("")
    # scale
    if os.path.exists(R + "scale_int_200.json"):
        d = json.load(open(R + "scale_int_200.json"))
        cells = d["cells"]
        L += ["## Larger sets", "", "### Integrity, 200 scenarios (150 records, 5 attacked)", "",
              "Pairs never separated on the 60-scenario development set, tested again (Wilcoxon signed-rank on "
              "false-reject rate in the 30-year window; scenarios where the two differ / p):", ""]
        for a, b in (("ers_rfc4998", "s3t_resign_timed"), ("ers_rfc4998", "lta_per_record"),
                     ("lta_per_record", "s3t_resign_timed")):
            n, p = _paired(cells, lambda c: c["metrics"]["frr_w30"], a, b)
            s = _int_summary([c for c in cells if c["scheme"] in (a, b)])
            L.append(f"* `{a}` vs `{b}`: mean frr {s[a][1]:.3f} vs {s[b][1]:.3f}; differ in {n} of 200; p = {p:.3g}")
        fa = _int_summary(cells)
        L.append(f"* False-accept share of the three time-bound schemes: "
                 + ", ".join(f"`{x}` {fa[x][0]:.3f}" for x in tb) + " (no false accept in 200 scenarios unless shown).")
        L.append("")
    for pack in ("ledger-jp", "llm-ops", "medical-jp"):
        p500, pf = R + f"scale_conf_{pack}_500.json", R + f"scale_conf_{pack}_pqfirst.json"
        if not os.path.exists(p500):
            continue
        L += [f"### Confidentiality `{pack}`: 500 random scenarios, and 150 where ML-KEM breaks first", ""]
        for label, path in (("500 random", p500), ("150 ML-KEM-first", pf)):
            cells = json.load(open(path))["cells"]
            n, p = _paired(cells, lambda c: c["metrics"]["exposed_share"], "c2_mlkem", "c3_xwing_combiner",
                           item=lambda c: c["scenario"])
            s = _conf_summary(cells)
            L.append(f"* {label}: exposed share ML-KEM alone {s['c2_mlkem'][0]:.3f}, X-Wing combiner "
                     f"{s['c3_xwing_combiner'][0]:.3f}; differ in {n} scenarios; Wilcoxon p = {p:.3g}")
        L.append("")
    open("docs/legacy/SENSITIVITY.md", "w").write("\n".join(L))
    print("wrote SENSITIVITY.md")


if __name__ == "__main__":
    {"priors": do_priors, "scale": do_scale, "report": report}[sys.argv[1]]()
