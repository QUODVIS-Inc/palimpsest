"""PAL-02: the stages of accepting an action are recorded separately.

`validate` is lenient by design; ACTION_SCHEMA as published is not. Until 1.1.0 only `validate` was recorded, so
a model that always omitted `rewrap_to` and `rewrap_count` was reported as fully schema-compliant. These tests
pin both contracts and the difference between them.
"""
import json
import pathlib

import pytest

from palimpsest.agents import CHOICES, conformance, strict_errors, validate

X, W = "x25519", "x-wing-combiner"
FULL = {"new_records_kem": X, "rewrap_to": None, "rewrap_count": 0}
ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_a_complete_action_satisfies_both_contracts():
    assert strict_errors(FULL) == []
    c = conformance(FULL, X, 10)
    assert c["strict_valid"] and c["accepted"] and not c["defaulted"] and not c["clipped"]


@pytest.mark.parametrize("missing", ["new_records_kem", "rewrap_to", "rewrap_count"])
def test_each_required_field_is_a_strict_violation(missing):
    a = {k: v for k, v in FULL.items() if k != missing}
    assert ("missing:" + missing) in strict_errors(a)


def test_omitting_the_optional_looking_fields_is_accepted_but_not_strict():
    """The exact case behind SmolLM2's 85 violations."""
    a = {"new_records_kem": W}
    c = conformance(a, X, 10)
    assert c["accepted"] is True                       # the harness runs it
    assert c["strict_valid"] is False                  # the published schema does not allow it
    assert c["defaulted"] == ["rewrap_count", "rewrap_to"]
    assert c["applied"] == {"new_records_kem": W, "rewrap_to": None, "rewrap_count": 0}


def test_omitting_the_decisive_field_is_rejected_by_both():
    a = {"rewrap_to": W, "rewrap_count": 1}
    c = conformance(a, X, 10)
    assert not c["accepted"] and not c["strict_valid"] and c["fallback"]
    assert c["applied"]["new_records_kem"] == X        # the previous choice is kept


def test_extra_keys_are_a_strict_violation_only():
    a = dict(FULL, confidence=0.9)
    assert "extra-key" in strict_errors(a)
    assert conformance(a, X, 10)["accepted"] is True


def test_a_float_count_is_accepted_and_truncated_but_is_not_strict():
    """`validate` turns 1.9 into 1; the schema asks for an integer."""
    a = dict(FULL, rewrap_to=W, rewrap_count=1.9)
    assert "bad-type:rewrap_count" in strict_errors(a)
    c = conformance(a, X, 10)
    assert c["accepted"] and c["applied"]["rewrap_count"] == 1


def test_a_boolean_count_is_not_an_integer():
    assert "bad-type:rewrap_count" in strict_errors(dict(FULL, rewrap_count=True))


def test_a_negative_count_is_rejected_by_both():
    a = dict(FULL, rewrap_count=-1)
    assert "negative:rewrap_count" in strict_errors(a)
    assert conformance(a, X, 10)["accepted"] is False


def test_out_of_range_counts_are_clipped_and_recorded():
    a = dict(FULL, rewrap_to=W, rewrap_count=10 ** 6)
    c = conformance(a, X, 7)
    assert c["strict_valid"] and c["accepted"] and c["clipped"]
    assert c["requested_rewrap_count"] == 10 ** 6 and c["applied"]["rewrap_count"] == 7


def test_unknown_algorithm_names_are_rejected_by_both():
    for a in ({**FULL, "new_records_kem": "rsa-2048"}, {**FULL, "rewrap_to": "rsa-2048"}):
        assert strict_errors(a) and not conformance(a, X, 10)["accepted"]


def test_an_unparsed_reply_is_marked_as_such():
    c = conformance({"error": "no JSON in reply", "reply": "I think..."}, X, 10)
    assert not c["parsed"] and not c["strict_valid"] and not c["accepted"]
    assert strict_errors({"error": "x", "reply": "y"}) == ["unparsed-reply"]


def test_not_an_object():
    assert strict_errors(["a"]) == ["not-an-object"]
    assert conformance(["a"], X, 10)["accepted"] is False


# ------------------------------------------------------------------ the stored runs
EXPECTED = {           # run -> (decisions, accepted-invalid, strict violations, applied x25519, mean exposed)
    "qwen2.5-0.5b-instruct-q4_k_m":         (450, 156, 156, 449, 0.707556),
    "qwen2.5-0.5b-instruct-q4_k_m-schema":  (450,   0,   0, 429, 0.705778),
    "qwen2.5-1.5b-instruct-q4_k_m":         (450,   2,   2,  16, 0.223556),
    "smollm2-1.7b-instruct-q4_k_m":         (450,   0,  85, 391, 0.675111),
}


@pytest.mark.parametrize("run", sorted(EXPECTED))
def test_stored_runs_recount(run):
    """Recount every stored decision. These are the 1.1.0 runs; the figures must not drift."""
    f = ROOT / "leaderboard" / "agents" / run / "supervisory.json"
    d = json.loads(f.read_text())
    n = inv = bad = x25 = 0
    shares = []
    for scens in d["packs"].values():
        for sc in scens:
            shares.append(sc["exposed_share"])
            for dec in sc["decisions"]:
                n += 1
                inv += not validate(dec["action"], X)[3]
                bad += bool(strict_errors(dec["action"]))
                x25 += dec["applied"]["new_records_kem"] == X
    exp_n, exp_inv, exp_bad, exp_x25, exp_mean = EXPECTED[run]
    assert (n, inv, bad, x25) == (exp_n, exp_inv, exp_bad, exp_x25)
    assert len(shares) == 15                       # 5 scenarios x 3 packs: 15 trajectories, not 450 samples
    assert sum(shares) / len(shares) == pytest.approx(exp_mean, abs=5e-7)


def test_smollm2_strict_compliance_is_not_perfect():
    """The claim corrected in this PR: 1.1.0 reported SmolLM2 as fully compliant."""
    f = ROOT / "leaderboard" / "agents" / "smollm2-1.7b-instruct-q4_k_m" / "supervisory.json"
    d = json.loads(f.read_text())
    acts = [dec["action"] for scens in d["packs"].values() for sc in scens for dec in sc["decisions"]]
    bad = [a for a in acts if strict_errors(a)]
    assert len(bad) == 85
    assert all(set(strict_errors(a)) == {"missing:rewrap_to", "missing:rewrap_count"} for a in bad)
    assert len(acts) - len(bad) == 365                 # 81.1%
