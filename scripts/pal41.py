#!/usr/bin/env python3
"""PAL-41 (exploratory): reordering against starting earlier and three different meanings of "faster". Writes results/pal41.json."""
import math

import numpy as np

import regime as R

LAMBDAS = (.75, 1., 1.5, 2., 4.)


def bisect(f, lo, hi, target):
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < target else (lo, mid)
    return (lo + hi) / 2


def run():
    size, _ = R.load()
    one = np.ones(len(size))
    lef, sm = R.lef_order(len(size)), R.smallest(size)
    out = {"population": "41,000 observed files", "structure": "G1", "retention": "non-binding", "cells": []}
    for name, (a, b) in R.profiles().items():
        t = a + b * size
        phi = float(b * size.sum() / t.sum())
        done = R.commit_times(lef, t)
        for lam in LAMBDAS:
            w = float(t.sum() / lam)
            u = lambda c: R.utility(c, one, w)  # noqa: E731
            base = u(done)
            reorder = u(R.commit_times(sm, t))
            gains = {"smallest-first": reorder,
                     **{f"start {int(100*e)}% of W earlier": u(done - e * w) for e in (.10, .25, .50)},
                     "bandwidth x2": u(R.commit_times(lef, a + b / 2 * size)),
                     "overhead x1/2": u(R.commit_times(lef, a / 2 + b * size)),
                     "ideal 2x": u(done / 2)}
            target = reorder - 1e-12
            advance = 0. if base >= target else bisect(lambda e: u(done - e * w), 0., 1.5, target)
            faster = lambda k: u(R.commit_times(lef, a + b / k * size))  # noqa: E731
            if base >= target:
                band = 1.
            elif u(R.commit_times(lef, np.full(len(size), a))) < target:
                band = None
            else:
                band = math.exp(bisect(lambda x: faster(math.exp(x)), 0., 40., target))
            out["cells"].append({"profile": name, "phi": phi, "lambda": lam, "window_s_derived": w, "u1_base": base,
                                 "gain_points": {k: 100 * (v - base) for k, v in gains.items()},
                                 "to_match_smallest_first": {"start_advance_fraction_of_W": advance,
                                                             "bandwidth_multiplier": band if band is not None else "unreachable"}})
    return out


if __name__ == "__main__":
    out = run()
    R.save("pal41", out)
    for c in out["cells"]:
        m = c["to_match_smallest_first"]
        print(f"{c['profile']:>12} {c['lambda']:>4} " + " ".join(f"{v:6.2f}" for v in c["gain_points"].values()),
              f"  advance {m['start_advance_fraction_of_W']:.2f}  bw {m['bandwidth_multiplier'] if isinstance(m['bandwidth_multiplier'], str) else round(m['bandwidth_multiplier'], 2)}")
