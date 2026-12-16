#!/usr/bin/env python3
"""PAL-38 (exploratory): value of information and value of per-archive selection. Writes results/pal38.json.

The best fixed policy is selected on development archives (seed 3801) and only then evaluated on the PAL-31 archives
(seed 31). Nothing is selected on the evaluation archives except the rows explicitly labelled clairvoyant.
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pal31  # noqa: E402

DEV_SEED, BOOT_SEED, BOOTS = 3801, 38, 10000
SIZE_FREE = ("oldest-first", "oldest-live-first", "newest-live-first", "earliest-expiration-first",
             "latest-expiration-first", "random-live")


def studies(seed, n):
    rng = np.random.default_rng(seed)
    archives = [pal31.archive(rng) for _ in range(n)]
    return [pal31.study(a) for a in archives]


def ci(d, rng):
    d = 100 * np.asarray(d)
    boots = d[rng.integers(0, len(d), (BOOTS, len(d)))].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"mean_points": float(d.mean()), "ci95_points": [float(lo), float(hi)],
            "p95_points": float(np.quantile(d, .95)), "max_points": float(d.max()), "min_points": float(d.min())}


def run(n_archives=pal31.ARCHIVES):
    dev, ev = studies(DEV_SEED, n_archives), studies(pal31.SEED, n_archives)
    rng = np.random.default_rng(BOOT_SEED)
    free = [pal31.ORDERS.index(o) for o in SIZE_FREE]
    out = {"data": "synthetic", "development_seed": DEV_SEED, "evaluation_seed": pal31.SEED, "archives": n_archives,
           "label": "policy-class-specific improvement: every value is relative to the nine orders of PAL-31",
           "models": {}}
    for m in pal31.MODELS:
        dev_u = np.array([r["test_u"][m] for r in dev])
        U = np.array([r["test_u"][m] for r in ev])
        mean_dev = dev_u.mean(axis=0)
        k_all = int(mean_dev.argmax())
        k_free = free[int(mean_dev[free].argmax())]
        matched = np.array([r["test_u"][m][r["choice"][m]] for r in ev])
        matched_free = np.array([U[i][free[int(np.argmax(np.round(np.array(r["train_u"][m])[free], 12)))]]
                                 for i, r in enumerate(ev)])
        out["models"][m] = {
            "best_fixed_on_development": pal31.ORDERS[k_all],
            "best_size_free_fixed_on_development": pal31.ORDERS[k_free],
            "utility": {"best_fixed": float(U[:, k_all].mean()), "best_size_free_fixed": float(U[:, k_free].mean()),
                        "matched_selector": float(matched.mean()),
                        "matched_selector_size_free": float(matched_free.mean()),
                        "clairvoyant_selection_within_class": float(U.max(axis=1).mean())},
            "V_size_fixed": ci(U[:, k_all] - U[:, k_free], rng),
            "V_size_with_selection": ci(matched - matched_free, rng),
            "V_selection": ci(matched - U[:, k_all], rng),
            "clairvoyant_selection_minus_matched": ci(U.max(axis=1) - matched, rng),
        }
    out["retention_and_distribution_values_from"] = "results/pal32.json (same evaluation archives, ratio-rule class)"
    return out


def main():
    out = run()
    (ROOT / "results" / "pal38.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
