import datetime as dt
from palimpsest import der, ers
from palimpsest.algs import ALGS, ECDSA


def tsa():
    pk, sk = ALGS[ECDSA].keygen()
    return pk, sk, der.self_signed_cert(sk, "t"), der.empty_crl(sk, "t")


def test_token_roundtrip_and_signature():
    pk, sk, cert, crl = tsa()
    imp = ers.hh("sha256", b"x")
    tok = der.make_token(ECDSA, "sha256", imp, 3, lambda m: ALGS[ECDSA].sign(sk, m), cert, 1, crl)
    alg, hid, got, year, sattrs, sig, md_ok = der.parse_token(tok)
    assert (alg, hid, got, year, md_ok) == (ECDSA, "sha256", imp, 3, True)
    assert ALGS[ECDSA].verify(pk, sattrs, sig)
    assert not ALGS[ECDSA].verify(pk, sattrs + b"x", sig)


def test_exact_gen_time():
    pk, sk, cert, crl = tsa()
    when = dt.datetime(2012, 6, 1)
    tok = der.make_token(ECDSA, "sha256", ers.hh("sha256", b"x"), when, lambda m: ALGS[ECDSA].sign(sk, m), cert)
    assert der.parse_token(tok)[3] == 2012 - der.YEAR0


def test_evidence_record_is_der_sequence():
    pk, sk, cert, crl = tsa()
    tok = der.make_token(ECDSA, "sha256", ers.hh("sha256", b"x"), 0, lambda m: ALGS[ECDSA].sign(sk, m), cert)
    er = der.evidence_record_der([("sha256", [([], tok)])])
    assert er[0] == 0x30 and len(er) > len(tok)


def test_ers_scheme_evidence_is_a_der_record_that_verifies():
    from asn1crypto import parser
    from palimpsest.model import H1, Scenario
    from palimpsest.runner import make_records
    from palimpsest.schemes import Ctx, Ers
    sc = Scenario("t", break_years={}, hash_breaks={H1: 3}, advisory_lead=1, horizon=6)
    e = Ers(Ctx(sc))
    recs = make_records(12, sc.create_years, 1)
    for y in range(sc.horizon + 1):
        if y in recs:
            e.ingest(y, recs[y])
        e.step(y)
    rid, content, yr = recs[0][0]
    ev = e.evidence(rid)
    assert [c["hid"] for c in ev["chains"]] == ["sha256", "sha3-512"]
    assert e.verify(content, yr, ev, sc.horizon) and not e.verify(content + b"x", yr, ev, sc.horizon)
    der_bytes = e.evidence_record_der(rid)
    assert parser.parse(der_bytes)[2] == 16 and len(parser.parse(der_bytes)[3] + parser.parse(der_bytes)[4]) == len(der_bytes)
