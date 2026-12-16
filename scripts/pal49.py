#!/usr/bin/env python3
"""PAL-49 (exploratory): how much the ordering gain depends on the size-independent order it is measured against.

Design: docs/DIRECTIVE60_DESIGN.md, committed before the first run. Writes results/pal49.json.
With non-binding retention, regime.lef_order(n) is a uniform random permutation (seed 53); it is called the
size-independent reference order here.
"""
import csv

import numpy as np

import regime as R

LAMBDAS = (.75, 1., 1.5, 2., 4.)
PROFILES = ("host", "high-latency")
ORDERS = 2000
SEED_OBJECTS, SEED_UNITS = 49, 4902


def fluid(lam):
    """E_z min(1, z / T), z uniform on [0.5 W, 1.5 W], T = lam W: per-object commitment when no single object is large."""
    lo, hi = .5 / lam, 1.5 / lam
    if hi <= 1:
        return (lo + hi) / 2
    if lo >= 1:
        return 1.
    return ((1 - lo) * (1 + lo) / 2 + (hi - 1)) / (hi - lo)


def upload_years():
    with open(R.ROOT / "data" / "pypi_sample" / "files.csv", newline="") as f:
        return np.array([int(r["upload_year"]) for r in csv.DictReader(f)])


def describe(u_ref, u_smallest, u_seed53=None):
    gain = 100 * (u_smallest - u_ref)
    def stats(x):
        q = np.quantile(x, [.025, .5, .975])
        return {"mean": float(x.mean()), "sd": float(x.std(ddof=1)), "p025": float(q[0]), "median": float(q[1]),
                "p975": float(q[2]), "min": float(x.min()), "max": float(x.max())}
    out = {"reference_utility": stats(u_ref), "gain_points": stats(gain),
           "gain_points_monte_carlo_se": float(gain.std(ddof=1) / np.sqrt(len(gain)))}
    if u_seed53 is not None:
        out["seed53"] = {"reference_utility": float(u_seed53), "gain_points": float(100 * (u_smallest - u_seed53)),
                         "share_of_orders_with_lower_reference_utility": float((u_ref < u_seed53).mean())}
    return out


def interventions(orders):
    """PAL-41's interventions, each applied to the same size-independent orders (added after the first run; see the design's deviations)."""
    size, _ = R.load()
    n = len(size)
    one = np.ones(n)
    sm = R.smallest(size)
    cells = []
    for name in PROFILES:
        a, b = R.profiles()[name]
        t = a + b * size
        labels = ("smallest-first", "start 25% of W earlier", "bandwidth x2", "overhead x1/2")
        g = {lam: {k: np.empty(orders) for k in labels} for lam in LAMBDAS}
        csm = R.commit_times(sm, t)
        for k in range(orders):
            o = np.random.default_rng([SEED_OBJECTS, k]).permutation(n)
            c, cb, ca = R.commit_times(o, t), R.commit_times(o, a + b / 2 * size), R.commit_times(o, a / 2 + b * size)
            for lam in LAMBDAS:
                w = float(t.sum() / lam)
                base = R.utility(c, one, w)
                for label, u in zip(labels, (R.utility(csm, one, w), R.utility(c - .25 * w, one, w),
                                             R.utility(cb, one, w), R.utility(ca, one, w))):
                    g[lam][label][k] = 100 * (u - base)
        for lam in LAMBDAS:
            cells.append({"profile": name, "lambda": lam, "structure": "G1",
                          "gain_points": {label: {"mean": float(x.mean()), "sd": float(x.std(ddof=1)),
                                                  "p025": float(np.quantile(x, .025)), "median": float(np.median(x)),
                                                  "p975": float(np.quantile(x, .975))} for label, x in g[lam].items()}})
    return cells


def run(orders=ORDERS):
    size, project = R.load()
    n = len(size)
    one = np.ones(n)
    year = upload_years()
    stored = np.arange(n)
    deterministic = {"stored order": stored, "reversed stored order": stored[::-1],
                     "oldest upload year first": np.argsort(year, kind="stable"),
                     "newest upload year first": np.argsort(-year, kind="stable")}
    seed53, sm = R.lef_order(n), R.smallest(size)
    units = int(project.max() + 1)
    files = np.bincount(project).astype(float)
    out = {"population": "41,000 observed files", "projects": units, "retention": "non-binding",
           "orders": orders, "interval": "2.5% and 97.5% quantiles over orders of one fixed sample; not a confidence interval",
           "per_object_and_batch": [], "fixed_units": []}
    for name in PROFILES:
        a, b = R.profiles()[name]
        t = a + b * size
        total = np.bincount(project, weights=t)
        windows = {lam: float(t.sum() / lam) for lam in LAMBDAS}
        for structure in ("G1", "G3:1000"):
            u = {lam: np.empty(orders) for lam in LAMBDAS}
            for k in range(orders):
                c = R.commit_times(np.random.default_rng([SEED_OBJECTS, k]).permutation(n), t, structure)
                for lam, w in windows.items():
                    u[lam][k] = R.utility(c, one, w)
            c53, csm = R.commit_times(seed53, t, structure), R.commit_times(sm, t, structure)
            cdet = {key: R.commit_times(o, t, structure) for key, o in deterministic.items()}
            for lam, w in windows.items():
                small, hist = R.utility(csm, one, w), R.utility(c53, one, w)
                det = {key: R.utility(c, one, w) for key, c in cdet.items()}
                det["size-independent reference order, seed 53"] = hist
                best = max(det, key=det.get)
                cell = {"profile": name, "lambda": lam, "structure": structure, "utility_smallest": small,
                        **describe(u[lam], small, hist), "size_free_deterministic_utility": det,
                        "best_size_free": {"name": best, "utility": det[best], "gain_points": 100 * (small - det[best])}}
                if structure == "G1":
                    cell["fluid_limit_utility"] = fluid(lam)
                out["per_object_and_batch"].append(cell)
        rules = {"fewest files first": files, "shortest total time first": total, "time per file first": total / files}
        u = {lam: np.empty(orders) for lam in LAMBDAS}
        for k in range(orders):
            key = np.random.default_rng([SEED_UNITS, k]).permutation(units).astype(float)
            c = R.commit_times(R.contiguous(project, key, stored), t, "G2", 0., project)
            for lam, w in windows.items():
                u[lam][k] = R.utility(c, one, w)
        cr = {key: R.commit_times(R.contiguous(project, v, stored), t, "G2", 0., project) for key, v in rules.items()}
        historical = np.random.default_rng(43).permutation(units).astype(float)
        ch = R.commit_times(R.contiguous(project, historical, stored), t, "G2", 0., project)
        for lam, w in windows.items():
            val = {key: R.utility(c, one, w) for key, c in cr.items()}
            cell = {"profile": name, "lambda": lam, "structure": "G2", **describe(u[lam], val["time per file first"]),
                    "historical_single_draw_utility": R.utility(ch, one, w), "rule_utility": val,
                    "fewest_files_gain_points": {"over_mean_of_orders": float(100 * (val["fewest files first"] - u[lam].mean()))}}
            out["fixed_units"].append(cell)
        print(name, flush=True)
    out["interventions"] = interventions(orders)
    return out


if __name__ == "__main__":
    out = run()
    R.save("pal49", out)
    for c in out["per_object_and_batch"]:
        g = c["gain_points"]
        print(f"{c['profile']:>12} {c['lambda']:>4} {c['structure']:>7} seed53 {c['seed53']['gain_points']:6.2f}  mean {g['mean']:6.2f} sd {g['sd']:5.2f} med {g['median']:6.2f} [{g['p025']:6.2f}, {g['p975']:6.2f}]  best-size-free {c['best_size_free']['gain_points']:6.2f} ({c['best_size_free']['name']})  ref {100*c['reference_utility']['mean']:6.2f} fluid {100*c.get('fluid_limit_utility', float('nan')):6.2f}")
    for c in out["interventions"]:
        print(f"{c['profile']:>12} {c['lambda']:>4} " + "  ".join(f"{k} {v['mean']:6.2f} [{v['p025']:6.2f}, {v['p975']:6.2f}]" for k, v in c["gain_points"].items()))
    for c in out["fixed_units"]:
        r, v = c["reference_utility"], c["rule_utility"]
        print(f"{c['profile']:>12} {c['lambda']:>4}      G2 old {100*c['historical_single_draw_utility']:6.2f}  random mean {100*r['mean']:6.2f} sd {100*r['sd']:5.2f} [{100*r['p025']:6.2f}, {100*r['p975']:6.2f}]  " + "  ".join(f"{k} {100*x:6.2f}" for k, x in v.items()))
