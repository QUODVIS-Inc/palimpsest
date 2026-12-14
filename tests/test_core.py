"""The common engine: grids, thresholds, variance shares, intervals, regret search, report cards.
These are the decisions every track inherits, so they are tested once here, without any cryptography."""
import math

import pytest

from palimpsest import core


def test_grid_is_the_full_cross_product_in_order():
    g = core.grid({"a": (1, 2), "b": ("x", "y", "z")})
    assert len(g) == 6 and g[0] == {"a": 1, "b": "x"} and g[-1] == {"a": 2, "b": "z"}
    assert len({core.name_condition("c", r) for r in g}) == 6


def test_threshold_is_the_worst_case_not_the_average():
    levels = (2, 4, 6, 8)
    assert core.threshold({2: 1, 4: 1, 6: 0, 8: 0}, levels) == 6     # good from 6 onwards
    assert core.threshold({2: 0, 4: 0, 6: 0, 8: 0}, levels) == 2     # good everywhere
    assert core.threshold({2: 0, 4: 1, 6: 0, 8: 0}, levels) == 6     # one bad level in the middle: not from 2
    assert core.threshold({2: 0, 4: 0, 6: 0, 8: 1}, levels) is None  # bad at the mildest end: none


def test_factor_importance_finds_the_factor_that_matters():
    rows = [{"a": a, "b": b, "y": 3 * a} for a in (0, 1, 2) for b in (0, 1)]
    fi = core.factor_importance(rows, ("a", "b"))
    assert fi["a"] == pytest.approx(1.0) and fi["b"] == pytest.approx(0.0)
    flat = [{"a": a, "b": b, "y": 1.0} for a in (0, 1) for b in (0, 1)]
    assert core.factor_importance(flat, ("a", "b")) == {"a": 0.0, "b": 0.0}
    assert core.factor_importance([], ("a",)) == {"a": 0.0}


def test_intervals_and_the_paired_test():
    p, lo, hi = core.wilson(0, 40)
    assert p == 0 and lo == 0 and 0 < hi < 0.1
    m, blo, bhi = core.boot([0.5] * 20)
    assert (m, blo, bhi) == (0.5, 0.5, 0.5)
    assert core.paired_p([1] * 8, [0] * 8) == (8, 2 / 256)
    assert core.paired_p([1, 2, 3], [1, 2, 3]) == (0, 1.0)


def test_optimize_climbs_and_is_deterministic():
    sample = lambda rng: {"x": rng.randint(0, 10)}
    neighbour = lambda p, rng: {"x": max(0, min(100, p["x"] + rng.choice((-1, 1))))}
    ev = lambda p, i: {"regret": p["x"], "params": p}
    a = core.optimize(sample, neighbour, ev, budget=60, seed=1)
    b = core.optimize(sample, neighbour, ev, budget=60, seed=1)
    assert a == b and a["evaluations"] == 60
    assert a["regret"] >= core.optimize(sample, neighbour, ev, budget=60, seed=1, random_share=1.0)["regret"]


def test_write_card_has_the_five_parts_and_marks_the_entry():
    meta = {"submission": "mine", "submission_name": "mine", "kind": "scheme", "leaderboard": "lb",
            "track": "t", "set": "s", "version": "0.0.0"}
    card = {"n_scenarios": 3, "headline": [("metric", "1.00")],
            "placement": {"rank": 1, "of": 2, "columns": ["entry", "v"], "table": [["mine", "1"], ["ref", "2"]]},
            "comparisons": [{"reference": "ref", "v": {"differ": 3, "p": 0.25}, "verdict": "tie"}],
            "diagnosis": [("critical", "X1", "title", "evidence", "fix")],
            "evidence": {"cases": ["a"]}, "limits": ["one limit"],
            "sections": [{"title": "Extra", "text": "text"}]}
    md = "\n".join(core.write_card(meta, card))
    for part in ("## Scores", "## Placement", "## Extra", "## Diagnosis", "## Evidence", "## Limits"):
        assert part in md
    assert "| **mine** | 1 |" in md and "| ref | 2 |" in md
    assert "engine " + core.ENGINE_VERSION in md


def test_every_kind_has_its_own_leaderboard_and_command():
    from palimpsest import tracks
    kinds = list(core.KINDS.values())
    assert len(kinds) >= 4
    for field in ("leaderboard", "command"):
        values = [getattr(k, field) for k in kinds]
        assert len(values) == len(set(values)), field
    assert {k.track for k in kinds} <= set(tracks.TRACKS)
    assert len(tracks.table()) == len(kinds)
