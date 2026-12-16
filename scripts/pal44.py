#!/usr/bin/env python3
"""PAL-44 (exploratory): how much the headline size effect depends on this particular PyPI sample. Writes results/pal44.json."""
import numpy as np

import regime as R

LAM, BOOT = 2., 500


def stat(size):
    a, b = R.profiles()["host"]
    t = a + b * size
    w = float(t.sum() / LAM)
    one = np.ones(len(size))
    g = R.utility(R.commit_times(R.smallest(size), t), one, w) - R.utility(R.commit_times(R.lef_order(len(size)), t), one, w)
    return {"files": int(len(size)), "terabytes": float(size.sum() / 1e12), "phi": float(b * size.sum() / t.sum()), "gain_points": 100 * g}


def interval(rows):
    out = {}
    for k in ("gain_points", "phi"):
        x = np.array([r[k] for r in rows])
        out[k] = {"p025": float(np.quantile(x, .025)), "median": float(np.median(x)), "p975": float(np.quantile(x, .975)),
                  "min": float(x.min()), "max": float(x.max())}
    return out


def run():
    size, project = R.load()
    out = {"profile": "host", "structure": "G1", "lambda": LAM, "base": stat(size), "bootstrap_replicates": BOOT}
    rng = np.random.default_rng(4401)
    out["file_bootstrap"] = interval([stat(size[rng.integers(0, len(size), len(size))]) for _ in range(BOOT)])
    groups = [np.flatnonzero(project == g) for g in range(project.max() + 1)]
    rng = np.random.default_rng(4402)
    out["project_cluster_bootstrap"] = interval([
        stat(size[np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])]) for _ in range(BOOT)])
    by_bytes = np.argsort(-np.bincount(project, weights=size), kind="stable")
    out["largest_projects_removed"] = {str(k): stat(size[~np.isin(project, by_bytes[:k])]) for k in (1, 5, 10)}
    out["size_cap"] = {str(q): stat(np.minimum(size, np.quantile(size, q))) for q in (.99, .999)}
    rng = np.random.default_rng(4403)
    logs = np.log(np.maximum(size, 1.))
    med = float(np.median(size))
    n = len(size)
    out["synthetic_tails"] = {
        "lognormal, matched log moments": stat(rng.lognormal(logs.mean(), logs.std(), n)),
        "Pareto alpha 1.1, matched median": stat((rng.pareto(1.1, n) + 1) * med / 2 ** (1 / 1.1)),
        "Pareto alpha 1.5, matched median": stat((rng.pareto(1.5, n) + 1) * med / 2 ** (1 / 1.5))}
    return out


if __name__ == "__main__":
    out = run()
    R.save("pal44", out)
    for k, v in out.items():
        print(k, v)
