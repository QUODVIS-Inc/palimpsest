"""Implementation checks: they must actually detect a broken implementation, and never claim more than they saw."""
import pytest

from palimpsest import implcheck
from palimpsest.conf import KEMS


class BrokenAcceptsAnything:
    """A KEM that returns the same secret whatever key or ciphertext it is given."""
    components = ("x25519",)

    def keygen(self):
        return b"pk" + bytes(30), b"sk" + bytes(30)

    def encaps(self, pk):
        return b"S" * 32, b"C" * 32

    def decaps(self, sk, ct):
        return b"S" * 32


def _by(rows):
    return {r["check"]: r for r in rows}


def test_the_checks_catch_an_implementation_that_accepts_anything():
    rows = _by(implcheck.check_kem("broken", BrokenAcceptsAnything()))
    assert not rows["wrong key"]["pass"] and not rows["corrupted ciphertext"]["pass"]
    assert not rows["truncated ciphertext"]["pass"] and not rows["oversized ciphertext"]["pass"]
    assert not rows["distinct keys"]["pass"]
    assert rows["round trip"]["pass"]              # it is consistent, just not secure


@pytest.mark.parametrize("name", sorted(KEMS))
def test_every_shipped_kem_passes(name):
    for r in implcheck.check_kem(name, KEMS[name]):
        assert r["pass"], (name, r["check"], r["detail"])


def test_the_record_format_is_bound_to_its_record():
    rows = _by(implcheck.check_aead_binding())
    for k in ("wrapped key is bound to its record", "record identifier is authenticated",
              "ciphertext is authenticated", "nonces are not reused"):
        assert rows[k]["pass"], (k, rows[k]["detail"])


def test_every_check_names_the_document_it_comes_from():
    d = implcheck.run(kems=["ml-kem-768"])
    rows = [r for v in d["results"].values() for r in v]
    assert rows and all(r["source"] and r["requirement"] for r in rows)
    timing = [r for r in rows if "timing" in r["check"]]
    assert timing and all("not a side-channel" in r["source"] for r in timing)


def test_the_report_says_what_it_does_not_cover(tmp_path):
    d = implcheck.run(kems=["x25519"])
    p = tmp_path / "IMPL.md"
    implcheck.write_md(d, str(p))
    md = p.read_text()
    assert "Not a side-channel or fault-injection evaluation" in md
    assert "checks pass" in md
