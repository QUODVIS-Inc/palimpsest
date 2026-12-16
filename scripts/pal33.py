#!/usr/bin/env python3
"""PAL-33: Experiment P, renewal in physical units with no renormalisation of the full pass. Writes results/pal33.json.

    python scripts/pal33.py

Experiment N is PAL-31 as it stands: every archive's full pass is forced to 4 years, so only the order varies.
Experiment P (here) fixes objects, bytes, per-object overhead and throughputs, and lets the full pass be whatever
follows. One factor at a time is moved away from a base point. All values are chosen (class D); none is measured.

Retention ends are uniform on [0.5, 20] years and every window here is under half a year, so all objects are at risk
and latest-expiration-first is an order that is uninformative about size.
"""
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED, REPLICATES, SIM, BREAKS = 33, 100, 4000, 400
DAY = 86400.0
BASE = {"objects": 1e8, "total_bytes": 1e14, "sigma": 1.5, "overhead_s": 0.010, "read_Bps": 2e8, "hash_Bps": 5e8, "window_days": 10.0}
LEVELS = {
    "total_bytes": [1e12, 1e13, 1e14, 3e14, 1e15],
    "objects": [1e6, 1e7, 1e8, 3e8, 1e9],
    "sigma": [0.0, 0.5, 1.0, 1.5, 2.5],
    "overhead_s": [0.0, 0.001, 0.010, 0.050, 0.200],
    "read_Bps": [2e7, 1e8, 2e8, 1e9, 5e9],
    "hash_Bps": [5e7, 2e8, 5e8, 2e9, 5e9],
    "window_days": [2.0, 5.0, 10.0, 20.0, 40.0, 120.0],
}


def times(cfg, shape):
    """Seconds per simulated object. Each simulated object stands for objects / SIM real ones."""
    weight = cfg["objects"] / len(shape)
    size = shape / shape.mean() * cfg["total_bytes"] / cfg["objects"]
    return weight * (cfg["overhead_s"] + size / cfg["read_Bps"] + size / cfg["hash_Bps"]), size


def continuity(t, order, z):
    return np.searchsorted(np.cumsum(t[order]), z, side="left") / len(t)


def point(cfg):
    acc = {"latest-expiration-first": [], "smallest-first": [], "offline": []}
    full, size_share = [], []
    for r in range(REPLICATES):
        rng = np.random.default_rng([SEED, r])            # common random numbers across all levels
        shape = np.exp(cfg["sigma"] * rng.standard_normal(SIM))
        expiry = rng.uniform(0.5, 20.0, SIM)
        z = rng.uniform(0.5, 1.5, BREAKS) * cfg["window_days"] * DAY
        t, size = times(cfg, shape)
        lef = continuity(t, np.argsort(-expiry, kind="stable"), z)
        small = continuity(t, np.argsort(size, kind="stable"), z)
        acc["latest-expiration-first"].append(lef.mean())
        acc["smallest-first"].append(small.mean())
        acc["offline"].append(continuity(t, np.argsort(t, kind="stable"), z).mean())
        full.append(t.sum())
        size_share.append(1 - cfg["objects"] * cfg["overhead_s"] / t.sum())
    loss = np.array(acc["smallest-first"]) - np.array(acc["latest-expiration-first"])
    return {"full_pass_days": float(np.mean(full)) / DAY, "lambda": float(np.mean(full)) / DAY / cfg["window_days"],
            "size_dependent_share_of_cost": float(np.mean(size_share)),
            "mean_continuity": {k: float(np.mean(v)) for k, v in acc.items()},
            "loss_of_size_blind_order_points": {"mean": 100 * float(loss.mean()),
                                                "p05": 100 * float(np.percentile(loss, 5)), "p95": 100 * float(np.percentile(loss, 95))}}


def main():
    out = {"experiment": "P", "seed": SEED, "replicates": REPLICATES, "simulated_objects": SIM, "base": BASE, "factors": {}}
    for factor, levels in LEVELS.items():
        out["factors"][factor] = []
        for v in levels:
            row = {"value": v, **point({**BASE, factor: v})}
            out["factors"][factor].append(row)
            c = row["mean_continuity"]
            print(f"{factor:12} {v:10.4g}  pass {row['full_pass_days']:8.2f} d  lambda {row['lambda']:7.2f}  size-share {row['size_dependent_share_of_cost']:.2f}  "
                  f"LEF {100 * c['latest-expiration-first']:6.2f}  small {100 * c['smallest-first']:6.2f}  loss {row['loss_of_size_blind_order_points']['mean']:6.2f}")
    (ROOT / "results" / "pal33.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
