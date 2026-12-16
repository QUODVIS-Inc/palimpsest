#!/usr/bin/env python3
"""PAL-40 (exploratory): early start with and without objects that do not exist yet. Writes results/pal40.json.

Same cells, random streams and archives as pal31_calibrated. S is its static-backlog arm; G respects creation times.
"""
import heapq
import json

import numpy as np

import pal31_calibrated as C
import regime as R


def commits_available(order, p, expiry, available, start):
    """Commit times on one non-preemptive processor that may only take objects with available[j] <= now.

    When free it takes the earliest-ranked available object, and idles to the next arrival if there is none. An object
    whose retention has ended when it is taken is skipped."""
    n = len(p)
    rank = np.empty(n, dtype=int)
    rank[order] = np.arange(n)
    arrivals = sorted(zip(available.tolist(), rank.tolist(), range(n)))
    pl, el = p.tolist(), expiry.tolist()
    out = np.full(n, np.inf)
    heap, i, t = [], 0, start
    while i < n or heap:
        if not heap:
            t = max(t, arrivals[i][0])
        while i < n and arrivals[i][0] <= t:
            heapq.heappush(heap, (arrivals[i][1], arrivals[i][2]))
            i += 1
        _, j = heapq.heappop(heap)
        if el[j] <= t:
            continue
        t += pl[j]
        out[j] = t
    return out


def cell(rng, sizes, kinds, a, b, scenario, lam):
    w = C.PASS / lam
    keys = ("S", "G", "G+readiness")
    gains = {k: {e: [] for e in C.EARLY} for k in keys}
    unborn = {e: [] for e in C.EARLY}
    for _ in range(C.ARCHIVES):
        pick = rng.integers(0, len(sizes), C.N)
        size, kind = sizes[pick], kinds[pick]
        cost = a + b * size
        p = C.PASS * cost / cost.sum()
        expiry = C.deadlines(rng, scenario, R.tie_free(size), kind)
        created = rng.uniform(-10, 0, C.N)
        train = rng.uniform(.5 * w, 1.5 * w, C.TRAIN)
        test = rng.uniform(.5 * w, 1.5 * w, C.TEST)
        lef = C.orders(rng, size, created, expiry, train)["latest-expiration-first"]
        one = np.ones(C.N)
        base = C.score(C.commits(lef, p, expiry), expiry, test, one)
        for e in C.EARLY:
            start = -e * w
            old = C.commits(lef, p, expiry, start=start)
            unborn[e].append(float(np.mean(np.isfinite(old) & (old - p < created))))
            arms = {"S": old, "G": commits_available(lef, p, expiry, created, start),
                    "G+readiness": commits_available(lef, p, expiry, np.maximum(created, .5 * start), start)}
            for k, c in arms.items():
                gains[k][e].append(C.score(c, expiry, test, one) - base)
    return {"gain_over_lef_points": {k: {f"{e:.2f}": C.summary(v) for e, v in d.items()} for k, d in gains.items()},
            "old_share_started_before_creation": {f"{e:.2f}": float(np.mean(v)) for e, v in unborn.items()}}


def young_archive():
    """Added after the first run (see Deviations): the main cells cannot show a difference between S and G, so this
    shows a case that can. Unit-cost objects, W = 2 years, full pass 4 years, start W/2 early, objects created
    uniformly over the last `span` years before the warning."""
    n, w, full = 4000, 2.0, 4.0
    p = np.full(n, full / n)
    expiry = np.full(n, np.inf)
    order = R.lef_order(n)
    one = np.ones(n)
    base = R.utility(C.commits(order, p, expiry), one, w)
    static = R.utility(C.commits(order, p, expiry, start=-.5 * w), one, w)
    rows = []
    for span in (10., 2., 1., .5, .25, .1):
        created = -span * (np.arange(n)[np.random.default_rng(40).permutation(n)] + .5) / n
        g = R.utility(commits_available(order, p, expiry, created, -.5 * w), one, w)
        rows.append({"created_over_last_years": span, "gain_S_points": 100 * (static - base), "gain_G_points": 100 * (g - base)})
    return rows


def run():
    sizes, kinds = C.load()
    out = {"same_streams_as": "results/pal31_calibrated.json", "structure": "G1", "young_archive": young_archive(), "cells": []}
    for name, (a, b) in C.profiles().items():
        for si, scenario in enumerate(C.SCENARIOS):
            for li, lam in enumerate(C.LAMBDAS):
                rng = np.random.default_rng([C.SEED, si, li])
                out["cells"].append({"profile": name, "scenario": scenario, "lambda": lam,
                                     **cell(rng, sizes, kinds, a, b, scenario, lam)})
    return out


if __name__ == "__main__":
    out = run()
    R.save("pal40", out)
    old = {(c["profile"], c["scenario"], c["lambda"]): c for c in
           json.loads((R.ROOT / "results" / "pal31_calibrated.json").read_text())["cells"]}
    worst = 0.
    for c in out["cells"]:
        o = old[c["profile"], c["scenario"], c["lambda"]]["lef_started_earlier_minus_lef"]
        g = c["gain_over_lef_points"]
        worst = max(worst, max(abs(g["S"][k]["mean"] - o[k]["mean"]) for k in o))
        print(f"{c['profile']:>12} {c['scenario']} {c['lambda']:>3} " + "  ".join(
            f"{k}: S {g['S'][k]['mean']:6.2f} G {g['G'][k]['mean']:6.2f} R {g['G+readiness'][k]['mean']:6.2f} ({100*c['old_share_started_before_creation'][k]:4.1f}%)" for k in o))
    print("max |S - committed| (points):", worst)
    print("max |G - S| (points):", max(abs(c["gain_over_lef_points"]["G"][k]["mean"] - c["gain_over_lef_points"]["S"][k]["mean"]) for c in out["cells"] for k in c["gain_over_lef_points"]["S"]))
    for r in out["young_archive"]:
        print(r)
