#!/usr/bin/env python3
"""PAL-35: paired, archive-level robustness and tail audit of the saved PAL-31 run. Writes results/pal35.json.

    python scripts/pal35.py

The 400 archives are regenerated from the PAL-31 seed and the regenerated PAL-31 summary is required to equal
results/pal31.json before anything is computed. One number per archive (its mean over that archive's test break times)
enters every statistic; break times are never treated as independent units.

Direction: for a comparison "A vs B", loss = U(A) - U(B), the continuity lost by using B instead of A.
"""
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal31  # noqa: E402
from check_results import differences  # noqa: E402

COMPARISONS = (("matched", "cost-aware"), ("matched", "smallest-live-first"), ("cost-aware", "smallest-live-first"),
               ("cost-aware", "latest-expiration-first"), ("smallest-live-first", "latest-expiration-first"))
RESAMPLES, BOOT_SEED, TIE = 10_000, 35, 1e-9


def paired_table():
    rng = np.random.default_rng(pal31.SEED)
    archives = [pal31.archive(rng) for _ in range(pal31.ARCHIVES)]
    res = [pal31.study(a) for a in archives]
    table = {}
    for m in pal31.MODELS:
        t = {o: np.array([r["test_u"][m][i] for r in res]) for i, o in enumerate(pal31.ORDERS)}
        t["matched"] = np.array([r["test_u"][m][r["choice"][m]] for r in res])
        t["offline-reference"] = np.array([r["offline"][m] for r in res])
        table[m] = t
    strata = [{"sigma": a["sigma"], "correlation": a["correlation"], "lambda": a["lambda"]} for a in archives]
    return table, strata


def summary(loss, rng):
    n = len(loss)
    idx = rng.integers(0, n, (RESAMPLES, n))
    lo, hi = np.percentile(loss[idx].mean(axis=1), [2.5, 97.5])
    worst = np.sort(loss)[-math.ceil(0.05 * n):]
    p = lambda x: 100 * float(x)  # noqa: E731
    return {"archives": n, "mean_points": p(loss.mean()), "median_points": p(np.median(loss)),
            "ci95_mean_points": [p(lo), p(hi)],
            "p90_points": p(np.percentile(loss, 90)), "p95_points": p(np.percentile(loss, 95)),
            "p99_points": p(np.percentile(loss, 99)), "max_points": p(loss.max()), "min_points": p(loss.min()),
            "cvar_worst_5pct_points": p(worst.mean()),
            "share_loss_over_1": float((loss > .01).mean()), "share_loss_over_5": float((loss > .05).mean()),
            "share_loss_over_10": float((loss > .10).mean()),
            "B_wins": int((loss < -TIE).sum()), "ties": int((np.abs(loss) <= TIE).sum()), "B_loses": int((loss > TIE).sum())}


def main():
    saved = json.loads((ROOT / "results" / "pal31.json").read_text())
    drift = differences(saved, json.loads(json.dumps(pal31.run())))
    if drift:
        sys.exit("regenerated PAL-31 differs from results/pal31.json:\n" + "\n".join(drift[:10]))
    table, strata = paired_table()
    rng = np.random.default_rng(BOOT_SEED)
    out = {"source": "results/pal31.json, regenerated and verified equal", "loss_definition": "U(A) - U(B)",
           "resamples": RESAMPLES, "bootstrap_seed": BOOT_SEED, "bootstrap_unit": "archive", "comparisons": [],
           "paired_outcomes": {"strata": strata,
                               "utility": {m: {k: [round(float(x), 10) for x in v] for k, v in t.items()}
                                           for m, t in table.items()}}}
    live = np.array([s["lambda"] != 0.5 for s in strata])   # at lambda 0.5 every order finishes before every break
    out["non_saturated"] = {"rule": "lambda != 0.5", "note": "added as a second view; the 400-archive rows are primary",
                            "comparisons": [{"evaluation": m, "A": a, "B": b, **summary((table[m][a] - table[m][b])[live], rng)}
                                            for m in pal31.MODELS for a, b in COMPARISONS]}
    for m in pal31.MODELS:
        for a, b in COMPARISONS:
            row = {"evaluation": m, "A": a, "B": b, **summary(table[m][a] - table[m][b], rng)}
            out["comparisons"].append(row)
            print(f"{m:6} {a:>19} vs {b:<23} mean {row['mean_points']:6.2f} [{row['ci95_mean_points'][0]:6.2f},{row['ci95_mean_points'][1]:6.2f}] "
                  f"med {row['median_points']:5.2f} p90 {row['p90_points']:6.2f} p95 {row['p95_points']:6.2f} p99 {row['p99_points']:6.2f} "
                  f"max {row['max_points']:6.2f} cvar {row['cvar_worst_5pct_points']:6.2f} >1 {row['share_loss_over_1']:.3f} >5 {row['share_loss_over_5']:.3f} "
                  f">10 {row['share_loss_over_10']:.3f} W/T/L {row['B_wins']}/{row['ties']}/{row['B_loses']}")
    (ROOT / "results" / "pal35.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
