"""The report card: right type and leaderboard, scores, placement, diagnosis that follows the evidence, limits."""
import json

from palimpsest import evaluate


def test_paired_p_and_wilson():
    assert evaluate.paired_p([1] * 10, [0] * 10) == (10, 2 / 1024)
    assert evaluate.paired_p([1, 0], [1, 0]) == (0, 1.0)
    p, lo, hi = evaluate.wilson(0, 60)
    assert p == 0 and lo == 0 and 0.05 < hi < 0.07


def test_scheme_report(tmp_path):
    evaluate.main(["scheme", "--track", "confidentiality", "--plugin", "examples.conf_submission:MlKemThenHybrid",
                   "--n-scenarios", "12", "--out", str(tmp_path)])
    r = json.load(open(tmp_path / "report.json"))
    assert r["meta"]["kind"] == "scheme" and r["meta"]["leaderboard"] == "confidentiality schemes"
    assert not any(e.startswith("agent:") for e in r["placement"]["order"])
    md = (tmp_path / "REPORT.md").read_text()
    for h in ("## Scores", "## Placement", "## Diagnosis and suggestions", "## Evidence", "## Limits"):
        assert h in md


def test_agent_report_and_bad_agent_diagnosis(tmp_path):
    evaluate.main(["agent", "--agent", "tests.test_agents:Garbage", "--n-scenarios", "10", "--out", str(tmp_path)])
    r = json.load(open(tmp_path / "report.json"))
    assert r["meta"]["kind"] == "agent" and r["meta"]["leaderboard"] == "confidentiality agents"
    assert all(e.startswith("agent:") for e in r["placement"]["order"])
    codes = {d[1]: d[0] for d in r["diagnosis"]}
    assert codes.get("G1") == "critical"
    assert any("Agents are compared with scripted baseline agents" in x for x in r["limits"])
