"""Shared pieces of the Directive 5.3 experiments (PAL-39 to PAL-45). Definitions: docs/DIRECTIVE53_DESIGN.md."""
import csv
import json
import math
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
QUANTILES = 401
GRID = 0.5 + (np.arange(QUANTILES) + 0.5) / QUANTILES      # break times in units of W: z ~ U(0.5 W, 1.5 W)


def profiles():
    m = json.loads((ROOT / "results" / "pal25.json").read_text())["time_models"]["read_hash_page_drop"]
    return {"host": (m["a_s"], m["b_s_per_byte"]), "remote": (.020, 1 / 100e6), "high-latency": (.200, 1 / 200e6)}


def load():
    """Observed sizes and the anonymised project label (as 0..P-1) of each file."""
    with open(ROOT / "data" / "pypi_sample" / "files.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    size = np.array([float(r["size_bytes"]) for r in rows])
    _, project = np.unique(np.array([r["project"] for r in rows]), return_inverse=True)
    return size, project


def tie_free(size):
    """Ranks of the sizes with ties broken by position.

    pal31_calibrated.deadlines ranks sizes with numpy's default sort, whose order among equal sizes depends on the CPU.
    Passing it these ranks instead of the sizes gives the same deadlines on every machine."""
    return np.argsort(np.argsort(size, kind="stable"))


def lef_order(n, seed=53):
    """Latest-expiration-first when retention ends are independent of size."""
    return np.argsort(-np.random.default_rng(seed).uniform(.5, 20., n), kind="stable")


def smallest(size):
    return np.argsort(size, kind="stable")


def commit_times(order, t, structure="G1", tau=0.0, group=None):
    """Commit time of every object, no skipping. structure: G1, G2 (needs group, order must be contiguous), G3:<B>, G4."""
    done = np.cumsum(t[order])
    n = len(order)
    if structure == "G1":
        last = np.arange(n)
        unit = last
    elif structure == "G4":
        unit = np.zeros(n, dtype=int)
        last = np.array([n - 1])
    elif structure.startswith("G3:"):
        b = int(structure[3:])
        unit = np.arange(n) // b
        last = np.minimum((np.arange(unit[-1] + 1) + 1) * b, n) - 1
    elif structure == "G2":
        g = group[order]
        new = np.r_[True, g[1:] != g[:-1]]
        unit = np.cumsum(new) - 1
        if unit[-1] + 1 != len(np.unique(g)):
            raise ValueError("G2 needs an order in which every group is contiguous")
        last = np.r_[np.flatnonzero(new)[1:], n] - 1
    else:
        raise ValueError(structure)
    end = done[last]
    end[-1] = math.fsum(t)                                  # the full pass does not depend on the order, not even in rounding
    at = end + tau * np.arange(1, len(last) + 1)            # units are closed one after another, each costing tau
    out = np.empty(n)
    out[order] = at[unit]
    return out


def utility(commit, weight, window):
    """Mean over the break-time grid of the weight share with commit time strictly before the break."""
    idx = np.argsort(commit, kind="stable")
    cum = np.r_[0., np.cumsum(weight[idx])]
    return float(cum[np.searchsorted(commit[idx], GRID * window, side="left")].mean() / cum[-1])


def contiguous(group, group_key, within_key):
    """Order that keeps groups together: groups by ascending group_key, members by ascending within_key."""
    return np.lexsort((within_key, group, group_key[group]))


def gantt_skip(order, t, expiry):
    """G1 commit times when an object whose retention has ended is skipped on arrival at the head of the queue."""
    out = np.full(len(t), np.inf)
    clock = 0.0
    for j, tj, e in zip(order.tolist(), t[order].tolist(), expiry[order].tolist()):
        if e <= clock:
            continue
        clock += tj
        out[j] = clock
    return out


def save(name, out):
    (ROOT / "results" / f"{name}.json").write_text(json.dumps(out, indent=1) + "\n")
