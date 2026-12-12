"""Measured cost of the primitives on THIS machine (reported with every result file)."""
import json
import platform
import time

from .algs import ALGS


def measure(n_sign=200, n_verify=200):
    out = {"python": platform.python_version(), "machine": platform.machine(), "algs": {}}
    msg = b"x" * 64
    for name, alg in ALGS.items():
        pk, sk = alg.keygen()
        k = n_sign if name != "slh-dsa-sha2-128f" else 30
        t = time.perf_counter()
        for _ in range(k):
            sig = alg.sign(sk, msg)
        sign_s = (time.perf_counter() - t) / k
        t = time.perf_counter()
        for _ in range(n_verify):
            alg.verify(pk, msg, sig)
        ver_s = (time.perf_counter() - t) / n_verify
        out["algs"][name] = {"sig_bytes": len(sig), "pk_bytes": len(pk),
                             "sign_per_s": round(1 / sign_s, 1), "verify_per_s": round(1 / ver_s, 1)}
    return out


if __name__ == "__main__":
    print(json.dumps(measure(), indent=1))
