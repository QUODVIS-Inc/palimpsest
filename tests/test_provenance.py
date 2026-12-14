"""Provenance: the record must name what the numbers depended on, and the determinism claim must be true."""
import json
import os

from palimpsest import provenance


def test_every_artefact_names_the_command_that_regenerates_it():
    for path, cmd in provenance.ARTEFACTS.items():
        assert cmd and (cmd.startswith("python") or "reproduce.sh" in cmd), path


def test_the_record_pins_the_environment():
    d = provenance.collect()
    assert d["palimpsest"] and d["python"] and d["git"]["commit"]
    assert set(d["packages"]) >= {"cryptography", "pqcrypto", "kyber-py"}
    assert d["crypto_backends"]["ml-kem-768 available"]


def test_deterministic_documents_are_byte_identical_when_regenerated(tmp_path):
    """The claim REPRODUCE.md makes, checked on the two cheapest documents."""
    from palimpsest import estimates, implcheck, protocol
    a, b = tmp_path / "a.md", tmp_path / "b.md"
    estimates.write_md(str(a))
    estimates.write_md(str(b))
    assert a.read_bytes() == b.read_bytes()
    d1 = protocol.run(protocol.REFERENCE[:2], seeds=range(30))
    d2 = protocol.run(protocol.REFERENCE[:2], seeds=range(30))
    assert d1["cells"] == d2["cells"]
    # the implementation checks are deterministic apart from the timing line, which says so itself
    r1 = [r for r in implcheck.check_kem("x25519", __import__("palimpsest.conf", fromlist=["KEMS"]).KEMS["x25519"])
          if "timing" not in r["check"]]
    r2 = [r for r in implcheck.check_kem("x25519", __import__("palimpsest.conf", fromlist=["KEMS"]).KEMS["x25519"])
          if "timing" not in r["check"]]
    assert [x["pass"] for x in r1] == [x["pass"] for x in r2]


def test_the_document_says_what_is_not_reproducible(tmp_path):
    p = tmp_path / "R.md"
    provenance.write_md(provenance.collect(), str(p))
    md = p.read_text()
    assert "not** byte-reproducible" in md or "not byte-reproducible" in md
    assert "What is not pinned here" in md


def test_the_reproduce_script_exists_and_covers_every_artefact():
    src = open(os.path.join(os.path.dirname(provenance.__file__), "..", "scripts", "reproduce.sh")).read()
    for cmd in set(provenance.ARTEFACTS.values()):
        if cmd.startswith("python"):
            assert cmd.split("--")[0].strip() in src, cmd
