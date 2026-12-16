"""PAL-30: time resolution and observability."""
import itertools
import pathlib
import random
import sys
from fractions import Fraction as F

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal19  # noqa: E402
import pal21  # noqa: E402
import pal30  # noqa: E402


def test_continuous_count_against_enumeration():
    rng = random.Random(3)
    for _ in range(2000):
        n, rate = rng.randint(1, 60), F(rng.randint(1, 40))
        start, z = F(rng.randint(0, 40), 8), F(rng.randint(0, 80), 8)
        want = sum(start + F(k) / rate < z for k in range(1, n + 1))
        assert pal30.continuous(n, rate, start, z) == want


@pytest.mark.parametrize("step", pal30.STEPS.values(), ids=pal30.STEPS.keys())
def test_annual_throughput_is_the_same_at_every_resolution(step):
    for years in (1, 3, 7):
        assert pal30.discrete(10**9, F(1234), F(0), F(years), step, "nearest") == 1234 * years


def test_roundings_are_ordered():
    for s in pal30.scenarios(500, seed=7):
        for step in pal30.STEPS.values():
            a, b, c = (pal30.discrete(*s, step, r) for r in ("conservative", "nearest", "optimistic"))
            assert a <= b <= c


def test_conservative_is_a_lower_bound_up_to_one_record():
    for s in pal30.scenarios(2000, seed=8):
        for step in pal30.STEPS.values():
            assert pal30.discrete(*s, step, "conservative") <= pal30.continuous(*s) + 1


@pytest.mark.parametrize("policy", pal19.POLICIES)
def test_delay_zero_is_the_pal21_order(policy):
    cells = list(itertools.product(*pal19.GRID.values()))[::17]
    for model in ("M0", "M1"):
        for cell in cells:
            assert pal30.oldest_live_first(model, policy, 0, *cell) == \
                pal21.simulate(model, "oldest-live-first", policy, *cell)


def test_on_m1_the_date_of_awareness_changes_nothing():
    cells = list(itertools.product(*pal19.GRID.values()))[::7]
    for cell in cells:
        ref = pal30.oldest_live_first("M1", "deadline-5", 0, *cell)
        assert all(pal30.oldest_live_first("M1", "deadline-5", d, *cell) == ref for d in (1, 3, None))


def test_an_unaware_operator_takes_the_same_actions_whatever_the_break_year():
    """Non-anticipation: with deadline-5 and no awareness, renewal years do not depend on a future break."""
    for lead, lag in ((2, 0), (8, 2)):
        a = [y for y in pal21.renewal_years("deadline-5", 26, lead, lag, 26, "external") if y < 15]
        b = [y for y in pal21.renewal_years("deadline-5", 30, lead, lag, 30, "external") if y < 15]
        assert a == b


def test_policies_that_do_not_use_the_warning_do_not_vary_with_it():
    for policy, ready in (("calendar, exogenous readiness", 3), ("readiness-only", 3)):
        assert len({pal30.start_and_stop(policy, 20, L, lag, ready) for L in (1, 12) for lag in (0, 4)}) == 1
    assert pal30.start_and_stop("calendar, warning-dependent readiness", 20, 1, 0, None) != \
        pal30.start_and_stop("calendar, warning-dependent readiness", 20, 12, 0, None)
