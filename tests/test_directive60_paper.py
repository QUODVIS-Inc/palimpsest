"""The headline numbers in docs/PAPER_EVIDENCE.md match the committed result files, and Figure 1's counts are right."""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOC = (ROOT / "docs" / "PAPER_EVIDENCE.md").read_text()


def res(n):
    return json.loads((ROOT / "results" / f"{n}.json").read_text())


def one(rows, **kw):
    return next(r for r in rows if all(r[k] == v for k, v in kw.items()))


P49 = res("pal49")
G1 = one(P49["per_object_and_batch"], profile="host", structure="G1", **{"lambda": 2.0})["gain_points"]
G3 = one(P49["per_object_and_batch"], profile="host", structure="G3:1000", **{"lambda": 2.0})["gain_points"]
G2 = one(P49["fixed_units"], profile="host", **{"lambda": 2.0})


def act(profile, key):
    return one(P49["interventions"], profile=profile, structure="G1", **{"lambda": 2.0})["gain_points"][key]["mean"]


@pytest.mark.parametrize("text,value", [
    ("47.1 points on average", G1["mean"]), ("45.6-48.4", G1["p025"]), ("45.6-48.4", G1["p975"]),
    ("45.7-48.5", G3["p025"]), ("45.7-48.5", G3["p975"]),
    ("95.2% of", 100 * G2["rule_utility"]["time per file first"]), ("mean of 47.7%", 100 * G2["reference_utility"]["mean"]),
    ("12.3-84.6%", 100 * G2["reference_utility"]["p025"]), ("12.3-84.6%", 100 * G2["reference_utility"]["p975"]),
    ("76.3%", 100 * G2["rule_utility"]["fewest files first"]),
    ("gained 36.3 points", act("host", "bandwidth x2")), ("and 1.8 on", act("high-latency", "bandwidth x2")),
    ("gained 0.8 and 34.9", act("host", "overhead x1/2")), ("gained 0.8 and 34.9", act("high-latency", "overhead x1/2")),
    ("43.4 to 48.4", res("pal44")["project_cluster_bootstrap"]["gain_points"]["p025"]),
    ("43.4 to 48.4", res("pal44")["project_cluster_bootstrap"]["gain_points"]["p975"]),
    ("reduced it to 24.0", res("pal44")["synthetic_tails"]["Pareto alpha 1.5, matched median"]["gain_points"]),
])
def test_number_is_in_the_document_and_in_the_result(text, value):
    assert text in " ".join(DOC.split())
    printed = [float(x) for x in __import__("re").findall(r"\d+\.\d+", text)]
    assert min(abs(value - p) for p in printed) <= .051


def test_figure_1_counts():
    pytest.importorskip("matplotlib")
    sys.path.insert(0, str(ROOT / "scripts"))
    from figures60 import usable
    assert usable([[3], [1], [1], [1], [1], [1]], 5.2) == 3 and usable([[1], [1], [1], [1], [1], [3]], 5.2) == 5
    assert usable([[3], [1, 1, 1], [1, 1]], 5.2) == 1 and usable([[1, 1], [1, 1, 1], [3]], 5.2) == 5
    assert usable([[3, 1], [1, 1], [1, 1]], 5.2) == 2 and usable([[1, 1], [1, 1], [1, 3]], 5.2) == 4
    assert usable([[3, 1, 1, 1, 1, 1]], 5.2) == usable([[1, 1, 1, 1, 1, 3]], 5.2) == 0
