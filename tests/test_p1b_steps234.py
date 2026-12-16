"""Directive 5.2, steps 2-4: integrity of the committed data and measurements, and invariants of the analyses.

Performance numbers are host-specific and are not re-measured here. What is checked is that the raw data exists, has
units and repetitions, and matches what the documents and derived results say it is.
"""
import csv
import hashlib
import json
import pathlib
import sys

import pytest

np = pytest.importorskip("numpy")

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import pal25  # noqa: E402
import pal31_calibrated as cal  # noqa: E402
import pal34  # noqa: E402


def load(path):
    return json.loads((ROOT / path).read_text())


# ---------------------------------------------------------------- PAL-25: sample
def test_sample_matches_its_manifest():
    man = load("data/pypi_sample/manifest.json")
    raw = (ROOT / "data/pypi_sample/files.csv").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == man["files_csv_sha256"]
    with open(ROOT / "data/pypi_sample/files.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == man["counts"]["files"]
    assert sum(int(r["size_bytes"]) for r in rows) == man["counts"]["total_bytes"]


def test_sample_holds_no_names_or_urls():
    with open(ROOT / "data/pypi_sample/files.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert set(rows[0]) == {"project", "size_bytes", "upload_year", "kind", "yanked"}
    assert {r["kind"] for r in rows} <= {"wheel", "sdist", "other"}
    assert all(r["project"].isdigit() and r["yanked"] in "01" for r in rows)


def test_manifest_records_provenance_and_what_is_missing():
    man = load("data/pypi_sample/manifest.json")
    for key in ("source_url", "retrieved_utc_start", "selection", "license", "known_bias", "terms_url"):
        assert man[key], key
    assert "retention deadline" in man["missing_attributes"]


# ---------------------------------------------------------------- PAL-25: measurements
def test_raw_measurements_are_complete():
    m = load("data/measurements/host_primitives.json")
    assert m["units"] == "seconds, bytes"
    for key in ("cpu", "logical_cores", "memory_bytes", "storage", "os", "python", "openssl"):
        assert m["host"][key], key
    for group in ("single_file", "many_vs_few", "structures", "threads"):
        assert m[group]
        for r in m[group]:
            assert r["n"] == len(r["raw_s"]) >= 5
            assert all(x > 0 for x in r["raw_s"])
            assert r["min_s"] <= r["median_s"] <= r["max_s"]


def test_held_out_sizes_were_not_used_for_fitting():
    m = load("data/measurements/host_primitives.json")
    assert not set(m["fit_sizes"]) & set(m["held_out_sizes"])


def test_affine_fit_recovers_an_affine_function():
    fit_sizes, held = [10, 100, 1000, 10000], [50, 5000]
    t = {s: 2e-5 + 3e-9 * s for s in fit_sizes + held}
    r = pal25.fit(t, fit_sizes, held)
    assert r["a_s"] == pytest.approx(2e-5)
    assert r["b_s_per_byte"] == pytest.approx(3e-9)
    assert r["held_out_max_abs"] < 1e-9


# ---------------------------------------------------------------- PAL-34
def test_counterexample_reverses():
    c = pal34.counterexample()
    assert c["record_level_committed"]["A"] > c["record_level_committed"]["B"]
    assert c["batch20_committed"]["A"] < c["batch20_committed"]["B"]


def test_commit_is_at_the_end_of_the_batch():
    c = pal34.run_order(np.arange(5), np.ones(5), np.full(5, np.inf), batch=2, wait=.5)
    assert c.tolist() == [2.5, 2.5, 5.0, 5.0, 6.5]


def test_fixed_group_commits_together():
    groups = np.array([0, 1, 0, 1])
    c = pal34.run_order(np.arange(4), np.ones(4), np.full(4, np.inf), 2, .5, groups)
    assert c[0] == c[2] == 2.5 and c[1] == c[3] == 5.0


@pytest.mark.parametrize("seed", range(12))
def test_closed_form_optimum_matches_exhaustive_search(seed):
    rng = np.random.default_rng(seed)
    p = rng.uniform(.1, 1, 5)
    risk = rng.random(5) < .7
    wait, z = float(rng.uniform(.2, 1.5)), float(rng.uniform(.5, 5))
    cf = pal34.closed_form(p[risk], 2, wait, z)
    assert pal34.brute_force(p, 2, wait, z, risk, False) == cf
    assert pal34.brute_force(p, 2, wait, z, risk, True) == cf


def test_pal31_reference_can_be_beaten():
    p = np.full(3, 1.0)
    assert pal34.pal31_reference(p, 3, .5, 3.0) == 0
    assert pal34.closed_form(p, 3, .5, 3.0) == 2


def test_recorded_offline_gap_is_nonnegative():
    r = load("results/pal34.json")["offline_reference"]
    assert r["exact_optimum_mean"] >= r["pal31_reference_mean"]
    assert r["pal31_reference_mean"] == pytest.approx(
        load("results/pal31.json")["by_evaluation_model"]["batch"]["offline_optimum"])


# ---------------------------------------------------------------- PAL-38
def test_best_fixed_policy_comes_from_other_archives():
    r = load("results/pal38.json")
    assert r["development_seed"] != r["evaluation_seed"]


def test_clairvoyant_selection_bounds_the_selector():
    for m in load("results/pal38.json")["models"].values():
        u = m["utility"]
        assert u["clairvoyant_selection_within_class"] + 1e-12 >= max(u["matched_selector"], u["best_fixed"])


# ---------------------------------------------------------------- calibrated re-evaluation
def test_all_predeclared_cells_are_reported():
    cells = load("results/pal31_calibrated.json")["cells"]
    keys = {(c["profile"], c["scenario"], c["lambda"]) for c in cells}
    assert len(cells) == len(keys) == 60


def test_no_policy_matters_when_the_window_covers_the_pass():
    for c in load("results/pal31_calibrated.json")["cells"]:
        if c["lambda"] == .5:
            vals = list(c["mean_utility"].values())
            assert max(vals) - min(vals) < 1e-12


@pytest.mark.parametrize("scenario", cal.SCENARIOS)
def test_deadline_scenarios_stay_in_range(scenario):
    rng = np.random.default_rng(1)
    size = rng.lognormal(0, 2, 400)
    kind = rng.choice(["wheel", "sdist", "other"], 400)
    e = cal.deadlines(rng, scenario, size, kind)
    assert e.min() >= .5 and e.max() <= 20


def test_correlated_scenarios_have_the_stated_sign():
    rng = np.random.default_rng(2)
    size = rng.lognormal(0, 2, 2000)
    kind = np.full(2000, "wheel")
    rank = np.argsort(np.argsort(size))
    b = np.corrcoef(rank, cal.deadlines(rng, "B", size, kind))[0, 1]
    c = np.corrcoef(rank, cal.deadlines(rng, "C", size, kind))[0, 1]
    assert b > .5 and c < -.5


def test_starting_earlier_never_delays_a_commit_of_a_processed_record():
    p = np.ones(4)
    expiry = np.full(4, 100.0)
    on_time = cal.commits(np.arange(4), p, expiry)
    early = cal.commits(np.arange(4), p, expiry, start=-2.0)
    assert np.all(early == on_time - 2)
