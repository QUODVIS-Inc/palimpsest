"""Check palimpsest.impls.XWingSpec against the test vectors of draft-connolly-cfrg-xwing-kem, and the
confidentiality track's interchangeable ML-KEM implementations against each other on the same vectors.

    git clone https://github.com/dconnolly/draft-connolly-cfrg-xwing-kem
    python -I conformance/xwing_vectors.py draft-connolly-cfrg-xwing-kem/spec/test-vectors.json
"""
import json
import os
import sys

sys.path.insert(0, os.getcwd())

from palimpsest.impls import XWingSpec, available, mlkem   # noqa: E402


def main(path):
    vs = json.load(open(path))
    x = XWingSpec()
    ok = 0
    for i, v in enumerate(vs):
        h = bytes.fromhex
        pk, sk = x.keygen_derand(h(v["seed"]))
        ss, ct = x.encaps_derand(pk, h(v["eseed"]))
        checks = {"pk": pk.hex() == v["pk"], "sk": sk.hex() == v["sk"], "ct": ct.hex() == v["ct"],
                  "ss": ss.hex() == v["ss"], "decaps": x.decaps(sk, ct).hex() == v["ss"]}
        # the ML-KEM half of the vector's ciphertext must decapsulate the same way in every ML-KEM implementation
        dk_m = x.expand(h(v["seed"]))[0]
        e = __import__("hashlib").shake_256(h(v["seed"])).digest(96)[:64]
        ref = mlkem("kyberpy").decaps(dk_m, ct[:1088])
        for name in available("mlkem"):
            impl = mlkem(name)
            if hasattr(impl, "from_seed"):
                _, dk = impl.from_seed(e)
                checks[f"ml-kem {name}"] = impl.decaps(dk, ct[:1088]) == ref
        print(i, checks)
        ok += all(checks.values())
    print(f"{ok} of {len(vs)} vectors pass")
    return 0 if ok == len(vs) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
