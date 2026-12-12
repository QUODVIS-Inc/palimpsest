"""Interface for external schemes.

A scheme is a class with this API (see palimpsest/schemes.py for six reference implementations):

    class MyScheme(Scheme):
        name = "my_scheme"
        def ingest(self, year, recs): ...            # recs = [(rid, content_bytes, year)]
        def step(self, year): ...                    # yearly maintenance (renewals); may use self.sc.learned()/hlearned()
        def evidence(self, rid): ...                 # bytes-like structure given to a third party (dict/list/bytes/int/str only)
        def verify(self, content, claimed, ev, t): ...   # sees only evidence, public keys (ctx.verify) and self.sc deprecation policy
        def forge_present(self, content, claimed, t): ...# adversary evidence from recovered keys; return None if impossible
        def tamper_storage(self, year, repl, t): ...     # adversary overwrite of stored year-0 data

Rules for a fair submission
  * sign only through ctx.sign(party, alg, msg) so that cost counters are right;
  * hash records only through ctx.rh(hid, content) so that collisions of a broken hash apply;
  * verify() must not read operator state (self.store etc.); it may use ev, ctx.verify and self.sc.dep_year/hdep_year/layer_dep;
  * the adversary hook may use ctx.adv_sign and ctx.collide, never ctx._keys directly.
Without --sandbox nothing enforces these rules. With --sandbox the harness enforces them: signing, verification and hashing go
through the harness, verify() runs in a separate process without operator state, and ctx.collide is not available to the submission
(use ctx.adv_sign and ctx.rh only).

Run locally:   python -m palimpsest.runner --set dev --plugin mymodule:MyScheme [--sandbox folder_of_mymodule]
Smoke check:   python -m palimpsest.api mymodule:MyScheme
"""
import importlib
import sys

from . import ers
from .algs import ALGS, ECDSA, MLDSA, SLH
from .model import H1, H2, Scenario
from .runner import make_records, run_one
from .schemes import SCHEMES, Ctx, Scheme, ev_size, ser, tsmsg

__all__ = ["Scheme", "Ctx", "Scenario", "SCHEMES", "ALGS", "ECDSA", "MLDSA", "SLH", "H1", "H2",
           "ers", "ser", "ev_size", "tsmsg", "check_scheme"]


def check_scheme(cls, n=30, k=3):
    """Contract smoke test: honest claims accepted, altered content rejected, nothing forgeable before a break."""
    sc = Scenario("api-check", {ECDSA: 15}, advisory_lead=3)
    ctx = Ctx(sc)
    s = cls(ctx)
    recs = make_records(n, sc.create_years, 1)
    for y in range(0, 6):
        if y in recs:
            s.ingest(y, recs[y])
        s.step(y)
    rid, c, yr = recs[1][0]
    ev = s.evidence(rid)
    assert s.verify(c, yr, ev, 5) is True, "honest claim rejected before any break"
    assert s.verify(c + b"!", yr, ev, 5) is False, "altered content accepted"
    assert s.forge_present(c + b"!", yr, 5) is None or s.verify(c + b"!", yr, s.forge_present(c + b"!", yr, 5), 5) is False, \
        "forgery possible before any break"
    SCHEMES["_api_check"] = cls
    try:
        m = run_one(sc, "_api_check", 15, n=n, k=k)["metrics"]
    finally:
        del SCHEMES["_api_check"]
    assert m["pre_far"] == 0 and m["pre_frr"] == 0, "failures before the first break"
    return m


if __name__ == "__main__":
    mod, name = sys.argv[1].split(":")
    print(check_scheme(getattr(importlib.import_module(mod), name)))
