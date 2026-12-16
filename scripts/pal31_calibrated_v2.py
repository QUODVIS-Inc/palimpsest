#!/usr/bin/env python3
"""The calibrated PAL-31 re-evaluation with deterministic tie-breaking (PAL-50). Writes results/pal31_calibrated_v2.json.

The only change from scripts/pal31_calibrated.py: in scenarios B and C, deadlines are assigned by the rank of the file
size, and equal sizes are ranked by their position instead of by numpy's unstable sort, whose tie order depends on the
CPU's instruction set. Streams, seeds, cells and output schema are the same. results/pal31_calibrated.json is kept as
the historical file; use this one for anything new.
"""
import json

import pal31_calibrated as C
import regime as R

_historical = C.deadlines


def deadlines(rng, scenario, size, kind):
    return _historical(rng, scenario, R.tie_free(size), kind)


def run():
    C.deadlines = deadlines
    try:
        return C.run()
    finally:
        C.deadlines = _historical


if __name__ == "__main__":
    (C.ROOT / "results" / "pal31_calibrated_v2.json").write_text(json.dumps(run(), indent=1) + "\n")
