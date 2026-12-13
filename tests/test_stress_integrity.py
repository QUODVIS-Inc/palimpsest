"""Integrity stress sets: complete deterministic grid, correct parsing, worst-case threshold."""
from palimpsest import stress_integrity as si
from palimpsest.algs import ECDSA, MLDSA
from palimpsest.model import H1


def test_grid_complete_and_unique():
    g = si.grid()
    assert len(g) == len(si.FAMILIES) * len(si.Z_GRID) * len(si.LEADS) * len(si.CAPACITIES) * len(si.TSA_LAGS)
    assert len({s.name for s in g}) == len(g)
    for s in g:
        fam, z = si._parse(s.name)
        b, h = si._breaks(fam, z)
        assert s.break_years == b and s.hash_breaks == h
        assert s.verifier_margin == 0


def test_families():
    assert si._breaks("quantum+pq-flaw", 8) == ({ECDSA: 8, MLDSA: 18}, {})
    assert si._breaks("hash", 8) == ({}, {H1: 8})


def test_supervisory_fixed():
    assert [s.name for s in si.supervisory()] == ["isup-baseline", "isup-adverse", "isup-severely-adverse",
                                                  "isup-exploratory-pq-flaw"]


def test_safe_from_is_worst_case():
    cells = []
    for s in si.grid():
        fam, z = si._parse(s.name)
        bad = fam == "quantum" and z < 10 and s.advisory_lead == -3
        cells.append({"scheme": "x", "scenario": s.name, "advisory_lead": s.advisory_lead,
                      "metrics": {"unsafe_w30": 0.2 if bad else 0.0, "pre_far": 0.0, "pre_frr": 0.0,
                                  "frr_w30": 0.1, "ops_per_record": 1.0}})
    for s in si.supervisory():
        cells.append({"scheme": "x", "scenario": s.name,
                      "metrics": {"unsafe_w30": 0.0, "pre_far": 0.0, "pre_frr": 0.0, "frr_w30": 0.0,
                                  "ops_per_record": 1.0}})
    r = si.summarize({"cells": cells})["x"]
    assert r["safe_from"]["quantum"] == 10 and r["safe_from"]["hash"] == si.Z_GRID[0]
    assert abs(r["kept_mean"]["quantum"] - 0.9) < 1e-9
    assert set(r["kept_by_lead"]) == set(si.LEADS)
