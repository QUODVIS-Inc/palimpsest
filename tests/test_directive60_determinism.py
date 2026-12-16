"""PAL-50: the recomputation check must catch changes that matter, and the paper's artifact must not depend on tie order."""
import copy
import json
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_results as K  # noqa: E402
import pal31_calibrated as C  # noqa: E402
import pal31_calibrated_v2 as V2  # noqa: E402


def load(name):
    return json.loads((ROOT / "results" / f"{name}.json").read_text())


def mutated(name, path, change):
    want = load(name)
    got = copy.deepcopy(want)
    node = got
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = change(node[path[-1]])
    return K.compare(name, want, got)


def cell_of(scenario):
    return next(i for i, c in enumerate(load("pal31_calibrated_v2")["cells"]) if c["scenario"] == scenario)


@pytest.mark.parametrize("scenario", "ABCDE")
def test_one_point_error_is_detected_in_every_scenario(scenario):
    assert mutated("pal31_calibrated_v2", ["cells", cell_of(scenario), "smallest_minus_lef", "mean"], lambda x: x + 1)


@pytest.mark.parametrize("scenario", "ABCDE")
def test_one_point_error_stored_as_a_fraction_is_detected(scenario):
    assert mutated("pal31_calibrated_v2", ["cells", cell_of(scenario), "mean_utility", "random-live"], lambda x: x + .01)


@pytest.mark.parametrize("name,path", [
    ("pal41", ["cells", 3, "gain_points", "smallest-first"]),
    ("pal42", ["cells", 0, "gain_points"]),
    ("pal43", ["cells", 0, "regret_points_optimise_row_score_column", "U1 records", "U2 bytes"]),
    ("pal44", ["base", "gain_points"]),
    ("pal45", ["grid", 5, "gain_points", "reorder"]),
    ("pal39", ["exogenous", 0, "gain_points"]),
])
def test_one_point_error_is_detected_in_each_paper_artifact(name, path):
    assert mutated(name, path, lambda x: x + 1)


@pytest.mark.parametrize("name,path", [
    ("pal31_calibrated_v2", ["archives_per_cell"]),
    ("pal42", ["projects"]),
    ("pal43", ["cells", 0, "reversals_over_1_point"]),
    ("pal44", ["base", "files"]),
])
def test_a_count_off_by_one_is_detected(name, path):
    assert mutated(name, path, lambda x: x + 1)


@pytest.mark.parametrize("name,path,change", [
    ("pal41", ["cells", 0, "lambda"], lambda x: x * (1 + 1e-12)),
    ("pal42", ["latency", 0, "tau_over_W"], lambda x: x * (1 + 1e-12)),
    ("pal41", ["structure"], lambda x: "G4"),
    ("pal31_calibrated_v2", ["seed"], lambda x: x + 1),
    ("pal45", ["grid", 0, "objective"], lambda x: "U2"),
])
def test_a_changed_configuration_is_detected(name, path, change):
    assert mutated(name, path, change)


@pytest.mark.parametrize("path,change", [
    (["cells", 7, "mean_utility", "cost-aware"], lambda x: x + 1e-14),
    (["cells", 7, "smallest_minus_lef", "p95"], lambda x: x + 1e-11),
    (["profiles", "host", "a_s"], lambda x: x * (1 + 1e-13)),
])
def test_last_bit_float_noise_is_tolerated(path, change):
    assert not mutated("pal31_calibrated_v2", path, change)


def test_a_boolean_does_not_pass_as_a_number():
    assert K.differences({"x": True}, {"x": 1})


def test_no_absolute_tolerance_exceeds_1e_8():
    assert max(K.ABSOLUTE.values()) <= 1e-8


@pytest.mark.parametrize("where,unit", [
    ("$.cells[3].mean_utility.random-live", "fraction"),
    ("$.cells[3].byte_weighted.mean_utility.cost-aware", "fraction"),
    ("$.cells[3].byte_weighted.smallest_minus_best_mean_points", "points"),
    ("$.cells[3].lef_double_throughput_minus_lef.p05", "points"),
    ("$.cells[3].size_dependent_cost_share", "fraction"),
    ("$.profiles.host.full_pass_equals_window[0].objects", "relative"),
    ("$.cells[0].window_s_derived", "relative"),
    ("$.cells[0].lambda", "configuration"),
])
def test_units_are_assigned_as_documented(where, unit):
    assert K.unit_of(where) == unit


@pytest.mark.parametrize("tampered", ["data/pypi_sample/files.csv", "results/pal31_calibrated.json"])
def test_a_changed_input_or_frozen_file_is_detected(tampered, monkeypatch, capsys):
    name = "pal31_calibrated"
    assert K.main([name]) == 0
    real = K.sha256
    monkeypatch.setattr(K, "sha256", lambda p: "0" * 64 if p == ROOT / tampered else real(p))
    assert K.main([name]) == 1
    assert "FAILED" in capsys.readouterr().out


def test_v2_deadlines_do_not_depend_on_how_ties_are_ordered(monkeypatch):
    size = np.repeat([10., 20., 30.], 300)
    real = np.argsort

    def other_cpu(a, *args, **kw):          # a valid unstable sort: equal keys come out in reverse position
        if kw.get("kind") == "stable" or args:
            return real(a, *args, **kw)
        return len(a) - 1 - real(a[::-1], kind="stable")

    before = {f: f(np.random.default_rng(1), "B", size, None) for f in (C.deadlines, V2.deadlines)}
    monkeypatch.setattr(np, "argsort", other_cpu)
    assert np.array_equal(V2.deadlines(np.random.default_rng(1), "B", size, None), before[V2.deadlines])


@pytest.mark.parametrize("scenario", "ADE")
def test_scenarios_without_size_ranking_equal_the_historical_file(scenario):
    pick = lambda n: [c for c in load(n)["cells"] if c["scenario"] == scenario]  # noqa: E731
    assert K.differences(pick("pal31_calibrated"), pick("pal31_calibrated_v2"), by_unit=True) == []
