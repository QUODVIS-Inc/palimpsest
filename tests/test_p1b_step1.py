"""PAL-32, 33, 35, 36: invariants of the audits and the statements the documents make from them."""
import json
import pathlib
import sys

import pytest

np = pytest.importorskip("numpy")

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal31  # noqa: E402
import pal32  # noqa: E402
import pal33  # noqa: E402
import pal35  # noqa: E402
import pal36  # noqa: E402


def saved(name):
    return json.loads((ROOT / "results" / f"{name}.json").read_text())


@pytest.fixture
def one_archive():
    return pal31.archive(np.random.default_rng(11))


# ---------------------------------------------------------------- PAL-32
@pytest.mark.parametrize("obs, pal31_name", [("OBS-0", "oldest-live-first"), ("OBS-1", "smallest-live-first"),
                                            ("OBS-2", "latest-expiration-first")])
def test_the_policy_class_contains_the_named_policies(one_archive, obs, pal31_name):
    a = one_archive
    want = pal31.make_order(pal31_name, a["perm"], a["size"], a["created"], a["expiry"], a["train"])
    assert list(pal32.information_orders(a)[obs]) == list(want)


def test_cost_aware_is_the_OBS4_member(one_archive):
    a = one_archive
    want = pal31.make_order("cost-aware", a["perm"], a["size"], a["created"], a["expiry"], a["train"])
    got = pal32.distribution_order(a, a["train"])
    finite = (a["expiry"][:, None] > a["train"][None, :]).any(axis=1)[want]
    assert list(got[finite]) == list(want[finite])      # records never at risk in the sample go last in both


@pytest.mark.parametrize("obs", ["OBS-0", "OBS-1", "OBS-2", "OBS-3"])
def test_orders_without_a_distribution_ignore_every_break_time(one_archive, obs):
    a = one_archive
    b = dict(a, train=a["train"] * 3, test=a["test"] * 7, **{"lambda": 99.0})
    assert list(pal32.information_orders(a)[obs]) == list(pal32.information_orders(b)[obs])


def test_distribution_order_ignores_test_break_times(one_archive):
    a = one_archive
    b = dict(a, test=a["test"] * 7)
    assert list(pal32.distribution_order(a, a["train"])) == list(pal32.distribution_order(b, b["train"]))


@pytest.mark.parametrize("obs", ["OBS-0", "OBS-1", "OBS-3"])
def test_size_blind_and_size_aware_orders_respond_to_size_as_declared(one_archive, obs):
    a = one_archive
    b = dict(a, size=a["size"][::-1].copy())
    same = list(pal32.information_orders(a)[obs]) == list(pal32.information_orders(b)[obs])
    assert same == (obs == "OBS-0")


# ---------------------------------------------------------------- PAL-33
def test_full_pass_is_not_renormalised():
    shape = np.ones(100)
    a = pal33.times(pal33.BASE, shape)[0].sum()
    b = pal33.times({**pal33.BASE, "total_bytes": 2 * pal33.BASE["total_bytes"]}, shape)[0].sum()
    assert b > a * 1.3


def test_full_pass_closed_form():
    c = pal33.BASE
    t, _ = pal33.times(c, np.exp(np.linspace(-2, 2, 500)))
    want = c["objects"] * c["overhead_s"] + c["total_bytes"] * (1 / c["read_Bps"] + 1 / c["hash_Bps"])
    assert t.sum() == pytest.approx(want)


def test_equal_sizes_give_no_loss():
    row = next(r for r in saved("pal33")["factors"]["sigma"] if r["value"] == 0)
    assert abs(row["loss_of_size_blind_order_points"]["mean"]) < 0.05


def test_a_wide_window_gives_no_loss():
    for r in saved("pal33")["factors"]["window_days"]:
        if r["value"] >= 40:
            assert r["loss_of_size_blind_order_points"]["mean"] == 0


# ---------------------------------------------------------------- PAL-35
def test_summary_on_a_hand_computed_vector():
    loss = np.array([-0.02] + [0.0] * 9 + [0.03] * 9 + [0.20])
    s = pal35.summary(loss, np.random.default_rng(0))
    assert (s["B_wins"], s["ties"], s["B_loses"]) == (1, 9, 10)
    assert s["cvar_worst_5pct_points"] == pytest.approx(20)
    assert s["share_loss_over_1"] == 0.5 and s["share_loss_over_5"] == 0.05 and s["share_loss_over_10"] == 0.05
    assert s["max_points"] == pytest.approx(20) and s["min_points"] == pytest.approx(-2)


def test_one_value_per_archive():
    out = saved("pal35")
    for t in out["paired_outcomes"]["utility"].values():
        assert {len(v) for v in t.values()} == {400}
    assert all(r["archives"] == 400 for r in out["comparisons"])


def test_paired_table_reproduces_the_figures_quoted_by_the_research_lead():
    u = saved("pal35")["paired_outcomes"]["utility"]["byte"]
    for key, want in {"offline-reference": 0.8330603557971621, "matched": 0.8303487464705364, "cost-aware": 0.8302634205713272,
                      "median-deadline": 0.8275362829904952, "smallest-live-first": 0.8259533712190287,
                      "latest-expiration-first": 0.6939425004945962}.items():
        assert np.mean(u[key]) == pytest.approx(want, abs=1e-9), key


# ---------------------------------------------------------------- PAL-36
def test_rates_on_a_known_table():
    r = pal36.rates(np.array([[0.4, 0.1, 0.2, 0.3]]))
    assert r["joint_false_safe"] == pytest.approx(0.1)
    assert r["p_unsafe_given_predicted_safe"] == pytest.approx(0.2)
    assert r["p_predicted_safe_given_unsafe"] == pytest.approx(0.25)
    assert r["p_predicted_unsafe_given_safe"] == pytest.approx(1 / 3)


def test_zero_denominators_are_undefined():
    r = pal36.rates(np.array([[0.0, 0.0, 1.0, 0.0]]))
    assert r["p_unsafe_given_predicted_safe"] is None and r["p_predicted_safe_given_unsafe"] is None


def test_joint_rates_match_pal31():
    old = {(p["planning"], p["evaluation"]): p["false_safe_rate"] for p in saved("pal31")["pairs"]}
    for p in saved("pal36")["pairs"]:
        assert p["A"]["joint_false_safe"] == pytest.approx(old[p["planning"], p["evaluation"]], abs=2e-3)


def test_both_kinds_of_divergence_are_recorded():
    ex = saved("pal36")["examples"]
    a = ex["record->byte"]["largest_regret_minus_error"]
    assert a["regret_points"] > 50 > 10 > a["mean_abs_prediction_error_points"]
    b = ex["byte->record"]["large_error_small_regret"]
    assert b["mean_abs_prediction_error_points"] > 50 and abs(b["regret_points"]) < 0.01
