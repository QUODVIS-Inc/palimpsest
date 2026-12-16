#!/usr/bin/env python3
"""PAL-45 (exploratory): regime map over lambda, phi, commitment structure and objective. Writes results/pal45.json."""
import numpy as np

import pal31_calibrated as C
import regime as R

LAMBDAS = (.5, .75, 1., 1.5, 2., 3., 4., 8.)
PHIS = (0., .1, .25, .5, .75, .9, .99)
STRUCTURES = ("G1", "G3:1000", "G2", "G4")
OBJECTIVES = ("U1", "U2")


def coefficients(size, phi):
    """(a, b) with mean processing time 1 and size-dependent share phi."""
    return 1. - phi, phi / size.mean()


def orders(size, project, t, structure, objective):
    """(size-free reference order, size-aware order fixed a priori for the objective)."""
    n = len(size)
    if structure != "G2":
        return R.lef_order(n), (R.smallest(size) if objective == "U1" else np.argsort(-size, kind="stable"))
    P = project.max() + 1
    total = np.bincount(project, weights=t)
    value = np.bincount(project).astype(float) if objective == "U1" else np.bincount(project, weights=size)
    random_key = np.random.default_rng(4501).permutation(P).astype(float)
    return R.contiguous(project, random_key, np.arange(n)), R.contiguous(project, total / value + np.arange(P) * 1e-15, np.arange(n))


def grid(size, project):
    rows = []
    for phi in PHIS:
        a, b = coefficients(size, phi)
        t = a + b * size
        for structure in STRUCTURES:
            for objective in OBJECTIVES:
                weight = np.ones(len(size)) if objective == "U1" else size
                ref, aware = orders(size, project, t, structure, objective)
                c = lambda o, tt: R.commit_times(o, tt, structure, 0., project)  # noqa: E731
                base_c = c(ref, t)
                arms = {"reorder": c(aware, t), "bandwidth x2": c(ref, a + b / 2 * size), "overhead x1/2": c(ref, a / 2 + b * size)}
                for lam in LAMBDAS:
                    w = float(t.sum() / lam)
                    base = R.utility(base_c, weight, w)
                    gain = {k: 100 * (R.utility(v, weight, w) - base) for k, v in arms.items()}
                    gain["start 25% earlier"] = 100 * (R.utility(base_c - .25 * w, weight, w) - base)
                    top = max(gain, key=gain.get)
                    rows.append({"phi": phi, "lambda": lam, "structure": structure, "objective": objective, "u_base": base,
                                 "gain_points": gain, "largest_gain": top if gain[top] >= 1. else "none reaches 1 point"})
    return rows


def counterexamples(size):
    rng = np.random.default_rng(4502)
    logs = np.log(np.maximum(size, 1.))
    pops = {"observed": size, "constant": np.full(len(size), size.mean()), "lognormal matched": rng.lognormal(logs.mean(), logs.std(), len(size)),
            "uniform 0.5-1.5 of mean": rng.uniform(.5, 1.5, len(size)) * size.mean()}
    rows = []
    for phi in (.5, .9, .99):
        for lam in (1., 2., 4.):
            gains = {}
            for k, s in pops.items():
                a, b = coefficients(s, phi)
                t = a + b * s
                w = float(t.sum() / lam)
                one = np.ones(len(s))
                gains[k] = 100 * (R.utility(R.commit_times(R.smallest(s), t), one, w) - R.utility(R.commit_times(R.lef_order(len(s)), t), one, w))
            rows.append({"phi": phi, "lambda": lam, "reorder_gain_points": gains, "spread_points": max(gains.values()) - min(gains.values())})
    return rows


def retention(size):
    n, reps = 5000, 20
    rows = []
    for scenario in ("A", "B", "C", "E"):
        for lam in (1., 2., 4.):
            a, b = R.profiles()["host"]
            gains = []
            for r in range(reps):
                rng = np.random.default_rng([4503, r])
                s = size[rng.integers(0, len(size), n)]
                t = a + b * s
                t = C.PASS * t / t.sum()
                expiry = C.deadlines(rng, scenario, R.tie_free(s), None)
                w = C.PASS / lam
                zs = R.GRID * w
                one = np.ones(n)
                lef = R.gantt_skip(np.argsort(-expiry, kind="stable"), t, expiry)
                sm = R.gantt_skip(R.smallest(s), t, expiry)
                gains.append(100 * (C.score(sm, expiry, zs, one) - C.score(lef, expiry, zs, one)))
            rows.append({"retention": scenario, "lambda": lam, "reorder_gain_points": {"mean": float(np.mean(gains)), "min": float(min(gains)), "max": float(max(gains))}})
    return rows


def run():
    size, project = R.load()
    return {"population": "41,000 observed file sizes; a and b set to reach each phi", "grid": grid(size, project),
            "same_phi_same_lambda_different_sizes": counterexamples(size), "retention_sensitivity": retention(size)}


if __name__ == "__main__":
    out = run()
    R.save("pal45", out)
    for s in STRUCTURES:
        for o in OBJECTIVES:
            print(f"--- {s} {o}: reorder gain (points), rows phi, columns lambda {LAMBDAS}")
            for phi in PHIS:
                r = [x for x in out["grid"] if x["structure"] == s and x["objective"] == o and x["phi"] == phi]
                print(f"  {phi:4}  " + " ".join(f"{x['gain_points']['reorder']:6.1f}" for x in r), "   ", [x["largest_gain"][:12] for x in r])
    for x in out["same_phi_same_lambda_different_sizes"]:
        print(x["phi"], x["lambda"], {k: round(v, 1) for k, v in x["reorder_gain_points"].items()}, round(x["spread_points"], 1))
    for x in out["retention_sensitivity"]:
        print(x)
