#!/usr/bin/env python3
"""PAL-36: false-safe and prediction-error audit of the PAL-31 run. Writes results/pal36.json.

    python scripts/pal36.py

"Safe" means at-risk continuity >= 95%, as in PAL-31. Two questions are kept apart:

  A  conditional on the realised break time: given z, does model P say the chosen order is safe at z?
  B  ex ante: using only what the planner has (model P and its 40 training break times), is the chosen order declared
     safe (mean training continuity under P >= 95%)? The declaration is then compared with each test break time under E.

Rates are archive-weighted: each archive contributes the share of its own test break times in each cell, so an archive
is the unit. A rate whose denominator is zero is null, never 0.
"""
import itertools
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal31  # noqa: E402

SAFE = 0.95


def rates(cells):
    """cells: (n_archives, 4) shares of predicted-safe&safe, predicted-safe&unsafe, predicted-unsafe&safe, predicted-unsafe&unsafe."""
    ss, su, us, uu = cells.mean(axis=0)
    div = lambda a, b: float(a / b) if b > 0 else None  # noqa: E731
    return {"joint_false_safe": float(su), "p_unsafe_given_predicted_safe": div(su, ss + su),
            "p_predicted_safe_given_unsafe": div(su, su + uu), "p_predicted_unsafe_given_safe": div(us, ss + us),
            "share_predicted_safe": float(ss + su), "share_actually_unsafe": float(su + uu)}


def cells(pred_safe, actual_safe):
    return np.array([(pred_safe & actual_safe).mean(), (pred_safe & ~actual_safe).mean(),
                     (~pred_safe & actual_safe).mean(), (~pred_safe & ~actual_safe).mean()])


def main():
    rng = np.random.default_rng(pal31.SEED)
    archives = [pal31.archive(rng) for _ in range(pal31.ARCHIVES)]
    res = [pal31.study(a) for a in archives]
    out = {"safe_threshold": SAFE, "archives": len(res), "pairs": [], "examples": {}}
    for P, E in itertools.product(pal31.MODELS, pal31.MODELS):
        ca, cb, n = [], [], {"A": np.zeros(4, int), "B": np.zeros(4, int)}
        per = {"abs_diff_of_means": [], "mean_abs_per_scenario": [], "signed_bias": [], "regret": [], "ex_ante_abs_error": []}
        for r in res:
            k, ke, v = r["choice"][P], r["choice"][E], r["valid"]
            up, ue = r["series"][P][k][v], r["series"][E][k][v]
            order_train = r["train_u"][P][k]
            actual = ue >= SAFE
            a_, b_ = cells(up >= SAFE, actual), cells(np.full(len(ue), order_train >= SAFE), actual)
            ca.append(a_), cb.append(b_)
            n["A"] += np.rint(a_ * len(ue)).astype(int)
            n["B"] += np.rint(b_ * len(ue)).astype(int)
            per["abs_diff_of_means"].append(abs(up.mean() - ue.mean()))
            per["mean_abs_per_scenario"].append(np.abs(up - ue).mean())
            per["signed_bias"].append((up - ue).mean())
            per["regret"].append(r["test_u"][E][ke] - r["test_u"][E][k])
            per["ex_ante_abs_error"].append(abs(order_train - ue.mean()))
        row = {"planning": P, "evaluation": E}
        for key, c in (("A", ca), ("B", cb)):
            ss, su, us, uu = (int(x) for x in n[key])
            row[key] = {**rates(np.array(c)), "counts": {"scenarios": ss + su + us + uu, "predicted_safe": ss + su, "actually_unsafe": su + uu}}
        row["error_points"] = {k: 100 * float(np.mean(x)) for k, x in per.items()}
        out["pairs"].append(row)
        if P != E:
            err, reg = np.array(per["mean_abs_per_scenario"]), np.array(per["regret"])
            ex = {}
            live = np.flatnonzero([a["lambda"] != 0.5 for a in archives])   # saturated archives have nothing to show
            large = live[err[live] >= np.quantile(err[live], .75)]
            for name, i in (("largest_regret_minus_error", live[np.argmax((reg - err)[live])]),
                            ("large_error_small_regret", large[np.lexsort((-err[large], np.round(reg[large], 12)))[0]])):
                ex[name] = {"archive": int(i), **{f: archives[i][f] for f in ("sigma", "correlation", "lambda")},
                            "chosen_under_P": pal31.ORDERS[res[i]["choice"][P]], "chosen_under_E": pal31.ORDERS[res[i]["choice"][E]],
                            "mean_abs_prediction_error_points": 100 * float(err[i]), "regret_points": 100 * float(reg[i])}
            ex["spearman_error_vs_regret"] = spearman(err, reg)
            out["examples"][f"{P}->{E}"] = ex
    (ROOT / "results" / "pal36.json").write_text(json.dumps(out, indent=1) + "\n")
    f = lambda x: "  undef" if x is None else f"{x:7.3f}"  # noqa: E731
    for r in out["pairs"]:
        for key in "AB":
            x = r[key]
            print(r["planning"], "->", r["evaluation"], key, "joint", f(x["joint_false_safe"]), "P(u|ps)", f(x["p_unsafe_given_predicted_safe"]),
                  "P(ps|u)", f(x["p_predicted_safe_given_unsafe"]), "P(pu|s)", f(x["p_predicted_unsafe_given_safe"]), x["counts"])
        print("   ", {k: round(v, 2) for k, v in r["error_points"].items()})
    for k, v in out["examples"].items():
        print(k, json.dumps(v))


def spearman(a, b):
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return None
    rank = lambda x: np.unique(x, return_inverse=True)[1].astype(float)  # noqa: E731

    def avg_rank(x):
        order = np.argsort(x, kind="stable")
        r = np.empty(len(x))
        r[order] = np.arange(len(x))
        inv = rank(x).astype(int)
        return (np.bincount(inv, r) / np.bincount(inv))[inv]
    return float(np.corrcoef(avg_rank(np.round(a, 12)), avg_rank(np.round(b, 12)))[0, 1])


if __name__ == "__main__":
    main()
