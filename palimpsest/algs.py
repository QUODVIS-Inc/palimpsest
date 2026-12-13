"""Real signature implementations behind one interface.

classical : ECDSA P-256 (cryptography)
ml-dsa-65 : FIPS 204 (PQClean via pqcrypto by default, or OpenSSL via cryptography: see palimpsest.impls)
slh-dsa   : FIPS 205 SHA2-128f (pqcrypto, PQClean builds)
"""
import functools

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from pqcrypto.sign import slh_dsa_sha2_128f


@functools.lru_cache(maxsize=64)
def _ec_sk(der):
    return serialization.load_der_private_key(der, password=None)


@functools.lru_cache(maxsize=64)
def _ec_pk(der):
    return serialization.load_der_public_key(der)


class Alg:
    def __init__(self, name, family):
        self.name, self.family = name, family


class Ecdsa(Alg):
    def __init__(self):
        super().__init__("ecdsa-p256", "classical")

    def keygen(self):
        sk = ec.generate_private_key(ec.SECP256R1())
        return (
            sk.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            ),
            sk.private_bytes(
                serialization.Encoding.DER,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ),
        )

    def sign(self, sk, msg):
        return _ec_sk(sk).sign(msg, ec.ECDSA(hashes.SHA256()))

    def verify(self, pk, msg, sig):
        try:
            _ec_pk(pk).verify(sig, msg, ec.ECDSA(hashes.SHA256()))
            return True
        except (InvalidSignature, ValueError):
            return False


class Pq(Alg):
    def __init__(self, name, mod):
        super().__init__(name, "pq")
        self.mod = mod

    def keygen(self):
        return self.mod.keygen()

    def sign(self, sk, msg):
        # the PQClean wrapper gives up after a fixed number of rejection-sampling rounds, which
        # happens rarely; a retry draws fresh randomness
        for attempt in range(8):
            try:
                return self.mod.sign(sk, msg)
            except ValueError:
                if attempt == 7:
                    raise

    def verify(self, pk, msg, sig):
        try:
            self.mod.verify(pk, msg, sig)
            return True
        except Exception:
            return False


class MlDsa(Alg):
    """ML-DSA-65 from the implementation chosen in palimpsest.impls (PALIMPSEST_MLDSA: pqclean or openssl)."""

    def __init__(self):
        super().__init__("ml-dsa-65", "pq")

    @property
    def impl(self):
        from .impls import mldsa
        return mldsa()

    def keygen(self):
        return self.impl.keygen()

    def sign(self, sk, msg):
        return self.impl.sign(sk, msg)

    def verify(self, pk, msg, sig):
        return self.impl.verify(pk, msg, sig)


ECDSA, MLDSA, SLH = "ecdsa-p256", "ml-dsa-65", "slh-dsa-sha2-128f"
ALGS = {
    ECDSA: Ecdsa(),
    MLDSA: MlDsa(),
    SLH: Pq(SLH, slh_dsa_sha2_128f),
}
