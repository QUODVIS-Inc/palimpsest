#!/usr/bin/env python3
"""PAL-32: information-set audit for renewal ordering. Writes results/pal32.json.

    python scripts/pal32.py

Exploratory, on the 400 PAL-31 archives. Information sets are called OBS-0..OBS-5 (I1..I5 are theorem numbers here).

  OBS-0  creation time and whether retention has ended now
  OBS-1  + object size
  OBS-2  retention end, no size
  OBS-3  size and retention end, no break-time distribution
  OBS-4  size, retention end, and an estimated break-time distribution (a sample of break times)
  OBS-5  the realised break time (clairvoyant reference)

One policy class carries all of OBS-0..OBS-4: skip expired records, otherwise process in increasing order of
size_hat / weight_hat, ties by creation time. Only what is substituted for size_hat and weight_hat changes.
No policy receives a test break time.
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal31  # noqa: E402

SEED, DRAWS, RESAMPLES = 32, 5, 10_000
MODELS = ("record", "byte")


def ratio_order(size_hat, weight_hat, created):
    with np.errstate(divide="ignore"):
        key = np.where(weight_hat > 0, size_hat / np.where(weight_hat > 0, weight_hat, 1.0), np.inf)
    return np.lexsort((created, key))


def information_orders(a):
    """OBS-0..OBS-3. These take no break-time sample at all."""
    one = np.ones(pal31.N)
    return {"OBS-0": ratio_order(one, one, a["created"]), "OBS-1": ratio_order(a["size"], one, a["created"]),
            "OBS-2": ratio_order(one, a["expiry"], a["created"]), "OBS-3": ratio_order(a["size"], a["expiry"], a["created"])}


def distribution_order(a, sample):
    prob = (a["expiry"][:, None] > sample[None, :]).mean(axis=1)
    return ratio_order(a["size"], prob, a["created"])


def median_deadline(a, sample):
    return np.lexsort((a["size"], ~(a["expiry"] > np.median(sample))))


def break_sample(kind, n, w, rng):
    if kind == "correct":
        return rng.uniform(0.5 * w, 1.5 * w, n)
    if kind == "optimistic":
        return 1.5 * rng.uniform(0.5 * w, 1.5 * w, n)
    if kind == "pessimistic":
        return rng.uniform(0.5 * w, 1.5 * w, n) / 1.5
    if kind == "wrong-shape":
        return rng.exponential(w, n)
    raise ValueError(kind)


CONDITIONS = (  # name, kind, sample size, train and test from the same distribution?
    ("1 correct, n=400", "correct", 400, True), ("2 optimistic (breaks believed 1.5x later), n=400", "optimistic", 400, False),
    ("3 pessimistic (breaks believed 1.5x earlier), n=400", "pessimistic", 400, False),
    ("4 wrong shape (exponential, same mean), n=400", "wrong-shape", 400, False),
    ("6a limited sample, correct, n=3", "correct", 3, True), ("6b limited sample, correct, n=10", "correct", 10, True),
    ("6c limited sample, correct, n=40", "correct", 40, True))


def utility(model, order, a):
    c = pal31.commits(model, order, a["size"], a["expiry"], skip_expired=True)
    return float(np.nanmean(pal31.continuity(c, a["expiry"], a["test"])))


def contrast(x, rng):
    idx = rng.integers(0, len(x), (RESAMPLES, len(x)))
    lo, hi = np.percentile(x[idx].mean(axis=1), [2.5, 97.5])
    return {"mean_points": 100 * float(x.mean()), "ci95_points": [100 * float(lo), 100 * float(hi)],
            "median_points": 100 * float(np.median(x)), "share_below_minus_1_point": float((x < -.01).mean()),
            "worst_points": 100 * float(x.min())}


def main():
    g = np.random.default_rng(pal31.SEED)
    archives = [pal31.archive(g) for _ in range(pal31.ARCHIVES)]
    out = {"archives": len(archives), "seed": SEED, "draws_per_archive_and_condition": DRAWS, "models": {}}
    for m in MODELS:
        u = {}
        for i, a in enumerate(archives):
            row = {k: utility(m, o, a) for k, o in information_orders(a).items()}
            row["newest-live-first"] = utility(m, np.argsort(-a["created"], kind="stable"), a)
            row["random-live"] = utility(m, a["perm"], a)
            row["OBS-5 offline"] = float(np.nanmean(pal31.offline(m, a["size"], a["expiry"], a["test"])))
            w = pal31.PASS / a["lambda"]
            for c, (name, kind, n, _) in enumerate(CONDITIONS):
                rng = np.random.default_rng([SEED, i, c])
                samples = [break_sample(kind, n, w, rng) for _ in range(DRAWS)]
                row[f"cost-aware | {name}"] = np.mean([utility(m, distribution_order(a, s), a) for s in samples])
                row[f"median-deadline | {name}"] = np.mean([utility(m, median_deadline(a, s), a) for s in samples])
            for k, v in row.items():
                u.setdefault(k, []).append(v)
        u = {k: np.array(v) for k, v in u.items()}
        rng = np.random.default_rng(SEED + 1)
        res = {"mean_utility": {k: float(v.mean()) for k, v in u.items()},
               "conditions": [{"condition": name, "train_test_same_distribution": same,
                               "cost_aware_minus_OBS3": contrast(u[f"cost-aware | {name}"] - u["OBS-3"], rng),
                               "median_deadline_minus_OBS3": contrast(u[f"median-deadline | {name}"] - u["OBS-3"], rng)}
                              for name, _, _, same in CONDITIONS],
               "condition_5_no_distribution": {"policy": "OBS-3", "mean_utility": float(u["OBS-3"].mean())},
               "value": {"size, without retention: OBS-1 - OBS-0": contrast(u["OBS-1"] - u["OBS-0"], rng),
                         "size, given retention: OBS-3 - OBS-2": contrast(u["OBS-3"] - u["OBS-2"], rng),
                         "retention, without size: OBS-2 - OBS-0": contrast(u["OBS-2"] - u["OBS-0"], rng),
                         "retention, given size: OBS-3 - OBS-1": contrast(u["OBS-3"] - u["OBS-1"], rng),
                         "distribution, correct: OBS-4 - OBS-3": contrast(u["cost-aware | 1 correct, n=400"] - u["OBS-3"], rng),
                         "clairvoyance: OBS-5 - OBS-4": contrast(u["OBS-5 offline"] - u["cost-aware | 1 correct, n=400"], rng)}}
        out["models"][m] = res
        print(f"==== {m}")
        for k, v in res["mean_utility"].items():
            print(f"  {100 * v:6.2f}  {k}")
        for k, v in res["value"].items():
            print(f"  {v['mean_points']:6.2f} [{v['ci95_points'][0]:6.2f},{v['ci95_points'][1]:6.2f}]  {k}")
        for c in res["conditions"]:
            for key in ("cost_aware_minus_OBS3", "median_deadline_minus_OBS3"):
                v = c[key]
                print(f"  {v['mean_points']:6.2f} [{v['ci95_points'][0]:6.2f},{v['ci95_points'][1]:6.2f}]  {c['condition']}  {key}")
    (ROOT / "results" / "pal32.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
