"""PAL-12 regression: a bootstrap mean once overwrote the split manifest and was published as a hash."""
import importlib.util
import json
import pathlib
import re
from collections import Counter

from palimpsest.envs import manifest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUMMARY = json.loads((ROOT / "results" / "h2_summary.json").read_text())


def _script(name):
    spec = importlib.util.spec_from_file_location(f"_script_{name}", ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _expected():
    return manifest(dict(Counter(r["family"] for r in SUMMARY["confirmation"])))


def test_published_manifest_is_a_sha256_hex_string():
    value = SUMMARY["manifest"]
    assert type(value) is str
    assert re.fullmatch(r"[0-9a-f]{64}", value)


def test_published_manifest_matches_the_regenerated_split():
    assert SUMMARY["manifest"] == _expected()


def test_h2_document_header_and_provenance_carry_the_same_manifest():
    text = (ROOT / "H2.md").read_text()
    assert re.findall(r"Split manifest `([^`]*)`", text) == [_expected()]
    assert re.findall(r"^  \* `manifest` = `([^`]*)`$", text, re.M) == [_expected()]


def test_summary_writer_does_not_alter_the_manifest():
    h2 = _script("h2")
    out = h2.summary("ab" * 32, [], [])
    assert out["manifest"] == "ab" * 32


def test_check_stale_rejects_a_corrupted_manifest(tmp_path, monkeypatch):
    cs = _script("check_stale")
    (tmp_path / "results").mkdir()
    (tmp_path / "scripts").symlink_to(ROOT / "scripts")
    (tmp_path / "H456.md").write_text((ROOT / "H456.md").read_text())
    (tmp_path / "H2.md").write_text((ROOT / "H2.md").read_text())
    bad = {**SUMMARY, "manifest": -0.00625}
    (tmp_path / "results" / "h2_summary.json").write_text(json.dumps(bad))
    monkeypatch.setattr(cs, "ROOT", tmp_path)
    errors = cs.manifest_errors()
    assert len(errors) == 1 and "h2_summary.json" in errors[0]
