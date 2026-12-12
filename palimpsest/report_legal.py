"""Tables for the policy-date set: python -m palimpsest.report_legal results/v0_3_legal.json RESULTS_LEGAL.md"""
import sys
import json
from collections import defaultdict

from .legal import PROFILES, BREAK_CALENDAR_YEARS, JURISDICTIONS, NOT_MAPPED
from .report import boot_ci, wilson

ORDER = ["s0_strict", "s3_naive_resign", "s3t_resign_timed", "lta_per_record", "ers_rfc4998"]


def parse(name):
    pid, b, l = name.split("|")
    return pid, int(b[5:]), int(l[4:])


def build(cells):
    by = defaultdict(list)
    for c in cells:
        pid, b, l = parse(c["scenario"])
        by[(pid, c["scheme"], l)].append((b, c["metrics"]))
    leads = sorted({k[2] for k in by})
    L = ["# Results with policy dates (0.3.2)", "",
         "Year 0 is 2026. The verifier rejects ECDSA from the calendar year given by each policy profile, whatever the real break year; "
         "the operator moves to ML-DSA one year before that date. The real break year runs over " + ", ".join(map(str, BREAK_CALENDAR_YEARS)) +
         f" ({len(BREAK_CALENDAR_YEARS)} values, an author's grid, not a forecast). All numbers describe the model.", "",
         "Policy profiles and where the dates come from:", ""]
    for pid, d, src in PROFILES:
        L.append(f"* `{pid}` ({'rejects ECDSA from ' + str(d) if d else 'deprecates in the year of the break'}): {src}")
    L += ["", "Published milestones and the profile each was mapped to (\"by end of X\" means rejection from X+1; \"by X\" or \"about X\" means from X):", "",
          "| jurisdiction | published milestone | profile |", "| --- | --- | --- |"]
    for j, m, pid in JURISDICTIONS:
        L.append(f"| {j} | {m} | `{pid}` |")
    L += ["", "Looked at and not mapped to a verifier date: " + "; ".join(NOT_MAPPED) + ". See the README for why.", ""]
    for lead in leads:
        L += [f"## Advisory lead {lead:+d}", "",
              "| policy | scheme | scenarios with a false accept | genuine claims rejected before the break (mean) | genuine claims rejected in the 30 years after the break (mean) |",
              "| --- | --- | --- | --- | --- |"]
        for pid, d, _ in PROFILES:
            for sch in ORDER:
                ms = [m for _, m in by[(pid, sch, lead)]]
                n = len(ms)
                fa = sum(1 for m in ms if m["unsafe_w30"] > 0 or m["pre_far"] > 0)
                _, lo, hi = wilson(fa, n)
                pre = sum(m["pre_frr"] for m in ms) / n
                post = sum(m["frr_w30"] for m in ms) / n
                L.append(f"| {pid} | {sch} | {fa}/{n} [{lo:.2f}, {hi:.2f}] | {pre:.2f} | {post:.2f} |")
        L.append("")
    L += ["## By how the policy date sits against the break", "",
          "Scenarios of all four dated profiles, split by whether the policy date is earlier than the real break year (verifier early) or not (verifier late).", "",
          "| scheme | lead | verifier early: false accepts | verifier early: rejected before break | verifier late or equal: false accepts | verifier late or equal: rejected after break |",
          "| --- | --- | --- | --- | --- | --- |"]
    for sch in ORDER:
        for lead in leads:
            early, late = [], []
            for pid, d, _ in PROFILES:
                if d is None:
                    continue
                for b, m in by[(pid, sch, lead)]:
                    (early if d < b else late).append(m)
            def cell(ms, key):
                if not ms:
                    return "-"
                if key == "fa":
                    k = sum(1 for m in ms if m["unsafe_w30"] > 0 or m["pre_far"] > 0)
                    _, lo, hi = wilson(k, len(ms))
                    return f"{k}/{len(ms)} [{lo:.2f}, {hi:.2f}]"
                return f"{sum(m[key] for m in ms) / len(ms):.2f}"
            L.append(f"| {sch} | {lead:+d} | {cell(early, 'fa')} | {cell(early, 'pre_frr')} | {cell(late, 'fa')} | {cell(late, 'frr_w30')} |")
    return L


def main():
    d = json.load(open(sys.argv[1]))
    open(sys.argv[2], "w").write("\n".join(build(d["cells"])) + "\n")


if __name__ == "__main__":
    main()
