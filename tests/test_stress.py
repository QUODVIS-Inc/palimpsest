"""Stress sets: the grid is complete and deterministic, the only prior is the published one, and the summary
reads the grid correctly."""
import math

import pytest

from palimpsest import stress
from palimpsest.conf import MLKEM, X25519


def test_grid_is_complete_and_named_uniquely():
    g = stress.grid("ledger-jp")
    assert len(g) == (len(stress.FAMILIES) * len(stress.Z_GRID) * len(stress.LEADS) * len(stress.CAPACITIES)
                      * len(stress.ADVERSARIES))
    assert len({s.name for s in g}) == len(g)
    for s in g:
        fam, z, lead, cap, adv = stress._parse(s.name)
        assert (s.advisory_lead, s.capacity_per_year) == (lead, cap)
        assert s.kem_breaks == stress._breaks(fam, z)
        assert s.migrate_year == stress.POLICY_YEAR


def test_grid_is_deterministic():
    assert [s.to_dict() for s in stress.grid("medical-jp")] == [s.to_dict() for s in stress.grid("medical-jp")]


@pytest.mark.parametrize("which,median", [("optimistic", 10.2), ("pessimistic", 14.8)])
def test_gri_fit_reproduces_published_medians(which, median):
    a, b = stress.GRI_WEIBULL[which]
    assert a * math.log(2) ** (1 / b) == pytest.approx(median, abs=0.05)


@pytest.mark.parametrize("which", ["optimistic", "pessimistic"])
def test_gri_fit_reproduces_survey_anchors_and_weights_sum_to_one(which):
    a, b = stress.GRI_WEIBULL[which]
    F = lambda t: 1 - math.exp(-(t / a) ** b)
    lo10, lo15 = (0.49, 0.70) if which == "optimistic" else (0.28, 0.51)
    assert F(10) == pytest.approx(lo10, abs=0.01) and F(15) == pytest.approx(lo15, abs=0.01)
    w, rest = stress.gri_weights(which)
    assert sum(w.values()) + rest == pytest.approx(1)


def test_supervisory_scenarios_are_fixed():
    names = [s.name for s in stress.supervisory("llm-ops")]
    assert names == list(stress.SUP_KEYS)
    assert stress.supervisory("llm-ops")[3].kem_breaks == {X25519: None, MLKEM: 9}


def test_safe_from_is_the_worst_case_threshold():
    cells = []
    for s in stress.grid("ledger-jp"):
        fam, z, lead, cap, adv = stress._parse(s.name)
        # exposed only for breaks before year 12, and only with late notice
        e = 0.5 if (fam == "crqc" and z < 12 and lead == -3) else 0.0
        cells.append({"scheme": "x", "scenario": s.name, "metrics": {"exposed_share": e, "owner_availability": 1.0}})
    r = stress.summarize({"cells": cells})["x"]
    assert r["safe_from"]["crqc"] == 12 and r["safe_from"]["pq-flaw"] == stress.Z_GRID[0]
    assert r["curve"]["crqc"][10] == pytest.approx(0.5 / 3)


def test_factor_importance_on_a_known_design():
    rows = [{"a": a, "b": b, "y": 2 * a} for a in (0, 1) for b in (0, 1, 2)]
    fi = stress.factor_importance(rows, ("a", "b"))
    assert fi["a"] == pytest.approx(1.0) and fi["b"] == pytest.approx(0.0)


def test_adversary_definitions():
    g = {stress._parse(s.name)[4]: s for s in stress.grid("llm-ops") if "-z10-l+0-c10-" in s.name and "crqc" in s.name}
    assert g["adaptive"].adaptive_backups > 0 and g["adaptive"].backup_years == ()
    assert g["downgrade"].downgrade_share == stress.DOWNGRADE_SHARE
    assert g["strong"].transit_capture == 1.0 and len(g["strong"].backup_years) == 29
