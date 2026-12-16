#!/usr/bin/env python3
"""PAL-43 (exploratory): does the recommended order depend on what is being counted? Writes results/pal43.json."""
import numpy as np

import regime as R

LAMBDAS = (1., 2., 4.)
WEIGHT_DRAWS = 50


def policies(size, project, t):
    n, P = len(size), project.max() + 1
    total = np.bincount(project, weights=t)
    files = np.bincount(project).astype(float)
    within = size
    return {"latest-expiration-first": R.lef_order(n), "smallest-first": R.smallest(size),
            "largest-first": np.argsort(-size, kind="stable"), "random": np.random.default_rng(4301).permutation(n),
            "project-shortest-total-first": R.contiguous(project, total + np.arange(P) * 1e-15, within),
            "project-fewest-files-first": R.contiguous(project, files + np.arange(P) / (10. * P), within)}


def objectives(commit, size, project, window):
    z = R.GRID * window
    last = np.zeros(project.max() + 1)
    np.maximum.at(last, project, commit)
    return {"U1 records": R.utility(commit, np.ones(len(size)), window), "U2 bytes": R.utility(commit, size, window),
            "U3 complete projects": R.utility(last, np.ones(len(last)), window),
            "U4 whole archive": float((commit.max() < z).mean())}


def analyse(table):
    names = list(table)
    objs = list(next(iter(table.values())))
    best = {o: max(names, key=lambda p: table[p][o]) for o in objs}
    regret = {i: {j: 100 * (table[best[j]][j] - table[best[i]][j]) for j in objs} for i in objs}
    reversals, pairs = 0, 0
    for x in range(len(names)):
        for y in range(x + 1, len(names)):
            for i in range(3):
                for j in range(i + 1, 3):
                    di = table[names[x]][objs[i]] - table[names[y]][objs[i]]
                    dj = table[names[x]][objs[j]] - table[names[y]][objs[j]]
                    if abs(di) > .01 and abs(dj) > .01:
                        pairs += 1
                        reversals += int((di > 0) != (dj > 0))
    front = objs[:3]
    pareto = [p for p in names if not any(
        all(table[q][o] >= table[p][o] for o in front) and any(table[q][o] > table[p][o] + 1e-12 for o in front)
        for q in names)]
    dominating = [p for p in names if all(table[p][o] >= max(table[q][o] for q in names) - 1e-12 for o in front)]
    return {"best_policy": {o: best[o] for o in front}, "regret_points_optimise_row_score_column": {i: {j: regret[i][j] for j in front} for i in front},
            "reversals_over_1_point": reversals, "comparisons": pairs, "pareto_U1_U2_U3": pareto, "policies_best_on_all_three": dominating}


def run():
    size, project = R.load()
    a, b = R.profiles()["host"]
    t = a + b * size
    pol = policies(size, project, t)
    contiguous = {k: k.startswith("project-") for k in pol}
    out = {"population": "41,000 observed files", "profile": "host", "processing": "G1", "retention": "non-binding",
           "keeps_projects_contiguous": contiguous, "cells": []}
    for lam in LAMBDAS:
        w = float(t.sum() / lam)
        commits = {k: R.commit_times(o, t) for k, o in pol.items()}
        table = {k: objectives(c, size, project, w) for k, c in commits.items()}
        rng = np.random.default_rng(4302)
        gains, wins = [], {k: 0 for k in pol}
        for _ in range(WEIGHT_DRAWS):
            weight = rng.lognormal(0, 1, len(size))
            u = {k: R.utility(c, weight, w) for k, c in commits.items()}
            gains.append(100 * (u["smallest-first"] - u["latest-expiration-first"]))
            wins[max(u, key=u.get)] += 1
        out["cells"].append({"lambda": lam, "utility": table, **analyse(table),
                             "U5 random weights": {"draws": WEIGHT_DRAWS, "smallest_minus_lef_points": [float(min(gains)), float(np.mean(gains)), float(max(gains))],
                                                   "times_best": wins}})
    return out


if __name__ == "__main__":
    out = run()
    R.save("pal43", out)
    for c in out["cells"]:
        print("lambda", c["lambda"])
        for k, v in c["utility"].items():
            print(f"  {k:30} " + "  ".join(f"{100*x:6.2f}" for x in v.values()))
        print("  best", c["best_policy"], "\n  regret", {i: {j: round(x, 1) for j, x in r.items()} for i, r in c["regret_points_optimise_row_score_column"].items()})
        print("  reversals", c["reversals_over_1_point"], "/", c["comparisons"], "pareto", c["pareto_U1_U2_U3"], "dominating", c["policies_best_on_all_three"], c["U5 random weights"])
