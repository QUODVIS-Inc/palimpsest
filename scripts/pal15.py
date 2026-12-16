#!/usr/bin/env python3
"""PAL-15: what the ranking of warning lead against renewal capacity depends on.

Every number is an exact variance decomposition of a deterministic function over a fully enumerated product
grid with stated level weights. There is no sampling and so no confidence interval. The outcome is evidence
continuity from `integrity_oracle.evaluate` (replay, for the factorial and policy tables) and from
`analytic_exact` for the dense boundary grid, which equals the replay (Theorem I1; spot-checked here).

    python scripts/pal15.py   # results/pal15.json, docs/FACTOR_SENSITIVITY.md, figures/fig5_lead_capacity.{svg,pdf}
"""
import itertools as it
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from palimpsest.integrity_oracle import Archive, Break, analytic_exact, evaluate  # noqa: E402

NAMES = ("lead", "capacity", "tsa_lag", "break_year")
ZS = tuple(range(2, 31, 2))
OLD = {"lead": (-3, 0, 5), "capacity": (30, 300), "tsa_lag": (0, 4)}
NEW = {"lead": (1, 2, 3, 5, 8, 12), "capacity": (1, 3, 10, 30, 100, 300), "tsa_lag": (0, 1, 2, 4)}


def archive(lead, cap, lag, z):
    return Archive(n_records=150, create_years=(0, 1, 2), breaks=Break(signature={"ecdsa-p256": z}),
                   advisory_lead=lead, capacity_per_year=cap, tsa_lag=lag)


def tensor(levels, policy="on-warning", closed=False):
    f = (lambda a: analytic_exact(a, policy)) if closed else (lambda a: evaluate(a, policy)["evidence_continuity"])
    axes = [levels["lead"], levels["capacity"], levels["tsa_lag"], ZS]
    return np.array([f(archive(*p)) for p in it.product(*axes)]).reshape([len(a) for a in axes])


def decompose(y, weights=None):
    """First-order, total and pairwise shares under independent factors with the given level weights."""
    k = y.ndim
    w = [np.full(n, 1 / n) for n in y.shape] if weights is None else [np.asarray(v) / np.sum(v) for v in weights]
    joint = w[0]
    for v in w[1:]:
        joint = np.multiply.outer(joint, v)
    mu = (joint * y).sum()
    var = (joint * (y - mu) ** 2).sum()

    def explained(keep):
        drop = tuple(a for a in range(k) if a not in keep)
        pj = joint.sum(axis=drop)
        with np.errstate(invalid="ignore"):
            cond = np.where(pj > 0, (joint * y).sum(axis=drop) / np.where(pj > 0, pj, 1), 0)
        return (pj * (cond - mu) ** 2).sum()

    if var < 1e-15:
        return None
    v1 = [explained((i,)) for i in range(k)]
    out = {"mean": float(mu), "variance": float(var),
           "first": {NAMES[i]: float(v1[i] / var) for i in range(k)},
           "total": {NAMES[i]: float(1 - explained(tuple(j for j in range(k) if j != i)) / var) for i in range(k)},
           "pairwise": {f"{NAMES[i]}*{NAMES[j]}": float((explained((i, j)) - v1[i] - v1[j]) / var)
                        for i, j in it.combinations(range(k), 2)}}
    return out


def factorial():
    rows = []
    for combo in it.product(("old", "new"), repeat=3):
        lv = {n: (OLD if c == "old" else NEW)[n] for n, c in zip(NAMES[:3], combo)}
        y = tensor(lv)
        rows.append({"lead": combo[0], "capacity": combo[1], "tsa_lag": combo[2], "cells": int(y.size),
                     **decompose(y)})
    return rows


def weighting():
    y = tensor(NEW)
    ramp = np.array([2.0 ** i for i in range(6)])
    flat6 = np.ones(6)
    out = []
    for lname, lw in (("uniform", flat6), ("mostly short", ramp[::-1]), ("mostly long", ramp)):
        for cname, cw in (("uniform", flat6), ("mostly small", ramp[::-1]), ("mostly large", ramp)):
            d = decompose(y, [lw, cw, np.ones(4), np.ones(len(ZS))])
            out.append({"lead_weights": lname, "capacity_weights": cname, **d})
    return out


def policies():
    out = []
    for pol in ("on-warning", "periodic-5", "periodic-10", "deadline-5", "after-break", "no-renewal"):
        for name, lv in (("original", OLD), ("separating", NEW)):
            d = decompose(tensor(lv, pol))
            out.append({"policy": pol, "levels": name, "result": d})
    return out


LMAX = tuple(range(2, 31))
CMAX = tuple(np.unique(np.round(np.geomspace(3, 600, 29)).astype(int)).tolist())


def boundary():
    """S_capacity - S_lead over ranges: lead uniform on {1..Lmax}, capacity log-uniform on [1, Cmax] (16 points),
    lag uniform on {0..4}, break year uniform on {2,4,..,30}."""
    cache = {}
    diff = np.zeros((len(CMAX), len(LMAX)))
    for a, cmax in enumerate(CMAX):
        caps = np.round(np.geomspace(1, cmax, 16)).astype(int).tolist()
        for c in set(caps) - set(cache):
            cache[c] = tensor({"lead": tuple(range(1, max(LMAX) + 1)), "capacity": (c,),
                               "tsa_lag": (0, 1, 2, 3, 4)}, closed=True)[:, 0]
        full = np.stack([cache[c] for c in caps], axis=1)
        for b, lmax in enumerate(LMAX):
            d = decompose(full[:lmax])
            diff[a, b] = 0.0 if d is None else d["first"]["capacity"] - d["first"]["lead"]
    return diff


def spot_check():
    rng = np.random.default_rng(15)
    for _ in range(400):
        a = archive(int(rng.integers(1, 31)), int(rng.integers(1, 601)), int(rng.integers(0, 5)), int(rng.choice(ZS)))
        assert abs(analytic_exact(a, "on-warning") - evaluate(a, "on-warning")["evidence_continuity"]) < 1e-12


def figure(diff):
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["svg.hashsalt"] = "palimpsest"
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    lim = float(np.abs(diff).max())
    m = ax.pcolormesh(LMAX, CMAX, diff, cmap="RdBu_r", vmin=-lim, vmax=lim, shading="nearest")
    ax.contour(LMAX, CMAX, diff, levels=[0], colors="black", linewidths=1)
    ax.set_yscale("log")
    ax.set_xlabel("Longest warning lead in the population (years; uniform on 1..max)")
    ax.set_ylabel("Largest renewal capacity (records/year; log-uniform on 1..max)")
    ax.set_title("Which factor explains more variance in evidence continuity\n150 records; black line: equal first-order shares", fontsize=10)
    fig.colorbar(m, ax=ax, label="share(capacity) - share(lead)")
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "fig5_lead_capacity.svg", metadata={"Date": None})
    fig.savefig(ROOT / "figures" / "fig5_lead_capacity.pdf", metadata={"CreationDate": None})


def main():
    spot_check()
    f, w, p, diff = factorial(), weighting(), policies(), boundary()
    data = {"factorial": f, "weighting": w, "policies": p,
            "boundary": {"lead_max": LMAX, "capacity_max": CMAX, "share_capacity_minus_lead": diff.tolist()}}
    (ROOT / "results" / "pal15.json").write_text(json.dumps(data, indent=1) + "\n")
    figure(diff)
    L = ["# PAL-15: warning lead against renewal capacity", "",
         "Generated by `python scripts/pal15.py`; unrounded values are in `results/pal15.json`.", "",
         "Outcome: share of records with unbroken evidence, independent integrity model, 150 records created in years "
         "0-2, retention 30, break year uniform on 2, 4, ..., 30. Shares are exact decompositions over enumerated "
         "grids with independent factors. They describe the stated input distribution and nothing else.", "",
         "## 1. All eight combinations of old and new levels (on-warning)", "",
         f"Old: lead {OLD['lead']}, capacity {OLD['capacity']}, lag {OLD['tsa_lag']}. "
         f"New: lead {NEW['lead']}, capacity {NEW['capacity']}, lag {NEW['tsa_lag']}.", "",
         "| lead | capacity | lag | cells | S lead | S capacity | S lag | S break year | T lead | T capacity | lead*capacity | capacity > lead |",
         "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in f:
        s, t = r["first"], r["total"]
        L.append(f"| {r['lead']} | {r['capacity']} | {r['tsa_lag']} | {r['cells']} | {s['lead']:.4f} | {s['capacity']:.4f} | "
                 f"{s['tsa_lag']:.4f} | {s['break_year']:.4f} | {t['lead']:.4f} | {t['capacity']:.4f} | "
                 f"{r['pairwise']['lead*capacity']:.4f} | {'**yes**' if s['capacity'] > s['lead'] else 'no'} |")
    L += ["", "S is the first-order share, T the total share (main effect plus every interaction the factor is in), "
          "`lead*capacity` the pairwise interaction share.", "",
          "* The ranking reverses in exactly the two rows where **both** the lead levels and the capacity levels are new. "
          "Changing either alone does not reverse it, and the lag levels do not matter to whether it reverses.",
          "* Changing the lead levels alone moves a large share to TSA lag, because positive leads of 1-4 years are the "
          "ones a lag can consume.", "",
          "## 2. Same levels, different weights", "",
          "New levels throughout; only the probability of each level changes (geometric, ratio 2).", "",
          "| lead levels weighted | capacity levels weighted | S lead | S capacity | T lead | T capacity | capacity > lead |",
          "| --- | --- | ---: | ---: | ---: | ---: | --- |"]
    for r in w:
        s, t = r["first"], r["total"]
        L.append(f"| {r['lead_weights']} | {r['capacity_weights']} | {s['lead']:.4f} | {s['capacity']:.4f} | "
                 f"{t['lead']:.4f} | {t['capacity']:.4f} | {'**yes**' if s['capacity'] > s['lead'] else 'no'} |")
    n_yes = sum(r["first"]["capacity"] > r["first"]["lead"] for r in w)
    L += ["", f"Capacity ranks first in {n_yes} of {len(w)} weightings. A reweighting of fixed levels is enough to change the answer.", "",
          "## 3. Where the reversal happens over ranges", "",
          "![Lead against capacity](../figures/fig5_lead_capacity.svg)", "",
          "Lead uniform on 1..Lmax, capacity log-uniform on 1..Cmax (16 points), lag uniform on 0..4. "
          f"Capacity explains more than lead in {int((diff > 0).sum())} of {diff.size} (Lmax, Cmax) cells of the plotted grid; "
          "that count depends on the plotted window and is not itself a finding. The finding is the existence and shape of the boundary.", "",
          "## 4. Other renewal policies", "",
          "| policy | levels | mean kept | S lead | S capacity | S lag | S break year |",
          "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in p:
        d = r["result"]
        if d is None:
            L.append(f"| {r['policy']} | {r['levels']} | - | constant outcome | | | |")
        else:
            s = d["first"]
            L.append(f"| {r['policy']} | {r['levels']} | {d['mean']:.4f} | {s['lead']:.4f} | {s['capacity']:.4f} | {s['tsa_lag']:.4f} | {s['break_year']:.4f} |")
    L += ["", "In this model the authority can issue tokens under the new algorithm only from `break year - lead + lag`, "
          "so lead enters even the calendar-driven policies through TSA readiness. Their lead shares are partly a "
          "consequence of that assumption.", "",
          "## 5. What can be claimed", "",
          "* Supported: the relative importance of warning lead and renewal capacity depends on the range and the "
          "distribution of operating conditions considered; neither dominates in general.",
          "* Not supported: \"lead explains most of the variance\", and equally \"capacity explains most of the variance\".",
          "* Not shown: that the original levels were an error. They answer the question for a population in which "
          "warning is often absent or late, which is a legitimate population to ask about.",
          "* Not shown: which region is the realistic one. No measurement of real TSA or archive renewal capacity is used here.", ""]
    (ROOT / "docs" / "FACTOR_SENSITIVITY.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
