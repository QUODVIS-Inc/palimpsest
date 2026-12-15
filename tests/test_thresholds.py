"""PAL-05: a threshold read off a two-year grid is a statement about tested years only."""
import pytest

from palimpsest import core, stress, stress_integrity

EVEN = tuple(range(2, 31, 2))


def wb(failing):
    """worst-by-level where the given levels fail."""
    return {z: (1 if z in failing else 0) for z in EVEN}


def test_both_stress_grids_step_in_twos():
    for grid in (stress.Z_GRID, stress_integrity.Z_GRID):
        assert sorted(grid) == list(range(2, 31, 2))
        assert {b - a for a, b in zip(grid, grid[1:])} == {2}


def test_threshold_is_the_earliest_tested_year_with_no_later_failure():
    d = core.threshold_detail(wb({2, 4, 6}), EVEN)
    assert d["value"] == 8 and d["step"] == 2 and d["monotone"]
    assert d["bracket"] == (6, 8)                 # the true threshold is somewhere in (6, 8]


def test_the_bracket_names_the_untested_years():
    """A reported 8 is consistent with a true threshold of 7, which the grid never tried."""
    d = core.threshold_detail(wb({2, 4, 6}), EVEN)
    lo, hi = d["bracket"]
    assert [y for y in range(lo + 1, hi)] == [7]


def test_left_censoring_when_the_mildest_tested_year_already_passes():
    d = core.threshold_detail(wb(set()), EVEN)
    assert d["value"] == 2 and d["censored"] == "left"


def test_right_censoring_when_nothing_passes():
    d = core.threshold_detail(wb(set(EVEN)), EVEN)
    assert d["value"] is None and d["censored"] == "right"
    assert core.threshold(wb(set(EVEN)), EVEN) is None


def test_a_non_monotonic_curve_is_flagged_and_the_threshold_alone_is_misleading():
    """Fails at 2-6, passes at 8-12, fails again at 14, then passes. `threshold` returns 16 and is right,
    but the pass at 8-12 is invisible in it, so the curve has to be published too."""
    d = core.threshold_detail(wb({2, 4, 6, 14}), EVEN)
    assert d["value"] == 16
    assert d["monotone"] is False


def test_an_odd_year_failure_between_rungs_is_not_detected_by_the_even_grid():
    """A synthetic outcome that fails only at year 7. The two-year grid reports 'safe from 2'."""
    def fails_at_7(z):
        return 1 if z == 7 else 0
    even = {z: fails_at_7(z) for z in EVEN}
    assert core.threshold(even, EVEN) == 2                       # the grid sees nothing
    fine = tuple(range(2, 31))
    assert core.threshold({z: fails_at_7(z) for z in fine}, fine) == 8   # a yearly grid does
    # This is why the reported value is qualified as "of the years tested" rather than "from year 2 onwards".


def test_no_extrapolation_past_the_last_tested_year():
    d = core.threshold_detail(wb({30}), EVEN)
    assert d["value"] is None and d["censored"] == "right"
    assert d["tested"][-1] == 30
