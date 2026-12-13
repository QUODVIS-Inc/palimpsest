"""Interchangeable implementations of the post-quantum primitives, from independent code bases.

  ML-KEM-768   pqclean  (PQClean C code via `pqcrypto`)          default
               openssl  (OpenSSL via `cryptography` >= 46)
               kyberpy  (pure-Python `kyber-py`, written from FIPS 203)
  ML-DSA-65    pqclean  (PQClean via `pqcrypto`)                 default
               openssl  (OpenSSL via `cryptography` >= 46)
  X-Wing       xwing-spec: draft-connolly-cfrg-xwing-kem-11 exactly (SHAKE256 seed expansion, derandomised
               ML-KEM-768 from `kyber-py`, X25519 from `cryptography`); checked against the draft's test vectors
               (conformance/xwing_vectors.py) and the draft's own Python reference.

Select with the environment variables PALIMPSEST_MLKEM and PALIMPSEST_MLDSA (or the runners' --mlkem / --mldsa
options). Outcomes must not depend on the choice; tests/test_impls.py checks cross-implementation interoperability
(keys, ciphertexts and signatures made by one implementation are accepted by the others).
"""
import hashlib
import os

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey

MLKEM_IMPLS = ("pqclean", "openssl", "kyberpy")
MLDSA_IMPLS = ("pqclean", "openssl")


def available(kind):
    out = []
    for name in (MLKEM_IMPLS if kind == "mlkem" else MLDSA_IMPLS):
        try:
            (mlkem if kind == "mlkem" else mldsa)(name)
            out.append(name)
        except ImportError:
            pass
    return out


# ------------------------------------------------------------------ ML-KEM-768
class _PqcleanKem:
    name = "pqclean"

    def __init__(self):
        from pqcrypto.kem import ml_kem_768
        self.m = ml_kem_768

    def keygen(self):
        return self.m.keygen()                       # (ek, dk)

    def encaps(self, ek):
        ct, ss = self.m.encaps(ek)
        return ss, ct

    def decaps(self, dk, ct):
        return self.m.decaps(dk, ct)


class _OpensslKem:
    """Decapsulation keys are the 64-byte seed (d || z), the form OpenSSL stores."""
    name = "openssl"

    def __init__(self):
        from cryptography.hazmat.primitives.asymmetric import mlkem
        self.m = mlkem

    def keygen(self):
        sk = self.m.MLKEM768PrivateKey.generate()
        return sk.public_key().public_bytes_raw(), sk.private_bytes_raw()

    def from_seed(self, seed):
        sk = self.m.MLKEM768PrivateKey.from_seed_bytes(seed)
        return sk.public_key().public_bytes_raw(), seed

    def encaps(self, ek):
        ss, ct = self.m.MLKEM768PublicKey.from_public_bytes(ek).encapsulate()
        return ss, ct

    def decaps(self, dk, ct):
        return self.m.MLKEM768PrivateKey.from_seed_bytes(dk).decapsulate(ct)


class _KyberpyKem:
    name = "kyberpy"

    def __init__(self):
        from kyber_py.ml_kem import ML_KEM_768
        self.m = ML_KEM_768

    def keygen(self):
        return self.m.keygen()

    def from_seed(self, seed):
        return self.m.key_derive(seed)

    def encaps(self, ek):
        ss, ct = self.m.encaps(ek)
        return ss, ct

    def decaps(self, dk, ct):
        return self.m.decaps(dk, ct)


_KEM = {"pqclean": _PqcleanKem, "openssl": _OpensslKem, "kyberpy": _KyberpyKem}
_cache = {}


def mlkem(name=None):
    name = name or os.environ.get("PALIMPSEST_MLKEM", "pqclean")
    if name not in _KEM:
        raise ValueError(f"unknown ML-KEM implementation {name}; choose from {MLKEM_IMPLS}")
    key = ("kem", name)
    if key not in _cache:
        _cache[key] = _KEM[name]()
    return _cache[key]


# ------------------------------------------------------------------ ML-DSA-65
class _PqcleanDsa:
    name = "pqclean"

    def __init__(self):
        from pqcrypto.sign import ml_dsa_65
        self.m = ml_dsa_65

    def keygen(self):
        return self.m.keygen()                       # (pk, sk)

    def sign(self, sk, msg):
        for attempt in range(8):                     # the PQClean wrapper rarely gives up; retry with fresh randomness
            try:
                return self.m.sign(sk, msg)
            except ValueError:
                if attempt == 7:
                    raise

    def verify(self, pk, msg, sig):
        try:
            self.m.verify(pk, msg, sig)
            return True
        except Exception:
            return False


class _OpensslDsa:
    """Private keys are the 32-byte seed, the form OpenSSL stores."""
    name = "openssl"

    def __init__(self):
        from cryptography.hazmat.primitives.asymmetric import mldsa
        self.m = mldsa

    def keygen(self):
        sk = self.m.MLDSA65PrivateKey.generate()
        return sk.public_key().public_bytes_raw(), sk.private_bytes_raw()

    def sign(self, sk, msg):
        return self.m.MLDSA65PrivateKey.from_seed_bytes(sk).sign(msg)

    def verify(self, pk, msg, sig):
        try:
            self.m.MLDSA65PublicKey.from_public_bytes(pk).verify(sig, msg)
            return True
        except Exception:
            return False


_DSA = {"pqclean": _PqcleanDsa, "openssl": _OpensslDsa}


def mldsa(name=None):
    name = name or os.environ.get("PALIMPSEST_MLDSA", "pqclean")
    if name not in _DSA:
        raise ValueError(f"unknown ML-DSA implementation {name}; choose from {MLDSA_IMPLS}")
    key = ("dsa", name)
    if key not in _cache:
        _cache[key] = _DSA[name]()
    return _cache[key]


# ------------------------------------------------------------------ X-Wing, as specified
XWING_LABEL = bytes.fromhex("5c2e2f2f5e5c")


def _x25519_pub(sk):
    return X25519PrivateKey.from_private_bytes(sk).public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def _x25519(sk, pk):
    return X25519PrivateKey.from_private_bytes(sk).exchange(X25519PublicKey.from_public_bytes(pk))


class XWingSpec:
    """X-Wing as in draft-connolly-cfrg-xwing-kem-11: 32-byte decapsulation key, 1216-byte encapsulation key,
    1120-byte ciphertext, 32-byte shared secret. Derandomised functions are exposed for the test vectors."""

    def __init__(self):
        from kyber_py.ml_kem import ML_KEM_768
        self.m = ML_KEM_768

    def expand(self, seed):
        e = hashlib.shake_256(seed).digest(96)
        ek_m, dk_m = self.m.key_derive(e[0:64])
        sk_x = e[64:96]
        return dk_m, sk_x, ek_m, _x25519_pub(sk_x)

    def keygen_derand(self, seed):
        assert len(seed) == 32
        _, _, ek_m, pk_x = self.expand(seed)
        return ek_m + pk_x, seed                     # (pk, sk)

    def keygen(self):
        return self.keygen_derand(os.urandom(32))

    @staticmethod
    def combiner(ss_m, ss_x, ct_x, pk_x):
        return hashlib.sha3_256(ss_m + ss_x + ct_x + pk_x + XWING_LABEL).digest()

    def encaps_derand(self, pk, eseed):
        assert len(pk) == 1216 and len(eseed) == 64
        pk_m, pk_x = pk[:1184], pk[1184:]
        ek_x = eseed[32:64]
        ct_x = _x25519_pub(ek_x)
        ss_x = _x25519(ek_x, pk_x)
        ss_m, ct_m = self.m._encaps_internal(pk_m, eseed[0:32])
        return self.combiner(ss_m, ss_x, ct_x, pk_x), ct_m + ct_x

    def encaps(self, pk):
        return self.encaps_derand(pk, os.urandom(64))

    def decaps(self, sk, ct):
        assert len(ct) == 1120 and len(sk) == 32
        dk_m, sk_x, _, pk_x = self.expand(sk)
        ct_m, ct_x = ct[:1088], ct[1088:]
        ss_m = self.m.decaps(dk_m, ct_m)
        return self.combiner(ss_m, _x25519(sk_x, ct_x), ct_x, pk_x)
