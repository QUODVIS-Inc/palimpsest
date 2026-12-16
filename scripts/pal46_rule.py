#!/usr/bin/env python3
"""The recommendation rule of the PAL-46 protocol draft, as a pure function. NOT an experiment.

Nothing here evaluates the rule on any workload. It exists so that the rule can be reviewed and then frozen by commit
hash before a confirmation run is authorised. Specification: docs/CONFIRMATION_PROTOCOL_DRAFT.md.
The lookup table is the development grid in results/pal45.json.
"""
import json
import math
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
ACTIONS = ("no change", "reorder", "start 25% earlier", "overhead x1/2", "bandwidth x2")   # also the tie-break order
STRUCTURES = ("G1", "G2", "G3:1000", "G4")
MIN_GAIN_POINTS = 1.0
LAMBDA_FACTORS = (.5, 1., 2.)
MAX_MISSING_SHARE = .01


def estimate_phi(sizes, a_hat, b_hat):
    """Share of predicted processing time that scales with size."""
    variable = b_hat * float(np.sum(sizes))
    return variable / (len(sizes) * a_hat + variable)


def estimate_lambda(sizes, a_hat, b_hat, window_s):
    """Predicted full pass over declared window."""
    return (len(sizes) * a_hat + b_hat * float(np.sum(sizes))) / window_s


def gini(sizes):
    """Size-dispersion measure: Gini coefficient of object sizes."""
    s = np.sort(np.asarray(sizes, dtype=float))
    n = len(s)
    return float((2 * np.arange(1, n + 1) - n - 1) @ s / (n * s.sum()))


def load_table():
    grid = json.loads((ROOT / "results" / "pal45.json").read_text())["grid"]
    return [c for c in grid if c["objective"] == "U1"]


def lookup(table, structure, phi, lam):
    """Gains of the nearest development cell: nearest phi, then nearest log(lambda); ties go to the smaller value."""
    cells = [c for c in table if c["structure"] == structure]
    cell = min(cells, key=lambda c: (abs(c["phi"] - phi), c["phi"], abs(math.log(c["lambda"] / lam)), c["lambda"]))
    return {"no change": 0., **cell["gain_points"]}


def recommend(sizes, a_hat, b_hat, window_s, structure, available, dev_gini, table=None):
    """Return (action, reason).

    sizes: object sizes, NaN where unknown. a_hat, b_hat: fitted seconds per object and per byte. window_s: the
    operator's declared window. available: set of actions that can actually be taken ("no change" is always added).
    dev_gini: (min, max) size Gini for which the table is considered applicable, frozen in the protocol.
    """
    sizes = np.asarray(sizes, dtype=float)
    unknown = set(available) - set(ACTIONS)
    if unknown:
        raise ValueError(f"unknown actions: {sorted(unknown)}")
    if structure not in STRUCTURES:
        return "no change", "fallback: commitment structure unknown"
    scalars = (a_hat, b_hat, window_s)
    if any(x is None or not math.isfinite(x) for x in scalars) or a_hat < 0 or b_hat < 0 or a_hat + b_hat <= 0 or window_s <= 0:
        return "no change", "fallback: cost coefficients or window missing"
    if len(sizes) == 0 or np.isnan(sizes).mean() > MAX_MISSING_SHARE:
        return "no change", "fallback: too many object sizes missing"
    known = sizes[~np.isnan(sizes)]
    if known.sum() <= 0 or not dev_gini[0] <= gini(known) <= dev_gini[1]:
        return "no change", "fallback: size dispersion outside the development range"
    table = load_table() if table is None else table
    phi, lam = estimate_phi(known, a_hat, b_hat), estimate_lambda(known, a_hat, b_hat, window_s)
    gains = [lookup(table, structure, phi, lam * f) for f in LAMBDA_FACTORS]
    allowed = [x for x in ACTIONS if x == "no change" or x in available]
    worst = {x: min(g[x] for g in gains) for x in allowed}
    best = max(worst.values())
    if best < MIN_GAIN_POINTS:
        return "no change", "no available action gains 1 point in the worst of the three lambda scenarios"
    action = next(x for x in allowed if worst[x] >= best - 1e-9)
    return action, f"maximin over lambda x {LAMBDA_FACTORS}: {worst[action]:.2f} points"
