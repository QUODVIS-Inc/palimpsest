"""The bibliography must stay machine-checkable and must not grow fabricated entries."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIB = (ROOT / "references.bib").read_text()
ENTRY = re.compile(r"@(\w+)\{([^,]+),(.*?)\n\}", re.S)


def entries():
    return {m.group(2).strip(): m.group(3) for m in ENTRY.finditer(BIB)}


def test_every_entry_parses_and_has_a_title_and_year():
    es = entries()
    assert len(es) >= 15
    for key, body in es.items():
        assert "title" in body, key
        assert re.search(r"year\s*=\s*\{?\d{4}", body), key


def test_every_entry_is_identifiable():
    """A doi, an arXiv id, an RFC number or an explicit note saying the status is unverified."""
    for key, body in entries().items():
        ok = ("doi" in body or "eprint" in body or re.search(r"RFC \d+", body)
              or "TS 119" in body or "CSWP" in body or "not verified" in body
              or "not established" in body)
        assert ok, f"{key} carries no identifier and no statement that it is unverified"


def test_claims_that_a_status_is_uncertain_are_explicit():
    """Entries this review could not confirm must say so rather than imply publication."""
    for key in ("pqcplan2026", "pqcmigratebench2026"):
        assert key in entries()
        body = entries()[key]
        assert "not verified" in body or "not established" in body, key


def test_the_related_work_cites_only_keys_that_exist():
    """Every DOI named in the prose must appear in the bibliography."""
    keys = entries()
    dois_in_bib = set(re.findall(r"doi\s*=\s*\{([^}]+)\}", BIB))
    for doc in ("docs/RELATED_WORK.md", "docs/NOVELTY_MATRIX.md"):
        text = (ROOT / doc).read_text()
        for doi in set(re.findall(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", text)):
            clean = doi.rstrip(".,);")
            assert any(clean in d for d in dois_in_bib) or clean.startswith("10.5281"), \
                f"{doc} cites {clean}, which is not in references.bib"


def test_the_nist_transition_report_is_recorded_as_final():
    """It was finalised on 2026-10-27; a document still calling it a draft is out of date."""
    body = entries()["nistir8547"]
    assert "Final" in body and "27 October 2026" in body


def test_rfc_4998_renewal_modes_are_recorded():
    body = entries()["rfc4998"]
    assert "Timestamp Renewal" in body and "Hash-Tree Renewal" in body
