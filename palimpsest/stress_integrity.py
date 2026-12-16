"""Stress sets for the integrity track (0.8.0): no prior on when a signature algorithm or hash breaks.

Same design as `palimpsest.stress` (confidentiality): every break year on a grid (as ImageNet-C runs every
severity), named supervisory scenarios (as the Federal Reserve's stress tests, which are not forecasts), and a
threshold headline. Three break families: a quantum computer breaks ECDSA P-256 ("quantum"); ECDSA breaks and,
ten years later, a cryptanalytic flaw breaks ML-DSA-65 ("quantum+pq-flaw"); collisions for SHA-256 ("hash").
Each is crossed with three warning leads, two renewal capacities and two timestamp-authority lags: 540 scenarios.
The verifier knows the true break year (verifier_margin 0); the older sets vary that.

* **Safe from (forgery)**: the earliest break year from which no forged or rewritten record is accepted within 30
  years in any condition of the grid. Accepting a forgery is the failure that matters most here.
* **Genuine records kept**: 1 - false-reject rate at 30 years, mean and worst over the grid; a scheme that
  rejects everything is safe and useless, and this shows it.
* **Pre-break errors**: must be 0 everywhere.

    python -m palimpsest.stress_integrity [--jobs 2]      # results/stress_integrity.json, STRESS_INTEGRITY.md
"""
from . import core
import argparse
import json
import multiprocessing as mp
import os
from collections import defaultdict

from . import __version__
from .algs import ECDSA, MLDSA
from .model import H1, Scenario
from .runner import run_cell
from .schemes import SCHEMES
from .core import factor_importance, threshold

STRESS_VERSION = "1"
YEAR0 = 2026
Z_GRID = tuple(range(2, 31, 2))
LEADS = (5, 0, -3)
CAPACITIES = (30, 300)          # renewals per year for 150 records: 5 years or half a year of work
TSA_LAGS = (0, 4)               # the timestamp authority adopts the new algorithm with the operator, or 4 years later
FAMILIES = ("quantum", "quantum+pq-flaw", "hash")
N_RECORDS, K_ATTACKED = 150, 5
FACTORS = ("family", "z", "lead", "capacity", "tsa_lag")


def _breaks(family, z):
    if family == "quantum":
        return {ECDSA: z}, {}
    if family == "quantum+pq-flaw":
        return {ECDSA: z, MLDSA: z + 10}, {}
    return {}, {H1: z}


def grid():
    out = []
    for fam in FAMILIES:
        for z in Z_GRID:
            for lead in LEADS:
                for cap in CAPACITIES:
                    for lag in TSA_LAGS:
                        b, h = _breaks(fam, z)
                        out.append(Scenario(f"i-{fam}-z{z:02d}-l{lead:+d}-c{cap}-t{lag}", b, hash_breaks=h,
                                            advisory_lead=lead, capacity_per_year=cap, tsa_lag=lag))
    return out


def supervisory():
    S = lambda name, b, h, lead, **kw: Scenario(f"isup-{name}", b, hash_breaks=h, advisory_lead=lead, **kw)
    return [
        S("baseline", {ECDSA: 15}, {}, 3, capacity_per_year=100),                  # 2041 (pessimistic GRI median)
        S("adverse", {ECDSA: 10}, {}, 0, capacity_per_year=100),                   # 2036 (optimistic GRI median)
        S("severely-adverse", {ECDSA: 6, MLDSA: 16}, {H1: 12}, -2, capacity_per_year=30, tsa_lag=4),
        S("exploratory-pq-flaw", {ECDSA: 10, MLDSA: 14}, {}, 0, capacity_per_year=100),
    ]


SUPERVISORY_NOTES = {
    "isup-baseline": "ECDSA broken in 2041 (median of the pessimistic GRI fit), announced 3 years ahead.",
    "isup-adverse": "ECDSA broken in 2036 (median of the optimistic GRI fit), announced when it happens.",
    "isup-severely-adverse": "ECDSA broken in 2032 and learned 2 years late; SHA-256 collisions from 2038; ML-DSA-65 broken in 2042; renewal capacity 30 per year; the timestamp authority lags 4 years.",
    "isup-exploratory-pq-flaw": "ECDSA broken in 2036, then a cryptanalytic flaw breaks ML-DSA-65 in 2040.",
}


def _fa(m):
    return 1 if (m.get("unsafe_w30") or 0) > 0 or (m.get("pre_far") or 0) > 0 else 0


def run(schemes, jobs=2):
    scs = grid() + supervisory()
    jobs_ = [(sc, s, sc.event_years()[:1], N_RECORDS, K_ATTACKED, 1) for sc in scs for s in schemes]
    with mp.Pool(jobs) as pool:
        cells = pool.map(run_cell, jobs_, chunksize=4)
    for c in cells:
        c.pop("runs", None)
    return {"version": __version__, "stress_version": STRESS_VERSION, "track": "integrity", "year0": YEAR0,
            "grid": {"z": Z_GRID, "leads": LEADS, "capacities": CAPACITIES, "tsa_lags": TSA_LAGS,
                     "families": FAMILIES}, "n": N_RECORDS, "k": K_ATTACKED,
            "scenarios": [s.name for s in scs], "cells": cells}


def _parse(name):
    body = name[2:]
    fam = next(f for f in sorted(FAMILIES, key=len, reverse=True) if body.startswith(f + "-z"))
    z = int(body[len(fam) + 2:len(fam) + 4])
    return fam, z


def summarize(run_data):
    fa = defaultdict(lambda: defaultdict(list))
    kept = defaultdict(lambda: defaultdict(list))
    by_lead = defaultdict(lambda: defaultdict(list))
    rows = defaultdict(list)
    sup = defaultdict(dict)
    pre = defaultdict(float)
    ops = defaultdict(list)
    for c in run_data["cells"]:
        s, m = c["scheme"], c["metrics"]
        pre[s] = max(pre[s], m["pre_far"] or 0, m["pre_frr"] or 0)
        ops[s].append(m["ops_per_record"])
        if c["scenario"].startswith("isup-"):
            sup[s][c["scenario"]] = {"forgery_accepted": _fa(m), "genuine_kept": 1 - m["frr_w30"]}
            continue
        fam, z = _parse(c["scenario"])
        fa[s][(fam, z)].append(_fa(m))
        kept[s][(fam, z)].append(1 - m["frr_w30"])
        by_lead[s][c["advisory_lead"]].append(1 - m["frr_w30"])
        rows[s].append({"family": fam, "z": z, "lead": c["advisory_lead"], "capacity": c.get("capacity"),
                        "tsa_lag": c.get("tsa_lag"), "forgery": _fa(m), "kept": 1 - m["frr_w30"]})
    out = {}
    for s in fa:
        r = {"safe_from": {}, "forgery_rate": {}, "kept_mean": {}, "kept_worst": {}, "curve_forgery": {}}
        for fam in FAMILIES:
            r["curve_forgery"][fam] = {z: sum(fa[s][(fam, z)]) / len(fa[s][(fam, z)]) for z in Z_GRID}
            r["safe_from"][fam] = threshold({z: max(fa[s][(fam, z)]) for z in Z_GRID}, Z_GRID)
            allfa = [v for z in Z_GRID for v in fa[s][(fam, z)]]
            allk = [v for z in Z_GRID for v in kept[s][(fam, z)]]
            r["forgery_rate"][fam] = sum(allfa) / len(allfa)
            r["kept_mean"][fam] = sum(allk) / len(allk)
            r["kept_worst"][fam] = min(allk)
        r["kept_by_lead"] = {l: sum(v) / len(v) for l, v in sorted(by_lead[s].items(), reverse=True)}
        if all(q["capacity"] is not None for q in rows[s]):
            r["factor_importance"] = {y: factor_importance(rows[s], FACTORS, key=y) for y in ("forgery", "kept")}
        r["supervisory"] = sup[s]
        r["pre_break_errors"] = pre[s]
        r["ops_per_record_mean"] = sum(ops[s]) / len(ops[s])
        out[s] = r
    return out


def year(z):
    return "none in the grid" if z is None else ("any (from 2028)" if z == Z_GRID[0] else str(YEAR0 + z))


from .stress import QUALIFIER


LEVEL_WARNING = (
    "**The factor shares below are a property of these factor levels, not of archives (Phase D).** An "
    "independent model in `palimpsest/integrity_oracle.py` shows that at 150 records capacity (30 or 300 "
    "a year) changes the outcome in only two of the six (lead, lag) cells: lead 5 with lag 4, and lead 5 "
    "with lag 0 for the two earliest break years. At a lead of zero or less it never does. On levels where "
    "capacity can bind, its variance share overtakes the warning lead's and the ranking reverses. See "
    "`docs/INTEGRITY_AUDIT.md` and `docs/FACTOR_SENSITIVITY.md`.")


def write_md(summ, path="STRESS_INTEGRITY.md"):
    L = ["# Integrity track: stress-test results (no break-year prior)", "",
         f"Palimpsest {__version__}, integrity stress sets version {STRESS_VERSION}. Generated by "
         "`python -m palimpsest.stress_integrity`.", "",
         "Every break year from 2028 to 2056 (every second year) for three families (a quantum computer breaks "
         "ECDSA; ECDSA breaks and ML-DSA-65 ten years later; SHA-256 collisions), three warning leads (5 years "
         "ahead, at the break, 3 years late), two renewal capacities (30 and 300 per year for 150 records) and two "
         "timestamp-authority lags (0 and 4 years): 540 scenarios, plus four named supervisory scenarios. "
         f"{K_ATTACKED} records are attacked at the first break; the verifier knows the true break year.", "",
         "* **Safe from**: the earliest break year from which no forgery is accepted within 30 years in any condition.",
         "", QUALIFIER, "", LEVEL_WARNING, "",
         "* **Forgery rate**: share of grid scenarios in which a forgery is accepted.",
         "* **Genuine kept**: 1 - false-reject rate at 30 years (mean / worst over the grid).",
         "* **Supervisory**: F = a forgery is accepted, then the share of genuine records kept.", "",
         "| entry | safe from: quantum / +pq-flaw / hash | forgery rate q / p / h | genuine kept, mean q / p / h | "
         "genuine kept, worst q / p / h | baseline | adverse | sev. adverse | ML-DSA flaw | pre-break errors | "
         "signing ops / record |", "|" + " --- |" * 11]
    order = sorted(summ, key=lambda s: (summ[s]["pre_break_errors"], sum(summ[s]["forgery_rate"].values()),
                                         -sum(summ[s]["kept_mean"].values()), s))
    for s in order:
        r = summ[s]
        sp = lambda k: ("F " if r["supervisory"][k]["forgery_accepted"] else "") + f"{r['supervisory'][k]['genuine_kept']:.2f}"
        L.append(f"| `{s}` | " + " / ".join(year(r["safe_from"][f]) for f in FAMILIES) + " | "
                 + " / ".join(f"{r['forgery_rate'][f]:.2f}" for f in FAMILIES) + " | "
                 + " / ".join(f"{r['kept_mean'][f]:.2f}" for f in FAMILIES) + " | "
                 + " / ".join(f"{r['kept_worst'][f]:.2f}" for f in FAMILIES) + " | "
                 + " | ".join(sp(k) for k in ("isup-baseline", "isup-adverse", "isup-severely-adverse",
                                              "isup-exploratory-pq-flaw"))
                 + f" | {r['pre_break_errors']:.2f} | {r['ops_per_record_mean']:.2f} |")
    L += ["", "Genuine records kept (mean over the grid) by how early the operator learns of the break. Schemes that "
          "never accept a forgery keep genuine records only when warned in time: a break learned at or after it "
          "leaves the records signed with the broken algorithm unverifiable (WEAKNESSES.md W4).", "",
          "| entry | " + " | ".join(f"warned {l} years ahead" if l > 0 else ("learned at the break" if l == 0 else f"learned {-l} years late") for l in LEADS) + " |",
          "| --- |" + " --- |" * len(LEADS)]
    for s in order:
        L.append(f"| `{s}` | " + " | ".join(f"{summ[s]['kept_by_lead'][l]:.2f}" for l in LEADS) + " |")
    if all("factor_importance" in summ[s] for s in order):
        L += ["", "**What decides the outcome** (share of the variance explained by each factor alone, first-order "
              "Sobol index on the full grid; genuine records kept, then forgery accepted where it varies):", "",
              "| entry | outcome | " + " | ".join(FACTORS) + " |", "|" + " --- |" * (len(FACTORS) + 2)]
        for s in order:
            for y in ("kept", "forgery"):
                fi = summ[s]["factor_importance"][y]
                if any(v > 0 for v in fi.values()):
                    L.append(f"| `{s}` | {'genuine kept' if y == 'kept' else 'forgery accepted'} | "
                             + " | ".join(f"{fi[f]:.0%}" for f in FACTORS) + " |")
    L += ["", "Share of grid scenarios with an accepted forgery, by break year (quantum family):", "",
          "| entry | " + " | ".join(str(YEAR0 + z) for z in Z_GRID) + " |", "| --- |" + " --- |" * len(Z_GRID)]
    for s in order:
        L.append(f"| `{s}` | " + " | ".join(f"{summ[s]['curve_forgery']['quantum'][z]:.2f}" for z in Z_GRID) + " |")
    L += ["", "## Supervisory scenarios", ""] + [f"* `{k}`: {v}" for k, v in SUPERVISORY_NOTES.items()] + [""]
    L.append(core.provenance_block("python -m palimpsest.stress_integrity", ['palimpsest.stress_integrity', 'palimpsest.core'],
              {"z_grid": Z_GRID, "leads": LEADS, "capacities": CAPACITIES, "tsa_lags": TSA_LAGS,
              "families": FAMILIES, "n_records": N_RECORDS, "k_attacked": K_ATTACKED}))
    open(path, "w").write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--schemes", default="all")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", default="results/stress_integrity.json")
    ap.add_argument("--md", default="STRESS_INTEGRITY.md")
    ap.add_argument("--from-results", action="store_true")
    ap.add_argument("--quick", action="store_true",
                    help="a coarser grid and fewer records: minutes instead of tens of minutes. For a first "
                         "look only; published numbers use the full grid.")
    a = ap.parse_args(argv)
    if a.quick:
        global Z_GRID, CAPACITIES, TSA_LAGS, N_RECORDS, K_ATTACKED
        Z_GRID, CAPACITIES, TSA_LAGS = Z_GRID[::3], CAPACITIES[:1], TSA_LAGS[:1]
        N_RECORDS, K_ATTACKED = 40, 2
    if a.from_results:
        d = json.load(open(a.out))
    else:
        schemes = list(SCHEMES) if a.schemes == "all" else a.schemes.split(",")
        d = run(schemes, a.jobs)
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(d, open(a.out, "w"), default=str)
    summ = summarize(d)
    json.dump(summ, open(a.out.replace(".json", "_summary.json"), "w"), indent=1, default=str)
    write_md(summ, a.md)
    print("cells", len(d["cells"]))


if __name__ == "__main__":
    main()
