"""PAL-31: exploratory misspecification run, controlled pairs and the information bound."""
import json
import pathlib
import sys
from fractions import Fraction as F

import pytest

np = pytest.importorskip("numpy")   # in the test extra, not in requirements.lock

from palimpsest.resources import Item, commit_times

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal31  # noqa: E402
import pal31_controls as ctl  # noqa: E402


@pytest.mark.parametrize("model", ["record", "byte"])
def test_commit_times_agree_with_the_pal24_executor(model):
    a = pal31.archive(np.random.default_rng(1))
    order = np.random.default_rng(2).permutation(pal31.N)
    p = pal31.durations(model, a["size"])
    want = commit_times([Item(str(j), (p[j],)) for j in order])
    got = pal31.commits(model, order, a["size"], a["expiry"], skip_expired=False)[order]
    assert np.allclose(got, want)


@pytest.mark.parametrize("model", pal31.MODELS)
def test_every_model_has_the_same_full_pass(model):
    a = pal31.archive(np.random.default_rng(3))
    c = pal31.commits(model, np.arange(pal31.N), a["size"], a["expiry"], skip_expired=False)
    assert c.max() == pytest.approx(pal31.PASS)


def test_choices_do_not_depend_on_test_break_times():
    a = pal31.archive(np.random.default_rng(4))
    b = dict(a, test=a["test"][::-1] * 1.3)
    assert pal31.study(a)["choice"] == pal31.study(b)["choice"]


@pytest.mark.parametrize("name", pal31.ORDERS)
def test_every_order_is_a_permutation(name):
    a = pal31.archive(np.random.default_rng(5))
    o = pal31.make_order(name, a["perm"], a["size"], a["created"], a["expiry"], a["train"])
    assert sorted(o) == list(range(pal31.N))


def test_offline_reference_dominates_every_order():
    rng = np.random.default_rng(6)
    for _ in range(10):
        a = pal31.archive(rng)
        r = pal31.study(a)
        for m in ("record", "byte"):
            assert r["offline"][m] >= r["test_u"][m].max() - 1e-12


def test_matched_pairs_have_zero_delta():
    out = pal31.run(n_archives=12, seed=99)
    for p in out["pairs"]:
        if p["planning"] == p["evaluation"]:
            assert p["delta"]["mean_points"] == 0 and p["mean_prediction_error_points"] == 0


def test_recorded_headline():
    out = json.loads((ROOT / "results" / "pal31.json").read_text())
    d = {(p["planning"], p["evaluation"]): p["delta"]["mean_points"] for p in out["pairs"]}
    assert d["record", "byte"] == pytest.approx(13.94, abs=0.01)
    assert d["byte", "record"] == pytest.approx(0.44, abs=0.01)
    assert abs(d["record", "batch"]) < 0.01


def test_controlled_pairs():
    p = {x["id"]: x for x in ctl.pairs()}
    assert p["A"]["right"]["10 large first"] == 5 and p["A"]["right_reordered"]["same records, small first"] == 94
    assert p["C"]["left"]["batches of 5"] == 85 and p["C"]["right"]["batches of 50"] == 100
    assert p["D"]["right"]["none for 50 years, then 2 per year"] == 20
    assert p["F"]["left"]["all end at 50"] is None


@pytest.mark.parametrize("m", range(1, 8))
def test_information_bound(m):
    assert ctl.size_blind_expectation(m) == ctl.best_adaptive(m) == F(m, m + 1)
