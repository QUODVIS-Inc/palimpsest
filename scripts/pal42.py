#!/usr/bin/env python3
"""PAL-42 (exploratory): what reordering is worth under four evidence-commitment structures. Writes results/pal42.json."""
import numpy as np

import regime as R

LAMBDAS = (.75, 1., 1.5, 2., 4.)
STRUCTURES = ("G1", "G3:100", "G3:1000", "G3:10000", "G4")


def skip_counterexample():
    """Two objects, one commit unit for the whole archive, retention ends enforced during the pass."""
    t, expiry, z = np.array([10., 1.]), np.array([100., 5.]), 10.5
    rows = []
    for order in ([0, 1], [1, 0]):
        c = R.gantt_skip(np.array(order), t, expiry)
        commit = float(c[np.isfinite(c)].max())
        rows.append({"order": order, "commit_time": commit, "long_retained_object_protected": bool(commit < z)})
    return {"processing_time": t.tolist(), "retention_end": expiry.tolist(), "break_time": z, "runs": rows}


def run():
    size, project = R.load()
    n = len(size)
    one = np.ones(n)
    lef, sm = R.lef_order(n), R.smallest(size)
    rand_key = np.random.default_rng(42).permutation(n).astype(float)
    proj_random = np.random.default_rng(43).permutation(project.max() + 1).astype(float)
    out = {"population": "41,000 observed files", "projects": int(project.max() + 1), "retention": "non-binding",
           "skip_counterexample": skip_counterexample(), "cells": [], "latency": []}
    for name in ("host", "high-latency"):
        a, b = R.profiles()[name]
        t = a + b * size
        total = np.bincount(project, weights=t)
        files = np.bincount(project)
        for lam in LAMBDAS:
            w = float(t.sum() / lam)
            u = lambda o, s, tau=0.: R.utility(R.commit_times(o, t, s, tau, project), one, w)  # noqa: E731
            for s in STRUCTURES:
                x, y = u(lef, s), u(sm, s)
                out["cells"].append({"profile": name, "lambda": lam, "structure": s, "u1_lef": x, "u1_smallest": y,
                                     "gain_points": 100 * (y - x)})
            g2 = {"between random, within random": u(R.contiguous(project, proj_random, rand_key), "G2"),
                  "between random, within smallest": u(R.contiguous(project, proj_random, size), "G2"),
                  "between shortest-unit, within random": u(R.contiguous(project, total, rand_key), "G2"),
                  "between shortest-unit, within smallest": u(R.contiguous(project, total, size), "G2"),
                  "between time-per-file, within random": u(R.contiguous(project, total / files, rand_key), "G2")}
            out["cells"].append({"profile": name, "lambda": lam, "structure": "G2", "u1": g2})
            for frac in (.001, .01):
                for s in ("G3:100", "G3:1000", "G3:10000"):
                    x, y = u(lef, s, frac * w), u(sm, s, frac * w)
                    out["latency"].append({"profile": name, "lambda": lam, "structure": s, "tau_over_W": frac,
                                           "u1_lef": x, "u1_smallest": y, "gain_points": 100 * (y - x)})
    return out


if __name__ == "__main__":
    out = run()
    R.save("pal42", out)
    print(out["skip_counterexample"])
    for c in out["cells"]:
        if c["structure"] == "G2":
            print(f"{c['profile']:>12} {c['lambda']:>4} G2 " + " | ".join(f"{100*v:6.2f}" for v in c["u1"].values()))
        else:
            print(f"{c['profile']:>12} {c['lambda']:>4} {c['structure']:>8} LEF {100*c['u1_lef']:6.2f}  small {100*c['u1_smallest']:6.2f}  gain {c['gain_points']:6.2f}")
    for c in out["latency"]:
        if c["lambda"] == 2: print(c)
