#!/usr/bin/env python3
"""PAL-31 (exploratory): cost of choosing a renewal order under the wrong resource model. Writes results/pal31.json.

    python scripts/pal31.py

The design is in docs/MODEL_MISSPECIFICATION.md section 1. All data are synthetic.
"""
import itertools
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SEED, ARCHIVES, N, PASS = 31, 400, 200, 4.0
TRAIN, TEST = 40, 400
BATCH, FIXED_SHARE, BATCH_PROC_SHARE = 20, 0.10, 0.50
MODELS = ("record", "byte", "batch")
ORDERS = ("oldest-first", "oldest-live-first", "newest-live-first", "earliest-expiration-first",
          "latest-expiration-first", "random-live", "smallest-live-first", "cost-aware", "median-deadline")


def durations(model, size):
    n = len(size)
    if model == "record":
        return np.full(n, PASS / n)
    if model == "byte":
        return FIXED_SHARE * PASS / n + (1 - FIXED_SHARE) * PASS * size / size.sum()
    return np.full(n, BATCH_PROC_SHARE * PASS / n)


def commits(model, order, size, expiry, skip_expired):
    """Commit time per record (inf if never processed), for a priority order. No break time is read."""
    p = durations(model, size)
    out = np.full(len(size), np.inf)
    t, batch = 0.0, []
    wait = (1 - BATCH_PROC_SHARE) * PASS / (len(size) / BATCH)
    for j in order:
        if skip_expired and expiry[j] <= t:
            continue
        t += p[j]
        if model == "batch":
            batch.append(j)
            if len(batch) == BATCH:
                t += wait
                out[batch] = t
                batch = []
        else:
            out[j] = t
    if batch:
        t += wait
        out[batch] = t
    return out


def make_order(name, rng_perm, size, created, expiry, train):
    idx = np.arange(len(size))
    if name in ("oldest-first", "oldest-live-first"):
        return idx[np.argsort(created, kind="stable")]
    if name == "newest-live-first":
        return idx[np.argsort(-created, kind="stable")]
    if name == "earliest-expiration-first":
        return idx[np.argsort(expiry, kind="stable")]
    if name == "latest-expiration-first":
        return idx[np.argsort(-expiry, kind="stable")]
    if name == "random-live":
        return rng_perm
    if name == "smallest-live-first":
        return idx[np.argsort(size, kind="stable")]
    if name == "cost-aware":
        prob = (expiry[:, None] > train[None, :]).mean(axis=1)
        with np.errstate(divide="ignore"):
            return idx[np.argsort(np.where(prob > 0, size / prob, np.inf), kind="stable")]
    if name == "median-deadline":
        risk = expiry > np.median(train)
        return np.lexsort((size, ~risk))
    raise ValueError(name)


def continuity(commit, expiry, zs):
    """At-risk continuity for each break time; nan where nothing is at risk. Scoring only."""
    risk = expiry[None, :] > zs[:, None]
    den = risk.sum(axis=1)
    num = (risk & (commit[None, :] < zs[:, None])).sum(axis=1)
    return np.where(den > 0, num / np.maximum(den, 1), np.nan)


def offline(model, size, expiry, zs):
    """Upper reference that knows z: at-risk records only, shortest first."""
    out = np.full(len(zs), np.nan)
    for i, z in enumerate(zs):
        risk = np.flatnonzero(expiry > z)
        if len(risk):
            order = risk[np.argsort(durations(model, size)[risk], kind="stable")]
            c = commits(model, order, size, expiry, skip_expired=False)
            out[i] = (c[order] < z).mean()
    return out


def archive(rng):
    sigma = float(rng.choice([0.5, 1.5]))
    corr = str(rng.choice(["negative", "none", "positive"]))
    lam = float(rng.choice([0.5, 1.0, 2.0, 4.0]))
    expiry = rng.uniform(0.5, 20.0, N)
    created = rng.uniform(-10.0, 0.0, N)
    size = rng.lognormal(0.0, sigma, N)
    if corr != "none":
        latent = np.argsort(np.argsort(expiry)) / N * (1 if corr == "positive" else -1) + rng.normal(0, 0.25, N)
        ranked = np.sort(size)
        size = ranked[np.argsort(np.argsort(latent))]
    w = PASS / lam
    return {"sigma": sigma, "correlation": corr, "lambda": lam, "size": size, "created": created, "expiry": expiry,
            "train": rng.uniform(0.5 * w, 1.5 * w, TRAIN), "test": rng.uniform(0.5 * w, 1.5 * w, TEST),
            "perm": rng.permutation(N)}


def study(a):
    """All per-archive quantities: train and test utility of every order under every model, and break-level series."""
    train_u = {m: [] for m in MODELS}
    test_series = {m: [] for m in MODELS}
    complete = {m: [] for m in MODELS}
    risk_last = None
    risk = a["expiry"][None, :] > a["test"][:, None]
    for name in ORDERS:
        order = make_order(name, a["perm"], a["size"], a["created"], a["expiry"], a["train"])
        for m in MODELS:
            c = commits(m, order, a["size"], a["expiry"], skip_expired=name != "oldest-first")
            train_u[m].append(np.nanmean(continuity(c, a["expiry"], a["train"])))
            test_series[m].append(continuity(c, a["expiry"], a["test"]))
            last = np.where(risk, c[None, :], -np.inf).max(axis=1)
            complete[m].append(last < a["test"])
    choice = {m: int(np.argmax(np.round(train_u[m], 12))) for m in MODELS}
    test_u = {m: np.array([np.nanmean(s) for s in test_series[m]]) for m in MODELS}
    off = {m: float(np.nanmean(offline(m, a["size"], a["expiry"], a["test"]))) for m in MODELS}
    return {"choice": choice, "train_u": train_u, "test_u": test_u, "series": test_series, "complete": complete, "offline": off,
            "valid": risk.any(axis=1)}


def summarise_delta(d, rng):
    d = np.asarray(d)
    boots = [rng.choice(d, len(d)).mean() for _ in range(4000)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"mean_points": 100 * d.mean(), "ci95_points": [100 * lo, 100 * hi], "median_points": 100 * float(np.median(d)),
            "share_loss_over_1_point": float((d > .01).mean()), "share_gain_over_1_point": float((d < -.01).mean()),
            "max_loss_points": 100 * d.max(), "min_points": 100 * d.min()}


def run(n_archives=ARCHIVES, seed=SEED):
    rng = np.random.default_rng(seed)
    archives = [archive(rng) for _ in range(n_archives)]
    res = [study(a) for a in archives]
    boot = np.random.default_rng(seed + 1)
    out = {"seed": seed, "archives": n_archives, "records_per_archive": N, "orders": list(ORDERS), "pairs": [],
           "by_evaluation_model": {}, "strata": [], "post_hoc_by_lambda": []}
    for P, E in itertools.product(MODELS, MODELS):
        d, err, fs, fv, rev, pairs = [], [], [], [], 0, 0
        for r in res:
            kp, ke = r["choice"][P], r["choice"][E]
            d.append(r["test_u"][E][ke] - r["test_u"][E][kp])
            err.append(abs(r["test_u"][P][kp] - r["test_u"][E][kp]))
            v = r["valid"]
            sp, se = r["series"][P][kp][v], r["series"][E][kp][v]
            fs.append(((sp >= .95) & (se < .95)).mean())
            fv.append((r["complete"][P][kp][v] & ~r["complete"][E][kp][v]).mean())
            for i, j in itertools.combinations(range(len(ORDERS)), 2):
                a_, b_ = r["test_u"][P][i] - r["test_u"][P][j], r["test_u"][E][i] - r["test_u"][E][j]
                if abs(a_) > .01 and abs(b_) > .01:
                    pairs += 1
                    rev += int((a_ > 0) != (b_ > 0))
        out["pairs"].append({"planning": P, "evaluation": E, "delta": summarise_delta(d, boot),
                             "mean_prediction_error_points": 100 * float(np.mean(err)),
                             "false_safe_rate": float(np.mean(fs)), "feasibility_violation_rate": float(np.mean(fv)),
                             "ranking_reversals": rev, "ranking_pairs_compared": pairs})
    ca, lef = ORDERS.index("cost-aware"), ORDERS.index("latest-expiration-first")
    for E in MODELS:
        best = np.array([r["test_u"][E].max() for r in res])
        matched = np.array([r["test_u"][E][r["choice"][E]] for r in res])
        counts = {o: 0 for o in ORDERS}
        for r in res:
            counts[ORDERS[r["choice"][E]]] += 1
        out["by_evaluation_model"][E] = {
            "matched_utility": float(matched.mean()), "in_class_regret_points": 100 * float((best - matched).mean()),
            "offline_optimum": float(np.mean([r["offline"][E] for r in res])),
            "gap_best_in_class_to_offline_points": 100 * float(np.mean([r["offline"][E] - b for r, b in zip(res, best)])),
            "always_cost_aware": float(np.mean([r["test_u"][E][ca] for r in res])),
            "always_latest_expiration_first": float(np.mean([r["test_u"][E][lef] for r in res])),
            "mean_utility_by_order": {o: float(np.mean([r["test_u"][E][i] for r in res])) for i, o in enumerate(ORDERS)},
            "chosen_by_matched_planner": counts}
    for sigma, corr in itertools.product((0.5, 1.5), ("negative", "none", "positive")):
        idx = [i for i, a in enumerate(archives) if a["sigma"] == sigma and a["correlation"] == corr]
        if not idx:
            continue
        d = [res[i]["test_u"]["byte"][res[i]["choice"]["byte"]] - res[i]["test_u"]["byte"][res[i]["choice"]["record"]] for i in idx]
        out["strata"].append({"sigma": sigma, "correlation": corr, "archives": len(idx),
                              "record_planner_in_byte_world": summarise_delta(d, boot)})
    for lam in (0.5, 1.0, 2.0, 4.0):       # added after seeing the first output; not part of the fixed design
        idx = [i for i, a in enumerate(archives) if a["lambda"] == lam]
        if not idx:
            continue
        d = [res[i]["test_u"]["byte"][res[i]["choice"]["byte"]] - res[i]["test_u"]["byte"][res[i]["choice"]["record"]] for i in idx]
        out["post_hoc_by_lambda"].append({"lambda": lam, "archives": len(idx), "record_planner_in_byte_world": summarise_delta(d, boot)})
    return out


def main():
    out = run()
    (ROOT / "results" / "pal31.json").write_text(json.dumps(out, indent=1) + "\n")
    for p in out["pairs"]:
        d = p["delta"]
        print(f"{p['planning']:>6} -> {p['evaluation']:<6} mean {d['mean_points']:6.2f} [{d['ci95_points'][0]:6.2f},{d['ci95_points'][1]:6.2f}] "
              f"med {d['median_points']:5.2f} loss {d['share_loss_over_1_point']:.3f} gain {d['share_gain_over_1_point']:.3f} max {d['max_loss_points']:6.2f} "
              f"| pred {p['mean_prediction_error_points']:5.2f} fs {p['false_safe_rate']:.3f} fv {p['feasibility_violation_rate']:.3f} rev {p['ranking_reversals']}/{p['ranking_pairs_compared']}")
    for E, v in out["by_evaluation_model"].items():
        print(E, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in v.items() if k != "mean_utility_by_order"})
        print("   ", {k: round(x, 3) for k, x in v["mean_utility_by_order"].items()})
    for s in out["strata"]:
        print(s["sigma"], s["correlation"], s["archives"], {k: (round(x, 2) if isinstance(x, float) else x) for k, x in s["record_planner_in_byte_world"].items()})


if __name__ == "__main__":
    main()
