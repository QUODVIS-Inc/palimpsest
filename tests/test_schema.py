import copy

from palimpsest.schema import RESULT_SCHEMA, validate

BASE = {
    "version": "0.4.0", "track": "integrity", "result_schema": RESULT_SCHEMA, "scenario_schema": "palimpsest.scenario/1",
    "args": {}, "scenarios": [],
    "cells": [{"scenario": s, "scheme": k, "advisory_lead": 0,
               "metrics": {"frr_w10": 0, "frr_w30": 0.1, "unsafe_w10": 0, "unsafe_w30": 0, "pre_far": 0, "pre_frr": 0,
                           "ops_per_record": 1, "evidence_bytes_final": 10}}
              for s in ("a", "b") for k in ("x", "y")],
}


def test_valid():
    assert validate(BASE) == []


def test_old_files_without_schema_fields():
    d = copy.deepcopy(BASE)
    for k in ("track", "result_schema", "scenario_schema", "scenarios"):
        d.pop(k)
    assert validate(d) == []


def test_catches_range_duplicate_grid_and_unknown_schema():
    d = copy.deepcopy(BASE)
    d["cells"][0]["metrics"]["frr_w30"] = 1.5
    assert any("outside" in e for e in validate(d))
    d = copy.deepcopy(BASE)
    d["cells"].append(copy.deepcopy(d["cells"][0]))
    assert any("duplicate" in e for e in validate(d))
    d = copy.deepcopy(BASE)
    d["cells"].pop()
    assert any("incomplete grid" in e for e in validate(d))
    d = copy.deepcopy(BASE)
    d["result_schema"] = "palimpsest.result/9"
    assert validate(d) == ["unknown result schema palimpsest.result/9"]
