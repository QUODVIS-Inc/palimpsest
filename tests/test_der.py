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
