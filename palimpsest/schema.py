"""Versioned formats. Anything that reads or writes run files, scenarios or schemes checks these.

  API_VERSION       the scheme interface (palimpsest.api for integrity, palimpsest.conf.ConfScheme for confidentiality)
  SCENARIO_SCHEMA   the scenario description (fields of model.Scenario, conf.ConfScenario and packs.Pack)
  RESULT_SCHEMA     the run file layout (top-level keys and per-cell metrics, below)

A change that removes or renames a field, or changes what a metric means, raises the major number. Adding a
field raises nothing: readers ignore keys they do not know. Run files written before 0.4.0 carry no schema
fields; `validate` treats them as palimpsest.result/0 and checks only what that version had.

    python -m palimpsest.schema results/dev.json results/conf_dev_medical-jp.json
"""
import json
import sys

API_VERSION = "1"
SCENARIO_SCHEMA = "palimpsest.scenario/1"
RESULT_SCHEMA = "palimpsest.result/1"
TRACKS = ("integrity", "confidentiality")

CELL_KEYS = {
    "integrity": ("scenario", "scheme", "advisory_lead"),
    "confidentiality": ("scenario", "scheme", "pack"),
}
METRICS = {   # name -> (low, high); None = unbounded or may be null
    "integrity": {"frr_w10": (0, 1), "frr_w30": (0, 1), "unsafe_w10": (0, 1), "unsafe_w30": (0, 1),
                  "pre_far": (0, 1), "pre_frr": (0, 1), "ops_per_record": (0, None),
                  "evidence_bytes_final": (0, None)},
    "confidentiality": {"exposed_share": (0, 1), "exposed_transit": (0, 1), "exposed_backup": (0, 1),
                        "owner_availability": (0, 1), "wrap_bytes_per_record": (0, None),
                        "kem_ops_per_record": (0, None)},
}


def validate(d):
    """Return a list of problems (empty if the run file is well formed)."""
    errs = []
    schema = d.get("result_schema", "palimpsest.result/0")
    track = d.get("track", "integrity")
    if schema not in ("palimpsest.result/0", RESULT_SCHEMA):
        return [f"unknown result schema {schema}"]
    if track not in TRACKS:
        return [f"unknown track {track}"]
    for k in ("version", "args", "cells"):
        if k not in d:
            errs.append(f"missing top-level key {k}")
    if schema != "palimpsest.result/0":
        for k in ("scenario_schema", "scenarios"):
            if k not in d:
                errs.append(f"missing top-level key {k}")
    seen = set()
    for i, c in enumerate(d.get("cells", [])):
        key = tuple(c.get(k) for k in CELL_KEYS[track])
        if None in key:
            errs.append(f"cell {i}: missing one of {CELL_KEYS[track]}")
            continue
        if key in seen:
            errs.append(f"cell {i}: duplicate {key}")
        seen.add(key)
        m = c.get("metrics")
        if m is None:
            if not c.get("error"):
                errs.append(f"cell {i}: no metrics and no error")
            continue
        for name, (lo, hi) in METRICS[track].items():
            v = m.get(name)
            if v is None:
                errs.append(f"cell {i}: metric {name} missing")
            elif (lo is not None and v < lo) or (hi is not None and v > hi):
                errs.append(f"cell {i}: metric {name}={v} outside [{lo}, {hi}]")
    schemes = {c["scheme"] for c in d.get("cells", [])}
    items = {c["scenario"] if track == "confidentiality" else (c["scenario"], c["advisory_lead"]) for c in d.get("cells", [])}
    if len(seen) != len(schemes) * len(items):
        errs.append(f"incomplete grid: {len(seen)} cells for {len(schemes)} schemes x {len(items)} scenarios")
    return errs


if __name__ == "__main__":
    bad = 0
    for p in sys.argv[1:]:
        e = validate(json.load(open(p)))
        print(p, "ok" if not e else f"{len(e)} problems: " + "; ".join(e[:5]))
        bad += bool(e)
    sys.exit(1 if bad else 0)
