"""RFC 4998 evidence records and RFC 3161 timestamp tokens as real DER (needs asn1crypto and cryptography).

Tokens are CMS SignedData with a TSTInfo, signed with the key of the simulated timestamp authority:
ECDSA P-256 gets a self-signed certificate and the usual signed attributes (content type, message digest,
signing-certificate-v2); ML-DSA-65 tokens carry the draft OID id-ml-dsa-65 and no certificate, since the
tools used for checking cannot read them. genTime is 1 January of calendar year 2026 + simulation year."""
import datetime as dt
import hashlib

from asn1crypto import algos, cms, core, tsp
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from .algs import ECDSA, MLDSA, SLH, _ec_sk

YEAR0 = 2026
HASH_OID = {"sha1": "1.3.14.3.2.26", "sha256": "2.16.840.1.101.3.4.2.1", "sha512": "2.16.840.1.101.3.4.2.3", "sha3-512": "2.16.840.1.101.3.4.2.10"}
SIG_OID = {ECDSA: "1.2.840.10045.4.3.2", MLDSA: "2.16.840.1.101.3.4.3.18", SLH: "2.16.840.1.101.3.4.3.20"}
OID_SIG = {v: k for k, v in SIG_OID.items()}
POLICY = "1.3.6.1.4.1.55555.1"


def tlv(tag, body):
    n = len(body)
    if n < 128:
        ln = bytes([n])
    else:
        b = n.to_bytes((n.bit_length() + 7) // 8, "big")
        ln = bytes([0x80 | len(b)]) + b
    return bytes([tag]) + ln + body


def alg_id(hid):
    return algos.DigestAlgorithm({"algorithm": HASH_OID[hid]}).dump()


def self_signed_cert(sk_der, name):
    sk = _ec_sk(sk_der)
    n = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = dt.datetime(1990, 1, 1)
    c = (x509.CertificateBuilder().subject_name(n).issuer_name(n).public_key(sk.public_key())
         .serial_number(1).not_valid_before(now).not_valid_after(dt.datetime(2099, 1, 1))
         .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.TIME_STAMPING]), critical=True)
         .add_extension(x509.KeyUsage(True, False, False, False, False, False, False, False, False), critical=True)
         .sign(sk, hashes.SHA256()))
    return c.public_bytes(serialization.Encoding.DER)


def empty_crl(sk_der, name):
    sk = _ec_sk(sk_der)
    n = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    c = (x509.CertificateRevocationListBuilder().issuer_name(n).last_update(dt.datetime(1990, 1, 1))
         .next_update(dt.datetime(2099, 1, 1)).sign(sk, hashes.SHA256()))
    return c.public_bytes(serialization.Encoding.DER)


def gen_time(year):
    """A simulation year (int) becomes 1 January of YEAR0 + year; a datetime is used as given."""
    if isinstance(year, dt.datetime):
        return year if year.tzinfo else year.replace(tzinfo=dt.timezone.utc)
    return dt.datetime(YEAR0 + year, 1, 1, tzinfo=dt.timezone.utc)


def make_token(alg, hid, imprint, year, sign_fn, cert_der=None, serial=1, crl_der=None):
    """DER ContentInfo holding a TimeStampToken; sign_fn signs the DER of the signed attributes."""
    tst = tsp.TSTInfo({"version": "v1", "policy": POLICY,
                       "message_imprint": {"hash_algorithm": {"algorithm": HASH_OID[hid]}, "hashed_message": imprint},
                       "serial_number": serial, "gen_time": gen_time(year)})
    tst_der = tst.dump()
    attrs = [{"type": "content_type", "values": ["1.2.840.113549.1.9.16.1.4"]},
             {"type": "message_digest", "values": [hashlib.sha256(tst_der).digest()]}]
    if cert_der is not None:
        attrs.append({"type": "signing_certificate_v2", "values": [{"certs": [{"cert_hash": hashlib.sha256(cert_der).digest()}]}]})
    sattrs = cms.CMSAttributes(attrs)
    sig = sign_fn(sattrs.dump())
    if cert_der is not None:
        c = x509.load_der_x509_certificate(cert_der)
        from asn1crypto import x509 as ax
        acert = ax.Certificate.load(cert_der)
        sid = cms.SignerIdentifier({"issuer_and_serial_number": {"issuer": acert.issuer, "serial_number": acert.serial_number}})
        certs = [cms.CertificateChoices({"certificate": acert})]
    else:
        sid = cms.SignerIdentifier({"subject_key_identifier": b"\x00" * 20})
        certs = []
    si = cms.SignerInfo({"version": "v1" if cert_der is not None else "v3", "sid": sid,
                         "digest_algorithm": {"algorithm": "sha256"}, "signed_attrs": sattrs,
                         "signature_algorithm": {"algorithm": SIG_OID[alg]}, "signature": sig})
    sd = {"version": "v3", "digest_algorithms": [{"algorithm": "sha256"}],
          "encap_content_info": {"content_type": "1.2.840.113549.1.9.16.1.4", "content": core.ParsableOctetString(tst_der)},
          "signer_infos": [si]}
    if certs:
        sd["certificates"] = certs
        if crl_der is not None:
            from asn1crypto import crl as acrl
            sd["crls"] = [cms.RevocationInfoChoice({"crl": acrl.CertificateList.load(crl_der)})]
    return cms.ContentInfo({"content_type": "signed_data", "content": sd}).dump()


def parse_token(der):
    """(alg, hash id, imprint, year, signed-attrs DER, signature, message-digest ok) or None."""
    try:
        sd = cms.ContentInfo.load(der)["content"]
        si = sd["signer_infos"][0]
        enc = sd["encap_content_info"]["content"]
        tst = tsp.TSTInfo.load(enc.contents)
        alg = OID_SIG.get(si["signature_algorithm"]["algorithm"].dotted)
        hid = {v: k for k, v in HASH_OID.items()}.get(tst["message_imprint"]["hash_algorithm"]["algorithm"].dotted)
        md = [a["values"][0].native for a in si["signed_attrs"] if a["type"].native == "message_digest"][0]
        return (alg, hid, tst["message_imprint"]["hashed_message"].native, tst["gen_time"].native.year - YEAR0,
                si["signed_attrs"].untag().dump(), si["signature"].native, md == hashlib.sha256(enc.contents).digest())
    except Exception:
        return None


def ats_der(hid, lists, token, with_alg):
    body = b""
    if with_alg:
        body += tlv(0xA0, alg_id(hid)[2:] if alg_id(hid)[1] < 128 else alg_id(hid)[3:])
    if lists:
        body += tlv(0xA2, b"".join(tlv(0x30, b"".join(tlv(0x04, h) for h in grp)) for grp in lists))
    return tlv(0x30, body + token)


def chain_der(hid, atss):
    """atss: list of (lists, token DER)."""
    return tlv(0x30, b"".join(ats_der(hid, l, t, i == 0) for i, (l, t) in enumerate(atss)))


def sequence_der(chains):
    """ArchiveTimeStampSequence from [(hid, [(lists, token DER), ...]), ...]."""
    return tlv(0x30, b"".join(chain_der(h, a) for h, a in chains))


def evidence_record_der(chains):
    hids = sorted({h for h, _ in chains})
    return tlv(0x30, tlv(0x02, b"\x01") + tlv(0x30, b"".join(alg_id(h) for h in hids)) + sequence_der(chains))
