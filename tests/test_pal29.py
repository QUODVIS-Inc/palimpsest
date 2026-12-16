"""PAL-29: aggregation and estimands."""
import json
import math
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "results" / "pal29.json").read_text())["policies"]
# Figures recomputed by the Research Lead in an independent JavaScript implementation (Directive 5.1, section 1).
EXTERNAL = {"on-warning": (37356, 48882, 0.09380530360292283, 0.06754571026722926),
            "deadline-5": (28453, 40360, 0.09713312547241135, 0.06977848101265823)}


@pytest.mark.parametrize("policy", EXTERNAL)
def test_matches_the_independent_recomputation(policy):
    live, newest, macro, micro = EXTERNAL[policy]
    s = D[policy]
    assert s["environments"]["eligible"] == 2520 and s["at_risk_records"] == 170640
    assert s["orders"]["oldest-live-first"]["continuous_by_renewal"] == live
    assert s["orders"]["newest-first"]["continuous_by_renewal"] == newest
    p = s["paired"]["newest-first minus oldest-live-first"]
    assert math.isclose(p["macro_difference"], macro, rel_tol=1e-12)
    assert math.isclose(p["micro_difference"], micro, rel_tol=1e-12)


@pytest.mark.parametrize("policy", EXTERNAL)
def test_environments_without_at_risk_records_are_excluded_and_counted(policy):
    e = D[policy]["environments"]
    assert e["excluded_no_at_risk_records"] == 720 == e["total"] - e["eligible"]


@pytest.mark.parametrize("policy", EXTERNAL)
def test_counts_are_internally_consistent(policy):
    for p in D[policy]["paired"].values():
        assert p["win"] + p["tie"] + p["loss"] == 2520 == sum(p["distribution"].values())


@pytest.mark.parametrize("policy", EXTERNAL)
def test_natural_successes_do_not_depend_on_the_order(policy):
    assert {r["continuous_by_expiry_before_break"] for r in D[policy]["orders"].values()} == {209520}
