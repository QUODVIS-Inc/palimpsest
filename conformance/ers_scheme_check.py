"""Run the reference scheme `ers_rfc4998` itself and give its evidence, exported as a DER evidence record, to the
BSI ERVerifyTool.

    pip install asn1crypto cryptography
    python -I conformance/ers_scheme_check.py <built clone of BSI ERVerifyTool>

The scenario has one hash break and no signature break, so every token is ECDSA with a certificate (the tool
cannot read a token without a certificate, which rules out the post-quantum tokens). The record hash then moves
from SHA-256 to SHA3-512 by hash-tree renewal, so the evidence holds two chains. Token dates are shifted into
the past (the tool rejects a last timestamp dated after today). For several records the tool's hash-tree verdict
is compared with `Ers.verify`, for the genuine content and for changed content. Exit status 1 on any difference."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palimpsest import der
from palimpsest.model import H1, Scenario
from palimpsest.runner import make_records
from palimpsest.schemes import Ctx, Ers
from ers_der_check import run_tool


def main(root, n=60):
    der.YEAR0 = 1960
    sc = Scenario("tool-check", break_years={}, hash_breaks={H1: 6}, advisory_lead=1, horizon=12, capacity_per_year=100)
    ctx = Ctx(sc)
    ers = Ers(ctx)
    recs = make_records(n, sc.create_years, 1)
    for y in range(sc.horizon + 1):
        if y in recs:
            ers.ingest(y, recs[y])
        ers.step(y)
    flat = {rid: (c, yr) for yr in recs for rid, c, _ in recs[yr]}
    fails = 0
    for rid in (0, 1, n // 2, n - 1):
        content, claimed = flat[rid]
        ev = ers.evidence(rid)
        er = ers.evidence_record_der(rid)
        chains = [(c["hid"], len(c["ats"])) for c in ev["chains"]]
        for label, data in (("genuine", content), ("changed", content + b"x")):
            want = ers.verify(data, claimed, ev, sc.horizon)
            r = run_tool(root, er, data)
            got = r["tree_ok"]
            fails += got != want
            print(f"{'ok  ' if got == want else 'DIFF'} record {rid:3d} {label:8s} chains {chains}  scheme: {'accept' if want else 'reject'}  tool: {'consistent' if got else 'inconsistent'} ({r['top']})")
    return fails


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
