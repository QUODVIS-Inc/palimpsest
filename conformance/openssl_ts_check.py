"""Check the RFC 3161 timestamp tokens that palimpsest issues with OpenSSL's own verifier (`openssl ts -verify`).

    python -I conformance/openssl_ts_check.py            # needs the `openssl` command line tool

For several records: the token over the record's SHA-256 must verify against the simulated TSA's certificate,
and must fail for changed data, a changed token and a different TSA certificate. Only ECDSA tokens are checked:
the OpenSSL command line used here does not know ML-DSA.
"""
import hashlib
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.getcwd())

from cryptography import x509                                   # noqa: E402
from cryptography.hazmat.primitives import serialization        # noqa: E402

from palimpsest.algs import ECDSA                                # noqa: E402
from palimpsest.model import Scenario                            # noqa: E402
from palimpsest.schemes import Ctx                               # noqa: E402


def verify(tok, data, cert_pem, d):
    p = lambda n, b: (open(os.path.join(d, n), "wb").write(b), os.path.join(d, n))[1]
    r = subprocess.run(["openssl", "ts", "-verify", "-token_in", "-in", p("t.der", tok), "-data", p("d.bin", data),
                        "-CAfile", p("ca.pem", cert_pem)], capture_output=True, text=True)
    return r.returncode == 0 and "Verification: OK" in r.stdout, (r.stdout + r.stderr).strip().splitlines()[-1:]


def main():
    ctx, other = Ctx(Scenario("ts", {})), Ctx(Scenario("ts2", {}))
    results = []
    with tempfile.TemporaryDirectory() as d:
        for i in range(8):
            data = f"SYNTHETIC-RECORD|{i}|".encode() + os.urandom(64)
            tok = ctx.tsa_token(ECDSA, "sha256", hashlib.sha256(data).digest(), i)
            other.tsa_token(ECDSA, "sha256", b"\0" * 32, 0)
            pem = x509.load_der_x509_certificate(ctx.tsa_cert[0]).public_bytes(serialization.Encoding.PEM)
            pem2 = x509.load_der_x509_certificate(other.tsa_cert[0]).public_bytes(serialization.Encoding.PEM)
            bad_tok = bytearray(tok)
            bad_tok[-5] ^= 1
            cases = [("genuine", tok, data, pem, True), ("changed data", tok, data + b"!", pem, False),
                     ("changed token", bytes(bad_tok), data, pem, False), ("other TSA certificate", tok, data, pem2, False)]
            for name, t, dd, cp, want in cases:
                ok, msg = verify(t, dd, cp, d)
                results.append((i, name, want, ok, msg))
    good = sum(1 for r in results if r[2] == r[3])
    for r in results:
        if r[2] != r[3]:
            print("MISMATCH", r)
    print(f"openssl ts -verify agreed with the expected verdict in {good} of {len(results)} cases "
          f"({subprocess.run(['openssl', 'version'], capture_output=True, text=True).stdout.strip()})")
    return 0 if good == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
