"""Rank schemes from one or more run files and write LEADERBOARD.md.

    python -m palimpsest.leaderboard results/v0_2_dev.json results/sub_a.json -o LEADERBOARD.md

All files must come from the same scenario set (same --set, --n-scenarios, --n, --k, --seed); the tool
refuses to mix them. Order: schemes that failed or crashed in any scenario go last; the rest are sorted by
the share of scenarios with a false accept (before the first break, or in the 30 years after it), then by
mean false-reject rate in the 30-year window, then by signing operations per record."""
import argparse
import json
from collections import defaultdict

from .report import boot_ci, wilson

ARGS_KEYS = ("set", "n", "k", "seed", "n_scenarios", "attack", "capacity", "leads", "heldout_seed")


def load_cells(paths):
    cells, sig = [], None
    for p in paths:
        d = json.load(open(p))
        a = {k: d["args"].get(k) for k in ARGS_KEYS if k != "heldout_seed"}
        if sig is None:
            sig = a
        elif a != sig:
            raise SystemExit(f"{p}: run settings differ from the first file ({a} vs {sig}); results are not comparable")
        cells += d["cells"]
    seen, uniq = set(), []
    for c in cells:          # the same reference scheme in two files counts once
        key = (c["scenario"], c["advisory_lead"], c["scheme"])
        if key not in seen:
            seen.add(key)
            uniq.append(c)
    return uniq, sig


def rank(cells):
    by = defaultdict(list)
    for c in cells:
        by[c["scheme"]].append(c)
    scen = {name: {(c["scenario"], c["advisory_lead"]) for c in cs} for name, cs in by.items()}
    ref = max(scen.values(), key=len)
    rows = []
    for name, cs in by.items():
        bad = [c for c in cs if c.get("metrics") is None]
        missing = len(ref - scen[name])
        ok = [c for c in cs if c.get("metrics") is not None]
        r = {"scheme": name, "n": len(cs), "failed": len(bad) + missing, "error": (bad[0]["error"] if bad else "")}
        if ok:
            fa = [1 if (c["metrics"]["unsafe_w30"] > 0 or c["metrics"]["pre_far"] > 0) else 0 for c in ok]
            r["fa"] = wilson(sum(fa), len(fa))
            r["frr30"] = boot_ci([c["metrics"]["frr_w30"] for c in ok])
            r["pre"] = sum(c["metrics"]["pre_frr"] for c in ok) / len(ok)
            r["ops"] = sum(c["metrics"]["ops_per_record"] for c in ok) / len(ok)
            r["bytes"] = sum(c["metrics"]["evidence_bytes_final"] for c in ok) / len(ok)
        rows.append(r)
    rows.sort(key=lambda r: (r["failed"] > 0, r.get("fa", (1,))[0], r.get("frr30", (1,))[0], r.get("ops", 1e9)))
    return rows


def render(rows, sig):
    L = ["# Leaderboard", "",
         f"Settings: {json.dumps(sig, sort_keys=True)}", "",
         "Sorted by P(false accept), then mean false-reject rate in the 30-year window, then signing operations per record. "
         "A scheme that crashed, timed out or did not run every scenario is listed last and not ranked. Intervals are 95% "
         "(Wilson for the share, bootstrap over scenarios for the mean). A tie in P(false accept) is not a difference when the intervals overlap.", "",
         "| rank | scheme | P(false accept) | frr, 30 y | frr before break | signing ops per record | evidence bytes | failed cells |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    i = 0
    for r in rows:
        if r["failed"]:
            L.append(f"| - | {r['scheme']} | - | - | - | - | - | {r['failed']} of {r['n']} |")
            continue
        i += 1
        p, lo, hi = r["fa"]
        m, a, b = r["frr30"]
        L.append(f"| {i} | {r['scheme']} | {p:.2f} [{lo:.2f}, {hi:.2f}] | {m:.2f} [{a:.2f}, {b:.2f}] | {r['pre']:.3f} | "
                 f"{r['ops']:.2f} | {r['bytes']:,.0f} | 0 |")
    errs = [r for r in rows if r["error"]]
    if errs:
        L += ["", "First error per failed scheme:", ""]
        L += [f"- {r['scheme']}: {r['error'].splitlines()[0][:200]}" for r in errs]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("-o", "--out", default="docs/legacy/LEADERBOARD.md")
    a = ap.parse_args(argv)
    cells, sig = load_cells(a.runs)
    open(a.out, "w").write(render(rank(cells), sig))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
