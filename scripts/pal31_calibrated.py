#!/usr/bin/env python3
"""Calibrated re-evaluation of PAL-31 (exploratory). Writes results/pal31_calibrated.json.

Design: docs/EMPIRICAL_CALIBRATION.md section 1, committed before the first run.
Sizes are resampled from an observed sample; cost coefficients are measured or assumed as labelled there; retention
deadlines and break times are simulated.
"""
import csv
import json
import math
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED, N, ARCHIVES, TRAIN, TEST, PASS = 39, 1000, 60, 40, 200, 4.0
LAMBDAS = (0.5, 1.0, 2.0, 4.0)
SCENARIOS = ("A", "B", "C", "D", "E")
POLICIES = ("oldest-live-first", "random-live", "earliest-expiration-first", "latest-expiration-first",
            "smallest-live-first", "cost-aware")
EARLY = (.10, .25, .50)
KIND_RANGE = {"wheel": (.5, 6.0), "other": (4.0, 12.0), "sdist": (10.0, 20.0)}


def profiles():
    m = json.loads((ROOT / "results" / "pal25.json").read_text())["time_models"]["read_hash_page_drop"]
    return {"host": (m["a_s"], m["b_s_per_byte"]), "remote": (.020, 1 / 100e6), "high-latency": (.200, 1 / 200e6)}


def load():
    with open(ROOT / "data" / "pypi_sample" / "files.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    return np.array([float(r["size_bytes"]) for r in rows]), np.array([r["kind"] for r in rows])


def deadlines(rng, scenario, size, kind):
    n = len(size)
    if scenario == "E":
        return np.full(n, 20.0)
    if scenario == "D":
        lo = np.array([KIND_RANGE[k][0] for k in kind])
        hi = np.array([KIND_RANGE[k][1] for k in kind])
        return rng.uniform(lo, hi)
    e = rng.uniform(.5, 20.0, n)
    if scenario == "A":
        return e
    sign = 1 if scenario == "B" else -1
    latent = sign * np.argsort(np.argsort(size)) / n + rng.normal(0, .25, n)
    out = np.empty(n)
    out[np.argsort(latent)] = np.sort(e)
    return out


def commits(order, p, expiry, start=0.0):
    out = np.full(len(p), np.inf)
    t = start
    pl, el = p.tolist(), expiry.tolist()
    for j in order.tolist():
        if el[j] <= t:
            continue
        t += pl[j]
        out[j] = t
    return out


def score(commit, expiry, zs, weight):
    risk = (expiry[None, :] > zs[:, None]) * weight[None, :]
    den = risk.sum(axis=1)
    num = (risk * (commit[None, :] < zs[:, None])).sum(axis=1)
    ok = den > 0
    return float((num[ok] / den[ok]).mean()) if ok.any() else math.nan


def orders(rng, size, created, expiry, train):
    prob = (expiry[:, None] > train[None, :]).mean(axis=1)
    with np.errstate(divide="ignore"):
        ratio = np.where(prob > 0, size / prob, np.inf)
    s = lambda key: np.argsort(key, kind="stable")  # noqa: E731
    return {"oldest-live-first": s(created), "random-live": rng.permutation(len(size)),
            "earliest-expiration-first": s(expiry), "latest-expiration-first": s(-expiry),
            "smallest-live-first": s(size), "cost-aware": s(ratio)}


def summary(x):
    x = 100 * np.asarray(x)
    se = x.std(ddof=1) / math.sqrt(len(x)) if len(x) > 1 else 0.0
    return {"mean": float(x.mean()), "se": float(se), "p05": float(np.quantile(x, .05)),
            "p95": float(np.quantile(x, .95)), "min": float(x.min()), "max": float(x.max())}


def cell(rng, sizes, kinds, a, b, scenario, lam):
    u = {p: [] for p in POLICIES}
    ub = {p: [] for p in (*POLICIES, "largest-live-first")}
    early = {e: [] for e in EARLY}
    double, size_share = [], []
    w = PASS / lam
    for _ in range(ARCHIVES):
        pick = rng.integers(0, len(sizes), N)
        size, kind = sizes[pick], kinds[pick]
        cost = a + b * size
        size_share.append(b * size.sum() / cost.sum())
        p = PASS * cost / cost.sum()
        expiry = deadlines(rng, scenario, size, kind)
        created = rng.uniform(-10, 0, N)
        train = rng.uniform(.5 * w, 1.5 * w, TRAIN)
        test = rng.uniform(.5 * w, 1.5 * w, TEST)
        os_ = orders(rng, size, created, expiry, train)
        one = np.ones(N)
        for name, o in os_.items():
            c = commits(o, p, expiry)
            u[name].append(score(c, expiry, test, one))
            ub[name].append(score(c, expiry, test, size))
        ub["largest-live-first"].append(score(commits(np.argsort(-size, kind="stable"), p, expiry), expiry, test, size))
        lef = os_["latest-expiration-first"]
        for e in EARLY:
            early[e].append(score(commits(lef, p, expiry, start=-e * w), expiry, test, one))
        double.append(score(commits(lef, p / 2, expiry), expiry, test, one))
    U = {k: np.array(v) for k, v in u.items()}
    UB = {k: np.array(v) for k, v in ub.items()}
    sm, lef = U["smallest-live-first"], U["latest-expiration-first"]
    best_bytes = max(UB, key=lambda k: UB[k].mean())
    return {
        "size_dependent_cost_share": float(np.mean(size_share)),
        "mean_utility": {k: float(v.mean()) for k, v in U.items()},
        "smallest_minus_lef": summary(sm - lef),
        "costaware_minus_smallest": summary(U["cost-aware"] - sm),
        "lef_started_earlier_minus_lef": {f"{e:.2f}": summary(np.array(early[e]) - lef) for e in EARLY},
        "lef_double_throughput_minus_lef": summary(np.array(double) - lef),
        "byte_weighted": {"mean_utility": {k: float(v.mean()) for k, v in UB.items()}, "best_mean": best_bytes,
                          "smallest_minus_best_mean_points": float(100 * (UB["smallest-live-first"].mean()
                                                                          - UB[best_bytes].mean()))},
    }


def capacity_table(a, b, mean_bytes):
    """Objects and bytes for which one full pass equals the stated window, at the sample's mean object size."""
    out = []
    for days in (7, 30, 90, 365):
        n = days * 86400 / (a + b * mean_bytes)
        out.append({"window_days": days, "objects": float(n), "terabytes": float(n * mean_bytes / 1e12)})
    return out


def run():
    sizes, kinds = load()
    out = {"seed": SEED, "objects_per_archive": N, "archives_per_cell": ARCHIVES,
           "data": "sizes observed (PyPI), costs measured or assumed, retention and break times simulated",
           "profiles": {}, "cells": []}
    for name, (a, b) in profiles().items():
        out["profiles"][name] = {"a_s": a, "b_s_per_byte": b, "full_pass_equals_window": capacity_table(a, b, float(sizes.mean()))}
        for si, scenario in enumerate(SCENARIOS):
            for li, lam in enumerate(LAMBDAS):
                # common random numbers across profiles: the stream depends on scenario and lambda only
                rng = np.random.default_rng([SEED, si, li])
                out["cells"].append({"profile": name, "scenario": scenario, "lambda": lam,
                                     **cell(rng, sizes, kinds, a, b, scenario, lam)})
        print(name, flush=True)
    return out


def main():
    out = run()
    (ROOT / "results" / "pal31_calibrated.json").write_text(json.dumps(out, indent=1) + "\n")
    for name, p in out["profiles"].items():
        print(name, p["full_pass_equals_window"])
    for c in out["cells"]:
        e = c["lef_started_earlier_minus_lef"]
        bw = c["byte_weighted"]
        print(f"{c['profile']:>12} {c['scenario']} {c['lambda']:>3}  share {c['size_dependent_cost_share']:.2f}  "
              f"S-LEF {c['smallest_minus_lef']['mean']:7.2f}  CA-S {c['costaware_minus_smallest']['mean']:6.2f}  "
              f"early10 {e['0.10']['mean']:6.2f} early25 {e['0.25']['mean']:6.2f} early50 {e['0.50']['mean']:6.2f} "
              f"2x {c['lef_double_throughput_minus_lef']['mean']:6.2f}  bytes: best {bw['best_mean']} S-best {bw['smallest_minus_best_mean_points']:7.2f}")


if __name__ == "__main__":
    main()
