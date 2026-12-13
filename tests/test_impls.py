"""Cross-implementation checks: what one code base produces, the others must accept."""
import itertools
import os

import pytest

from palimpsest.impls import XWingSpec, available, mldsa, mlkem

KEMS = available("mlkem")
DSAS = available("mldsa")

# first test vector of draft-connolly-cfrg-xwing-kem (full vectors: conformance/xwing_vectors.py)
XW_SEED = "7f9c2ba4e88f827d616045507605853ed73b8093f6efbc88eb1a6eacfa66ef26"
XW_SS = "d2df0522128f09dd8e2c92b1e905c793d8f57a54c3da25861f10bf4ca613e384"


@pytest.mark.parametrize("a,b", list(itertools.permutations(KEMS, 2)))
def test_mlkem_encaps_with_one_decaps_with_other(a, b):
    """Keys made by `a`; `b` encapsulates to them; `a` decapsulates."""
    ek, dk = mlkem(a).keygen()
    ss, ct = mlkem(b).encaps(ek)
    assert len(ct) == 1088 and mlkem(a).decaps(dk, ct) == ss


def test_mlkem_same_seed_same_key():
    seed = os.urandom(64)
    keys = {n: mlkem(n).from_seed(seed)[0] for n in KEMS if hasattr(mlkem(n), "from_seed")}
    assert len(keys) >= 2 and len(set(keys.values())) == 1


@pytest.mark.parametrize("a,b", list(itertools.permutations(DSAS, 2)))
def test_mldsa_sign_with_one_verify_with_other(a, b):
    pk, sk = mldsa(a).keygen()
    sig = mldsa(a).sign(sk, b"palimpsest")
    assert len(sig) == 3309
    assert mldsa(b).verify(pk, b"palimpsest", sig)
    assert not mldsa(b).verify(pk, b"palimpsesT", sig)


def test_xwing_first_vector_and_roundtrip():
    x = XWingSpec()
    pk, sk = x.keygen_derand(bytes.fromhex(XW_SEED))
    assert len(pk) == 1216 and sk.hex() == XW_SEED
    ss, ct = x.encaps(pk)
    assert len(ct) == 1120 and x.decaps(sk, ct) == ss
    # the draft's first vector: shared secret for that seed and its encapsulation seed
    eseed = bytes.fromhex("3cb1eea988004b93103cfb0aeefd2a686e01fa4a58e8a3639ca8a1e3f9ae57e2"
                          "35b8cc873c23dc62b8d260169afa2f75ab916a58d974918835d25e6a435085b2")
    assert x.encaps_derand(pk, eseed)[0].hex() == XW_SS
