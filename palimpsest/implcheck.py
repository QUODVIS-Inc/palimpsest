"""Defensive implementation checks (1.0.0): does an implementation do what the standard says, and does it fail
safely when it is given something wrong?

This is the *defender's* half of implementation robustness. It checks behaviour that can be observed by calling
the library: known-answer vectors, what happens to a malformed or truncated ciphertext, whether decapsulation
with the wrong key returns a wrong secret rather than raising (ML-KEM's implicit rejection, FIPS 203 section
7.3), whether authenticated encryption refuses tampered data, and whether the record format is bound to the
record it belongs to.

**What this is not.** It is not a side-channel or fault-injection evaluation. Those need physical measurement
(power traces, electromagnetic probes, clock glitching, lasers) on a particular device, and no amount of calling
a library from Python substitutes for them. Palimpsest does not simulate them and does not score them; where a
third party has published such an evaluation of an implementation, cite it next to these results. The one timing
observation made here is a coarse comparison of decapsulation on valid and invalid ciphertexts, reported as an
observation with its own caveats and never as a constant-time claim.

    python -m palimpsest.implcheck                       # IMPLEMENTATIONS.md for every installed implementation
"""
from . import core
import argparse
import hashlib
import json
import os
import statistics
import time

from . import __version__
from .conf import KEMS

CHECK_VERSION = "1"
TRIALS_TIMING = 400


def _result(name, requirement, ok, detail, source):
    return {"check": name, "requirement": requirement, "pass": bool(ok), "detail": detail, "source": source}


def check_kem(name, kem):
    """Every check is phrased as a requirement with the document it comes from."""
    out = []
    pk, sk = kem.keygen()
    ss, ct = kem.encaps(pk)

    out.append(_result("round trip", "Decapsulating an honestly produced ciphertext returns the encapsulated key.",
                       kem.decaps(sk, ct) == ss, f"shared secret {len(ss)} bytes", "FIPS 203 / RFC 9180"))

    pk2, sk2 = kem.keygen()
    out.append(_result("distinct keys", "Two key generations differ.", pk != pk2 and sk != sk2,
                       f"public key {len(pk)} bytes", "FIPS 203 section 7.1"))

    # implicit rejection: a wrong key must give a wrong secret, not an error that tells the attacker so
    try:
        wrong = kem.decaps(sk2, ct)
        implicit = wrong != ss
        detail = "returned a different shared secret" if implicit else "returned the SAME secret (broken)"
        ok = implicit
    except Exception as e:                                   # X25519 has no notion of an invalid ciphertext
        ok = name == "x25519"
        detail = f"raised {type(e).__name__}" + ("" if ok else " instead of returning a pseudorandom secret")
    out.append(_result("wrong key", "Decapsulating with the wrong key yields a wrong secret rather than an error "
                                    "that distinguishes valid from invalid ciphertexts (implicit rejection).",
                       ok, detail, "FIPS 203 section 7.3"))

    # a corrupted ciphertext of the right length: same requirement
    bad = bytearray(ct)
    bad[0] ^= 0xFF
    bad = bytes(bad)
    try:
        got = kem.decaps(sk, bad)
        ok, detail = got != ss, ("different secret" if got != ss else "accepted a corrupted ciphertext (broken)")
    except Exception as e:
        ok = name == "x25519"
        detail = f"raised {type(e).__name__}"
    out.append(_result("corrupted ciphertext", "A modified ciphertext does not decapsulate to the original key.",
                       ok, detail, "FIPS 203 section 7.3"))

    # determinism of the rejection: the same invalid ciphertext must always give the same answer
    try:
        a, b = kem.decaps(sk, bad), kem.decaps(sk, bad)
        ok, detail = a == b, "deterministic" if a == b else "two calls differed (broken)"
    except Exception as e:
        ok, detail = name == "x25519", f"raised {type(e).__name__}"
    out.append(_result("rejection is deterministic", "The response to an invalid ciphertext is a function of the "
                                                     "key and the ciphertext, not fresh randomness.",
                       ok, detail, "FIPS 203 section 7.3"))

    # wrong length: must be refused cleanly, never crash the process or silently truncate
    for label, blob in (("truncated", ct[:-1]), ("oversized", ct + b"\x00")):
        try:
            kem.decaps(sk, blob)
            ok, detail = False, "accepted a ciphertext of the wrong length"
        except Exception as e:
            ok, detail = True, f"refused with {type(e).__name__}"
        out.append(_result(f"{label} ciphertext", "A ciphertext of the wrong length is refused.", ok, detail,
                           "FIPS 203 section 7.3 (input validation)"))

    # a coarse timing observation, reported as an observation
    def _t(blob):
        t0 = time.perf_counter()
        for _ in range(TRIALS_TIMING):
            try:
                kem.decaps(sk, blob)
            except Exception:
                pass
        return (time.perf_counter() - t0) / TRIALS_TIMING
    tv, ti = _t(ct), _t(bad)
    ratio = ti / tv if tv else float("inf")
    out.append(_result("timing, valid vs invalid ciphertext",
                       "Observation only: the mean time to decapsulate a valid and an invalid ciphertext of the "
                       "same length. A large difference is a reason to look further; a small one proves nothing, "
                       "and neither is a constant-time claim.",
                       0.5 <= ratio <= 2.0, f"valid {tv * 1e6:.1f} us, invalid {ti * 1e6:.1f} us, ratio {ratio:.2f}",
                       "observation (this machine, Python timing, not a side-channel evaluation)"))
    return out


def check_aead_binding():
    """The archive's own record format: is a wrapped record bound to the record it belongs to?"""
    from .conf import Ctx, ConfScenario, open_, seal
    sc = ConfScenario("implcheck", "ledger-jp", {"x25519": None, "ml-kem-768": None})
    ctx = Ctx(sc)
    out = []
    a = seal(ctx, "x-wing-combiner", "record-a", b"contents of A")
    b = seal(ctx, "x-wing-combiner", "record-b", b"contents of B")
    assert open_(ctx, a) == b"contents of A"

    swapped = dict(a, wrap=b["wrap"])
    try:
        open_(ctx, swapped)
        ok, detail = False, "accepted another record's wrapped key"
    except Exception as e:
        ok, detail = True, f"refused with {type(e).__name__}"
    out.append(_result("wrapped key is bound to its record",
                       "A data key wrapped for one record cannot be used to open another.", ok, detail,
                       "RFC 5116 (associated data)"))

    relabelled = dict(a, rid="record-b")
    try:
        open_(ctx, relabelled)
        ok, detail = False, "accepted a renamed record"
    except Exception as e:
        ok, detail = True, f"refused with {type(e).__name__}"
    out.append(_result("record identifier is authenticated",
                       "Renaming a record makes it fail to open rather than opening as another record.", ok,
                       detail, "RFC 5116 (associated data)"))

    tampered = bytearray(a["ct"])
    tampered[0] ^= 1
    try:
        open_(ctx, dict(a, ct=bytes(tampered)))
        ok, detail = False, "accepted tampered ciphertext"
    except Exception as e:
        ok, detail = True, f"refused with {type(e).__name__}"
    out.append(_result("ciphertext is authenticated", "A modified record does not decrypt.", ok, detail,
                       "AES-GCM, NIST SP 800-38D"))

    nonces = {seal(ctx, "x-wing-combiner", f"r{i}", b"x")["nonce"] for i in range(200)}
    out.append(_result("nonces are not reused", "Each record is sealed under a fresh nonce.", len(nonces) == 200,
                       f"{len(nonces)} distinct nonces in 200 records", "NIST SP 800-38D section 8.2"))
    return out


def run(kems=None):
    from . import impls
    results = {}
    for name in (kems or list(KEMS)):
        results[name] = check_kem(name, KEMS[name])
    results["archive record format"] = check_aead_binding()
    available = {"ml-kem-768": list(impls.available("mlkem")), "ml-dsa-65": list(impls.available("mldsa"))}
    return {"version": __version__, "check_version": CHECK_VERSION, "available_implementations": available,
            "results": results}


def write_md(d, path="IMPLEMENTATIONS.md"):
    L = ["# Implementation checks", "",
         f"Palimpsest {__version__}, checks version {CHECK_VERSION}. Generated by "
         "`python -m palimpsest.implcheck`.", "",
         "Each check is a requirement from a standard, applied to the implementation Palimpsest actually uses, "
         "with the answer the library gave. These are **defensive checks**: that a library does what the document "
         "says and fails safely on bad input.", "",
         "> **Not a side-channel or fault-injection evaluation.** Power and electromagnetic analysis, and fault "
         "injection, need physical measurement on a particular device; they cannot be done by calling a library, "
         "and nothing here should be read as evidence about them. Where a third party has published such an "
         "evaluation of an implementation you use, cite it alongside this table.", "",
         f"Installed implementations: ML-KEM-768 {d['available_implementations']['ml-kem-768']}, "
         f"ML-DSA-65 {d['available_implementations']['ml-dsa-65']}.", ""]
    total = sum(len(v) for v in d["results"].values())
    failed = sum(1 for v in d["results"].values() for r in v if not r["pass"])
    L += [f"**{total - failed} of {total} checks pass.**", ""]
    for subject, rows in d["results"].items():
        L += [f"## `{subject}`", "", "| check | result | what was required | observed | source |",
              "| --- | --- | --- | --- | --- |"]
        for r in rows:
            L.append(f"| {r['check']} | {'pass' if r['pass'] else '**FAIL**'} | {r['requirement']} | "
                     f"{r['detail']} | {r['source']} |")
        L.append("")
    L += ["## Limits", "",
          "* Behaviour observed through the library's interface only: it cannot see what the implementation does "
          "internally, how it was compiled, or how it behaves on other hardware.",
          "* The timing line is a mean over a few hundred calls in Python on a shared machine. It is a smoke "
          "alarm, not a measurement: it can miss a real leak and can fire on scheduling noise.",
          "* Known-answer vectors for X-Wing are checked separately (`conformance/xwing_vectors.py`); "
          "cross-implementation agreement is checked in `tests/test_impls.py`.", ""]
    L.append(core.provenance_block("python -m palimpsest.implcheck", ['palimpsest.implcheck', 'palimpsest.core'],
              {}))
    open(path, "w").write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="results/implcheck.json")
    ap.add_argument("--md", default="IMPLEMENTATIONS.md")
    a = ap.parse_args(argv)
    d = run()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(d, open(a.out, "w"), indent=1, default=str)
    write_md(d, a.md)
    failed = [(s, r["check"]) for s, v in d["results"].items() for r in v if not r["pass"]]
    print(f"{sum(len(v) for v in d['results'].values()) - len(failed)} passed, {len(failed)} failed")
    for s, c in failed:
        print("  FAIL", s, "-", c)


if __name__ == "__main__":
    main()
