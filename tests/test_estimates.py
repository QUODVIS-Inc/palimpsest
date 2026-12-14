"""Published estimates stay citations: they must never become a break year, a probability, or a default."""
import ast
import pathlib

import pytest

from palimpsest import estimates


def test_every_estimate_states_its_cost_model_and_source():
    assert len(estimates.ESTIMATES) >= 8
    for e in estimates.ESTIMATES:
        for field in ("algorithm", "quantity", "value", "model", "source", "url", "year"):
            assert e.get(field), (e.get("algorithm"), field)
        assert e["url"].startswith("https://")


def test_estimates_are_never_imported_by_the_scenario_generators():
    """The guard: a default set must not be able to inherit a prior from the literature."""
    root = pathlib.Path(estimates.__file__).parent
    for mod in ("conf.py", "scenarios.py", "stress.py", "stress_integrity.py", "packs.py", "model.py",
                "protocol.py", "priors.py", "runner.py", "schemes.py", "agents.py"):
        src = (root / mod).read_text()
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").endswith("estimates"):
                pytest.fail(f"{mod} imports estimates")
            if isinstance(node, ast.Import) and any(n.name.endswith("estimates") for n in node.names):
                pytest.fail(f"{mod} imports estimates")
        assert "palimpsest.estimates" not in src and "from .estimates" not in src, mod


def test_no_estimate_is_expressed_as_a_year_or_a_probability():
    for e in estimates.ESTIMATES:
        v = str(e["value"]).lower()
        assert not any(y in v for y in ("20" + str(n) for n in range(26, 99))), e
        assert "%" not in v and "probab" not in v


def test_break_families_cover_the_algorithms_actually_simulated():
    from palimpsest.conf import KEMS
    listed = {a for f in estimates.BREAK_FAMILIES for a in f["algorithms"]}
    assert {"X25519", "ML-KEM-768"} <= listed
    assert {k.lower() for k in KEMS} >= {"x25519", "ml-kem-768"}
    assert estimates.break_order()[0] == "X25519"          # thinnest published margin first


def test_the_document_states_the_rule_and_what_is_absent(tmp_path):
    p = tmp_path / "E.md"
    estimates.write_md(str(p))
    md = p.read_text()
    assert "never turned into a break year" in md
    assert "No leaderboard for attacks" in md
    for e in estimates.ESTIMATES:
        assert e["url"] in md
