"""Tables for the 0.3 realistic-conditions sets: python -m palimpsest.report3 results/v0_3_named.json results/v0_3_dev.json RESULTS_V3.md"""
import json
import sys
from collections import defaultdict

from . import scenarios as sg
from .report import boot_ci, wilson

ORDER = ["s0_strict", "s3_naive_resign", "s3t_resign_timed", "lta_per_record", "ers_rfc4998"]
LEADS = [-3, 0, 2, 10]


def named_tables(cells):
    L = ["## Named scenarios (0.3)", "",
         "Each cell: share of years in the 30-year window with a false accept / mean share of genuine claims rejected in that window. "
         "`pre` rows are not shown; see the run file for `pre_frr`.", ""]
    names = []
    for c in cells:
        if c["scenario"] not in names:
            names.append(c["scenario"])
    for sn in names:
        L += [f"### {sn}", "", "| scheme | " + " | ".join(f"lead {l:+d}" for l in LEADS) + " |", "| --- |" + " --- |" * len(LEADS)]
        for sch in ORDER:
            row = []
            for l in LEADS:
                m = next(c["metrics"] for c in cells if c["scenario"] == sn and c["scheme"] == sch and c["advisory_lead"] == l)
                row.append(f"{m['unsafe_w30']:.2f} / {m['frr_w30']:.2f}")
            L.append(f"| {sch} | " + " | ".join(row) + " |")
        L.append("")
    return L


def dev_breakdown(cells):
    sc = {s.name: s for s in sg.generate_v3(sg.DEV3_SEED, 60)}
    groups = {
        "verifier policy later than the true break (margin < 0)": lambda s: s.verifier_margin < 0,
        "verifier policy on time or early (margin >= 0)": lambda s: s.verifier_margin >= 0,
    }
    L = ["## Development set (0.3): where false accepts come from", "",
         "| group | scheme | scenarios | with a false accept (Wilson 95%) |", "| --- | --- | --- | --- |"]
    for gname, f in groups.items():
        for sch in ORDER:
            cs = [c for c in cells if c["scheme"] == sch and f(sc[c["scenario"]])]
            k = sum(1 for c in cs if c["metrics"]["unsafe_w30"] > 0 or c["metrics"]["pre_far"] > 0)
            p, lo, hi = wilson(k, len(cs))
            L.append(f"| {gname} | {sch} | {len(cs)} | {k} ({p:.2f} [{lo:.2f}, {hi:.2f}]) |")
    L += ["", "Genuine claims rejected in the 30-year window, scenarios with margin >= 0 only (mean, 95% bootstrap interval):", "",
          "| factor | " + " | ".join(ORDER[2:]) + " |", "| --- |" + " --- |" * 3]
    facets = {
        "TSA outage": lambda s: s.tsa_outage is not None, "no TSA outage": lambda s: s.tsa_outage is None,
        "capacity <= 10 (renewal takes 15+ years)": lambda s: s.capacity_per_year <= 10,
        "capacity >= 25": lambda s: s.capacity_per_year >= 25,
        "verifier early (margin > 0)": lambda s: s.verifier_margin > 0, "verifier exact (margin = 0)": lambda s: s.verifier_margin == 0,
    }
    for fname, f in facets.items():
        row = []
        for sch in ORDER[2:]:
            xs = [c["metrics"]["frr_w30"] for c in cells if c["scheme"] == sch and sc[c["scenario"]].verifier_margin >= 0 and f(sc[c["scenario"]])]
            m, lo, hi = boot_ci(xs) if xs else (float("nan"),) * 3
            row.append(f"{m:.2f} [{lo:.2f}, {hi:.2f}] (n={len(xs)})")
        L.append(f"| {fname} | " + " | ".join(row) + " |")
    L.append("")
    return L


def main(named, dev, out):
    n, d = json.load(open(named)), json.load(open(dev))
    L = ["# Results 0.3 (realistic conditions)", "",
         "Added in 0.3: TSA outage (no tokens for a span of years, no fallback TSA), verifier policy ahead of or behind the true break "
         "(`verifier_margin`), and renewal load (capacity 5 to 300 records per year for 150 records). All numbers are outcomes of the model; see README for limits.", ""]
    L += named_tables(n["cells"]) + dev_breakdown(d["cells"])
    open(out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
