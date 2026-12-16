#!/usr/bin/env python3
"""PAL-25: summarize the PyPI size sample and fit the host time model.

Deterministic given data/pypi_sample/files.csv and
data/measurements/host_primitives.json. Performs no measurement.
"""

import csv
import json
import math
import pathlib
import statistics
from collections import Counter

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "pypi_sample" / "files.csv"
MEAS = ROOT / "data" / "measurements" / "host_primitives.json"
OUT = ROOT / "results" / "pal25.json"


def load_sample():
    with open(CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    return (np.array([int(r["size_bytes"]) for r in rows]),
            np.array([int(r["project"]) for r in rows]),
            [r["kind"] for r in rows])


def size_summary(sizes):
    s = np.sort(sizes)
    total = float(s.sum())
    pos = s[s > 0]
    logs = np.log(pos)
    n = len(s)

    def top_share(frac):
        return float(s[n - max(1, int(n * frac)):].sum() / total)

    return {"files": n, "total_bytes": int(total), "zero_byte": int((s == 0).sum()),
            "quantiles_bytes": {str(q): float(np.quantile(s, q)) for q in
                                (.01, .05, .25, .5, .75, .95, .99)},
            "mean_bytes": float(s.mean()), "max_bytes": int(s[-1]),
            "sd_log_size": float(logs.std()),
            "byte_share_top_1pct": top_share(.01),
            "byte_share_top_10pct": top_share(.10)}


def fit(samples, fit_sizes, held_out):
    """Least squares on relative error: minimise sum(((a + b s) / t - 1)^2)."""
    xs = np.array(fit_sizes, float)
    ts = np.array([samples[s] for s in fit_sizes])
    A = np.column_stack([1 / ts, xs / ts])
    (a, b), *_ = np.linalg.lstsq(A, np.ones(len(xs)), rcond=None)

    def errs(sizes):
        return {str(s): float((a + b * s) / samples[s] - 1) for s in sizes}

    out = errs(held_out)
    return {"a_s": float(a), "b_s_per_byte": float(b),
            "fit_relative_error": errs(fit_sizes),
            "held_out_relative_error": out,
            "held_out_median_abs": statistics.median(abs(v) for v in out.values()),
            "held_out_max_abs": max(abs(v) for v in out.values())}


def main():
    sizes, project, kinds = load_sample()
    per_project = Counter(project.tolist())
    counts = sorted(per_project.values(), reverse=True)
    bytes_by_project = np.bincount(project, weights=sizes)
    sample = {
        "all_files": size_summary(sizes),
        "by_kind": {k: size_summary(sizes[np.array([x == k for x in kinds])])
                    for k in sorted(set(kinds)) if kinds.count(k) >= 100},
        "projects_with_files": len(per_project),
        "file_share_top_10_projects": sum(counts[:10]) / len(sizes),
        "byte_share_top_10_projects":
            float(np.sort(bytes_by_project)[-10:].sum() / sizes.sum()),
        "one_largest_file_per_project": size_summary(np.array(
            [sizes[project == p].max() for p in sorted(per_project)])),
    }

    m = json.loads(MEAS.read_text())
    med = {}
    for r in m["single_file"]:
        med.setdefault(r["op"], {})[r["size_bytes"]] = r["median_s"]
    models = {op: fit(t, m["fit_sizes"], m["held_out_sizes"])
              for op, t in med.items()}
    big = max(m["fit_sizes"])
    throughput = {op: big / t[big] / 1e6 for op, t in med.items()}
    layout = {}
    for r in m["many_vs_few"]:
        mod = models[r["op"]]
        pred = r["files"] * (mod["a_s"] + mod["b_s_per_byte"] * r["size_bytes"])
        layout[f"{r['layout']}/{r['op']}"] = {
            "files": r["files"], "total_bytes": r["total_bytes"],
            "median_s": r["median_s"], "predicted_s": pred,
            "relative_error": pred / r["median_s"] - 1,
            "throughput_MB_s": r["total_bytes"] / r["median_s"] / 1e6}
    structures = [{"op": r["op"], "items": r["items"], "median_s": r["median_s"],
                   "per_item_us": r["median_s"] / r["items"] * 1e6, "cv": r["cv"]}
                  for r in m["structures"]]
    thr = {str(r["workers"]): r["median_s"] for r in m["threads"]}

    out = {"sample": sample, "time_models": models,
           "throughput_MB_s_at_largest_fit_size": throughput,
           "many_vs_few": layout, "structures": structures,
           "two_thread_hash_speedup": thr["1"] / thr["2"],
           "max_cv_single_file": max(r["cv"] for r in m["single_file"])}
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
