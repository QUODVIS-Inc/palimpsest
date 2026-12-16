"""Checks of the statements in docs/INTEGRITY_THEORY.md against the replay model and an exhaustive optimum.

The proofs are in the document. These tests exist to catch a statement that does not describe the code."""
import itertools
import math
import random
from functools import lru_cache

import pytest

from palimpsest import integrity_oracle as io

SIG = "ecdsa-p256"


def archive(z, years, m, C, R=40, lead=5, lag=0, order="oldest-first", horizon=60, outage=None):
    return io.Archive(n_records=m * len(years), create_years=tuple(years), breaks=io.Break(signature={SIG: z}),
                      horizon=horizon, retention_years=R, advisory_lead=lead, capacity_per_year=C, tsa_lag=lag,
                      order=order, tsa_outage=outage)


def kept(ar, policy):
    created, chains, _ = io.run(ar, io.POLICIES[policy])
    return sum(io.continuity(ar, created[r], chains[r])[0] for r in chains)


def window(z, lead, lag):
    return min(z, max(0, lead - lag))


def min_cut(releases, s, z, C):
    """Theorem I2: the number of at-risk records that can be renewed in years s, ..., z-1."""
    eff = [max(c, s) for c in releases]
    return min(sum(r < t for r in eff) + C * (z - t) for t in range(s, z + 1))


@pytest.mark.parametrize("z", [1, 2, 5, 12])
@pytest.mark.parametrize("lead", [-3, 0, 1, 3, 5, 8, 15])
@pytest.mark.parametrize("lag", [0, 1, 4, 7])
def test_effective_window_counts_the_renewal_years(z, lead, lag):
    ar = archive(z, range(15), 10, 30, lead=lead, lag=lag)
    ready = io._tsa_ready_year(ar, None)
    assert len(io._renewal_years(ar, "on-warning", z, ready)) == window(z, lead, lag)


def test_the_window_formula_with_the_lag_inside_the_minimum():
    """max(0, min(Z, L) - D) is a different quantity: at Z=2, L=5, D=4 it is 0, and the model has one year."""
    ar = archive(2, (0, 1), 10, 4, lead=5, lag=4)
    assert window(2, 5, 4) == 1 and max(0, min(2, 5) - 4) == 0
    assert kept(ar, "on-warning") == 4


def test_min_cut_equals_the_replay():
    rng = random.Random(20261216)
    for _ in range(4000):
        z = rng.randint(1, 14)
        years = sorted(rng.sample(range(z), rng.randint(1, z)))
        m, C = rng.randint(1, 12), rng.randint(0, 15)
        lead, lag = rng.randint(1, 16), rng.randint(0, 5)
        W = window(z, lead, lag)
        for order in ("oldest-first", "risk-first", "newest-first"):
            ar = archive(z, years, m, C, lead=lead, lag=lag, order=order)
            releases = [c for c in years for _ in range(m)]
            assert kept(ar, "on-warning") == min_cut(releases, z - W, z, C)


def test_capacity_matters_iff_there_is_a_window_and_the_smaller_capacity_loses_a_record():
    rng = random.Random(7)
    for _ in range(3000):
        z = rng.randint(1, 14)
        years = sorted(rng.sample(range(z), rng.randint(1, z)))
        m = rng.randint(1, 10)
        lead, lag = rng.randint(-2, 16), rng.randint(0, 5)
        c1 = rng.randint(0, 20)
        c2 = c1 + rng.randint(1, 20)
        k1, k2 = (kept(archive(z, years, m, c, lead=lead, lag=lag), "on-warning") for c in (c1, c2))
        assert (k1 != k2) == (window(z, lead, lag) >= 1 and k1 < m * len(years))


def test_minimum_capacity_to_keep_everything():
    rng = random.Random(11)
    for _ in range(1500):
        z = rng.randint(1, 12)
        years = sorted(rng.sample(range(z), rng.randint(1, z)))
        m = rng.randint(1, 9)
        lead = rng.randint(1, 14)
        s = z - window(z, lead, 0)
        releases = [max(c, s) for c in years for _ in range(m)]
        cmin = max(math.ceil(sum(r >= t for r in releases) / (z - t)) for t in range(s, z))
        n = m * len(years)
        assert kept(archive(z, years, m, cmin, lead=lead), "on-warning") == n
        assert kept(archive(z, years, m, cmin - 1, lead=lead), "on-warning") < n


def test_utilisation_of_one_is_not_sufficient():
    """rho = C W / N = 1 and 30% of the archive is lost, because half of it does not exist until year 4."""
    ar = archive(5, (0, 4), 75, 30, lead=5)
    assert 30 * window(5, 5, 0) == ar.n_records
    assert kept(ar, "on-warning") == 105


def test_risk_first_is_not_strictly_better_whenever_capacity_binds_and_retention_expires():
    """The counterexample to the claim formerly in INTEGRITY_AUDIT section 5: the expired cohort is served in
    years in which nothing at risk exists yet."""
    out = {}
    for order in ("oldest-first", "risk-first"):
        ar = archive(12, (0, 10), 10, 3, R=5, lead=12, order=order)
        out[order] = kept(ar, "on-warning")
    assert out["oldest-first"] == out["risk-first"] == 10 + 6      # 4 at-risk records lost; 10 expired


def test_oldest_first_can_be_strictly_worse():
    a, b = (kept(archive(4, (0, 3), 6, 6, R=3, lead=1, order=o), "on-warning") for o in
            ("oldest-first", "newest-first"))
    assert (a, b) == (6, 12)


# ---------------------------------------------------------------- Theorem I3 against an exhaustive optimum
def optimum(years, m, C, z, R, renewal_years):
    """Most records with unbroken evidence, over every allocation of at most C renewals per year to cohorts,
    including allocations that idle. Exponential; for small instances only."""
    years = tuple(years)
    free = sum(m for c in years if c < z and c + R <= z)

    def gain(c, y):
        if c + R > z and c < z and y < z:
            return 1
        return 1 if c >= z and y == c else 0

    ys = sorted(renewal_years)

    @lru_cache(maxsize=None)
    def best(i, left):
        if i == len(ys):
            return 0
        y = ys[i]
        caps = [left[j] if c <= y else 0 for j, c in enumerate(years)]
        top = 0
        for take in itertools.product(*(range(min(k, C) + 1) for k in caps)):
            if sum(take) > C:
                continue
            g = sum(t * gain(c, y) for t, c in zip(take, years))
            top = max(top, g + best(i + 1, tuple(l - t for l, t in zip(left, take))))
        return top

    return free + best(0, tuple(m for _ in years))


def small_instances(n, seed):
    rng = random.Random(seed)
    for _ in range(n):
        horizon = 9
        years = sorted(rng.sample(range(6), rng.randint(1, 3)))
        z = rng.randint(1, 6)
        R = rng.randint(1, 3)
        yield dict(z=z, years=years, m=rng.randint(1, 3), C=rng.randint(1, 3), R=R, lead=rng.randint(0, 6),
                   lag=rng.randint(0, 2), horizon=horizon), rng.choice(sorted(io.POLICIES))


@pytest.mark.parametrize("order", ["risk-first", "newest-first"])
def test_optimal_orders_match_the_exhaustive_optimum(order):
    for kw, policy in small_instances(1500, seed=3):
        ar = archive(order=order, **kw)
        ys = io._all_renewal_years(ar, policy, io._tsa_ready_year(ar, None))
        assert kept(ar, policy) == optimum(kw["years"], kw["m"], kw["C"], kw["z"], kw["R"], ys), (kw, policy)


@pytest.mark.parametrize("order", io.ORDERS)
def test_closed_form_equals_replay_for_every_order(order):
    for kw, policy in small_instances(1500, seed=5):
        ar = archive(order=order, **kw)
        assert io.analytic_exact(ar, policy) == kept(ar, policy) / ar.n_records


def test_min_cut_boundary_cases():
    """Empty at-risk set, empty window, zero capacity: the min-cut against brute force over all renewal choices."""
    import itertools

    def brute(releases, start, z, C):
        best = 0
        years = list(range(start, z))
        for choice in itertools.product([None] + years, repeat=len(releases)):
            if all(y is None or y >= r for y, r in zip(choice, releases)) and all(choice.count(y) <= C for y in years):
                best = max(best, sum(y is not None for y in choice))
        return best

    def cut(releases, start, z, C):
        return min(sum(max(r, start) < t for r in releases) + C * (z - t) for t in range(start, z + 1))

    for C in (0, 1, 3):
        assert cut([], 2, 5, C) == brute([], 2, 5, C) == 0        # nothing at risk
        assert cut([0, 1, 1], 5, 5, C) == brute([0, 1, 1], 5, 5, C) == 0   # no renewal year at all
    assert cut([0, 1, 1], 2, 5, 0) == brute([0, 1, 1], 2, 5, 0) == 0       # years but no capacity
    assert cut([0, 1, 1], 2, 5, 1) == brute([0, 1, 1], 2, 5, 1) == 3       # and the ordinary case
