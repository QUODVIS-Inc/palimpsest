"""PAL-21: ingestion models for records created after the break."""
import itertools
import json
import pathlib
import random
import sys

import pytest

from palimpsest import integrity_oracle as io

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal19  # noqa: E402
import pal21  # noqa: E402

CELLS = list(itertools.product(*pal19.GRID.values()))


@pytest.mark.parametrize("policy", pal19.POLICIES)
@pytest.mark.parametrize("order", io.ORDERS)
def test_M0_is_the_replay(policy, order):
    """Against the year-by-year replay, not the closed form the script checks itself with."""
    for z, lead, C, lag, R in random.Random(21).sample(CELLS, 40):
        ar = io.Archive(n_records=150, create_years=tuple(range(15)), breaks=io.Break(signature={"ecdsa-p256": z}),
                        horizon=60, retention_years=R, advisory_lead=lead, capacity_per_year=C, tsa_lag=lag,
                        order=order)
        assert sum(pal21.simulate("M0", order, policy, z, lead, C, lag, R).values()) == \
            round(io.evaluate(ar, policy)["evidence_continuity"] * 150)


@pytest.mark.parametrize("model", pal21.MODELS)
@pytest.mark.parametrize("policy", pal19.POLICIES)
def test_no_order_beats_the_clairvoyant_bound(model, policy):
    for cell in random.Random(5).sample(CELLS, 250):
        best = sum(pal21.simulate(model, "clairvoyant", policy, *cell).values())
        for o in pal21.ORDERS:
            assert sum(pal21.simulate(model, o, policy, *cell).values()) <= best


def test_the_70_is_pre_break_and_the_100_is_post_break():
    def gain(policy, cell):
        a = pal21.split(pal21.simulate("M0", "newest-first", policy, *cell), cell[0], cell[4])
        b = pal21.split(pal21.simulate("M0", "oldest-first", policy, *cell), cell[0], cell[4])
        return {k: a[k] - b[k] for k in a}
    g = gain("on-warning", (16, 8, 10, 0, 10))
    assert g == {"expired_before_break": 0, "pre_break_at_risk": 70, "post_break": 0}
    g = gain("deadline-5", (2, 1, 10, 0, 5))
    assert g == {"expired_before_break": 0, "pre_break_at_risk": 0, "post_break": 100}


@pytest.mark.parametrize("policy", pal19.POLICIES)
def test_M1_and_M2_give_the_same_differences_between_orders(policy):
    for cell in random.Random(6).sample(CELLS, 300):
        def diff(m):
            return (sum(pal21.simulate(m, "newest-first", policy, *cell).values())
                    - sum(pal21.simulate(m, "oldest-first", policy, *cell).values()))
        assert diff("M1") == diff("M2")


def test_stored_summary():
    d = json.loads((ROOT / "results" / "pal21.json").read_text())
    assert d["crosscheck_M0_against_analytic_exact"] == {"compared": 19440, "mismatches": 0}
    ext = d["external_readiness"]
    net = {(p, m): s["orders"]["newest-first"]["vs_oldest_first"]["net_records"]
           for p, ms in ext.items() for m, s in ms.items()}
    assert net["on-warning", "M0"] == net["on-warning", "M1"] == net["on-warning", "M2"] == 14266
    assert net["deadline-5", "M0"] == 52727 and net["deadline-5", "M1"] == net["deadline-5", "M2"] == 14747
    assert {s["newest_first_vs_oldest_live_first"]["net_records"] for s in ext["on-warning"].values()} == {11526}
    assert {s["newest_first_vs_oldest_live_first"]["net_records"] for s in ext["deadline-5"].values()} == {11907}
