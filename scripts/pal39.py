#!/usr/bin/env python3
"""PAL-39 (exploratory): Experiment C, observed sizes and physical seconds with no renormalisation. Writes results/pal39.json."""
import numpy as np

import regime as R

DAY = 86400.0
WINDOWS = {"1h": 3600., "1d": DAY, "7d": 7 * DAY, "30d": 30 * DAY, "90d": 90 * DAY, "365d": 365 * DAY}
EXTRAPOLATED = (1e6, 1e7, 1e8, 1e9)
RESAMPLES = 20


def populations(sizes):
    yield "observed", len(sizes), [sizes]
    rng = np.random.default_rng(39)
    draws = [sizes[rng.integers(0, len(sizes), len(sizes))] for _ in range(RESAMPLES)]
    for n in EXTRAPOLATED:
        yield "extrapolated", n, draws


def cell(size_sets, n, a, b, window):
    """Each entry of size_sets is len(size) blocks; a block stands for n / len(size) objects of that size."""
    lef, small, full, phi = [], [], [], []
    for size in size_sets:
        t = (a + b * size) * (n / len(size))
        w = np.ones(len(size))
        lef.append(R.utility(R.commit_times(R.lef_order(len(size)), t), w, window))
        small.append(R.utility(R.commit_times(R.smallest(size), t), w, window))
        full.append(t.sum())
        phi.append(b * size.sum() / (a + b * size).sum())
    gain = 100 * (np.array(small) - np.array(lef))
    f = float(np.mean(full))
    return {"full_pass_s": f, "lambda": f / window, "phi": float(np.mean(phi)),
            "u1_lef": float(np.mean(lef)), "u1_smallest": float(np.mean(small)),
            "gain_points": float(gain.mean()), "gain_min": float(gain.min()), "gain_max": float(gain.max()),
            "whole_archive_done_before_earliest_break": bool(max(full) < 0.5 * window),
            "whole_archive_cannot_finish_before_latest_break": bool(min(full) > 1.5 * window)}


def run():
    sizes, _ = R.load()
    out = {"experiment": "C", "structure": "G1", "retention": "non-binding", "exogenous": [], "derived": [], "measurement_error": []}
    for name, (a, b) in R.profiles().items():
        for kind, n, sets in populations(sizes):
            total = float(np.mean([s.sum() for s in sets]) * n / len(sizes))
            for wname, window in WINDOWS.items():
                out["exogenous"].append({"profile": name, "population": kind, "objects": float(n), "terabytes": total / 1e12,
                                         "window": wname, **cell(sets, n, a, b, window)})
        for lam in (.5, 1., 2., 4.):
            window = float((a + b * sizes).sum() / lam)
            out["derived"].append({"profile": name, "population": "observed", "window_s": window,
                                   **cell([sizes], len(sizes), a, b, window)})
        for ka in (.5, 1., 2.):
            for kb in (.5, 1., 2.):
                for wname in ("1d", "7d", "30d"):
                    sets = next(s for k, n, s in populations(sizes) if n == 1e8)
                    out["measurement_error"].append({"profile": name, "a_factor": ka, "b_factor": kb, "objects": 1e8,
                                                     "window": wname, **cell(sets, 1e8, ka * a, kb * b, WINDOWS[wname])})
    return out


if __name__ == "__main__":
    out = run()
    R.save("pal39", out)
    for c in out["exogenous"]:
        print(f"{c['profile']:>12} {c['objects']:8.3g} {c['window']:>5} lam {c['lambda']:10.3g} phi {c['phi']:.2f} LEF {100*c['u1_lef']:6.2f} gain {c['gain_points']:6.2f}")
    for c in out["derived"]:
        print("derived", c["profile"], round(c["lambda"], 2), round(c["phi"], 2), round(100 * c["u1_lef"], 2), round(c["gain_points"], 2))
