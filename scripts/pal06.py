#!/usr/bin/env python3
"""PAL-06: is the agent task trivial because always-hybrid wins?

Three questions, in order.

1. **Unconstrained, is always-hybrid dominant?** Not an empirical question. A hybrid copy is readable only
   when every component is broken, and each single-algorithm copy is readable when its own component is, so
   for any copy and any year, readable(hybrid) implies readable(x25519) and readable(ml-kem). Exposure is
   monotone in readability, so always-hybrid is at least as good as any other policy *pointwise*, in every
   condition, for every record. Confirmed here by exhaustive enumeration over small worlds rather than
   asserted.

2. **What would have to be true for it not to be?** Only a cost the objective counts. The one with measured
   support is compatibility: a peer that cannot do post-quantum key establishment either fails the transfer,
   which costs availability, or negotiates down to x25519, which costs confidentiality on that transfer. The
   handshake sizes behind the protocol track are measured; the share of peers that support post-quantum is
   not — it is a parameter swept here, and labelled as an assumption wherever it appears.

3. **Does dominance survive?** Swept over that parameter and over what the operator does when a peer cannot
   do it. The answer is reported whichever way it comes out.

    python scripts/pal06.py     # writes DOMINANCE.md
"""
import argparse
import itertools
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest import core                                           # noqa: E402
from palimpsest.oracle import COMPONENTS, Case, POLICIES, exposure    # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SINGLE = ("always-x25519", "always-ml-kem")
ALL = ("always-x25519", "always-ml-kem", "always-hybrid", "react-on-warning")


def enumerate_small():
    """Every small world: creation years, break years for each family, backups, capacity, retention."""
    rows, viol = [], []
    years = (0, 1, 2)
    for zx, zm in itertools.product([None, 0, 1, 2, 3], repeat=2):
        for sens in (1, 2, 4):
            for bk in [(), (1,), (0, 2)]:
                for tr in (True, False):
                    for cap in (1, 3):
                        c = Case(create_years=years, records_per_year=1, sensitivity_years=sens,
                                 breaks={"x25519": zx, "ml-kem-768": zm}, advisory_lead=0,
                                 capacity_per_year=cap, transit=tr, backup_years=bk, horizon=8)
                        e = {p: exposure(c, POLICIES[p])["exposed_share"] for p in ALL}
                        rows.append(e)
                        for p in ALL:
                            if e["always-hybrid"] > e[p] + 1e-12:
                                viol.append((zx, zm, sens, bk, tr, cap, p, e[p], e["always-hybrid"]))
    return rows, viol


def constrained(pq_share, on_incompatible, policy, case):
    """Exposure and availability when some peers cannot do post-quantum key establishment.

    `pq_share` is the share of transfers whose peer supports it. ASSUMPTION, not a measurement: no deployment
    survey is used here, so it is swept. `on_incompatible` is what the archive does with the rest:
      "downgrade"  send under x25519 (the transfer is weak; the stored copy keeps the strong wrap)
      "refuse"     do not send; the record never reaches the archive, so it is not exposed and not available
    Transfers are deterministic by year so that policies are compared on the same peers: the first
    `round(pq_share * n)` creation years are capable.
    """
    n = len(case.create_years)
    capable = set(sorted(case.create_years)[:round(pq_share * n)])
    incapable = tuple(y for y in case.create_years if y not in capable)
    wants_pq = policy.new_wrap(case, 0) != "x25519" or any(
        policy.new_wrap(case, y) != "x25519" for y in case.create_years)
    if not wants_pq or not incapable:
        e = exposure(case, policy)
        return e["exposed_share"], 1.0
    if on_incompatible == "downgrade":
        from dataclasses import replace
        c2 = replace(case, downgrade_years=incapable)
        return exposure(c2, policy)["exposed_share"], 1.0
    from dataclasses import replace                       # refuse: those years never arrive
    kept = tuple(y for y in case.create_years if y in capable)
    if not kept:
        return 0.0, 0.0
    c2 = replace(case, create_years=kept)
    e = exposure(c2, policy)
    delivered = len(kept) / n
    return e["exposed_share"] * delivered, delivered


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="DOMINANCE.md")
    a = ap.parse_args()

    rows, viol = enumerate_small()
    base = Case(create_years=tuple(range(15)), records_per_year=10, sensitivity_years=10,
                breaks={"x25519": 8, "ml-kem-768": None}, advisory_lead=0, capacity_per_year=150,
                transit=True, backup_years=(3, 11), horizon=60)

    L = []
    w = L.append
    w("# PAL-06 — is the decision trivial?\n")
    w("## 1. Unconstrained, always-hybrid is dominant, and this is a theorem\n")
    w("A copy wrapped with the hybrid is readable only once **every** component is broken; a copy wrapped")
    w("with one algorithm is readable once that one is. So for any copy and any year, readable(hybrid)")
    w("implies readable(x25519) and readable(ml-kem), exposure is monotone in readability, and always-hybrid")
    w("is at least as good as any other policy in every condition, record by record. Nothing empirical is")
    w("being discovered when a search fails to beat it.\n")
    w(f"Exhaustive check over {len(rows)} small worlds (3 creation years, every pair of break years in")
    w("{never, 0, 1, 2, 3}, three sensitivity periods, three backup histories, transfers retained or not,")
    w(f"two renewal capacities), against all {len(ALL)} policies: **{len(viol)} worlds in which any policy")
    w("beats always-hybrid**.\n")
    w("This is why `WORST_CASE.md` found no counterexample. The search was not weak; there was nothing to")
    w("find. An agent track whose objective is exposure alone therefore measures whether a model can state")
    w("one constant, and 1.1.0 should not have presented the ranking as a test of judgement without saying")
    w("so. The ranking is still informative about *failure*: a model that scores worse than the constant has")
    w("chosen something a one-line rule would not have.\n")
    w("## 2. The one cost with measured support\n")
    w("A hybrid key exchange is only available if the peer can do it. The protocol track measures what a")
    w("post-quantum handshake costs in bytes and packets, and models what that does on a lossy link. What")
    w("share of peers support it is **not measured anywhere in this repository**: it is an assumption, swept")
    w("below, and it should not be read as a deployment estimate.\n")
    w("| peers that support post-quantum (assumed) | on an incompatible peer | always-x25519 exposed | "
      "always-hybrid exposed | hybrid delivered |")
    w("| ---: | --- | ---: | ---: | ---: |")
    flips = []
    for share in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
        for action in ("downgrade", "refuse"):
            ex_x, av_x = constrained(share, action, POLICIES["always-x25519"], base)
            ex_h, av_h = constrained(share, action, POLICIES["always-hybrid"], base)
            w(f"| {share:.0%} | {action} | {ex_x:.3f} | {ex_h:.3f} | {av_h:.0%} |")
            if ex_h > ex_x + 1e-12:
                flips.append((share, action, ex_x, ex_h))
    w("")
    if flips:
        w(f"**Dominance on exposure alone is broken in {len(flips)} of these settings.** Where the archive")
        w("downgrades rather than refuses, asking for the hybrid and not getting it is worse than never")
        w("asking: the transfer carries x25519 either way, and the operator believes it is protected.")
    else:
        w("**Dominance on exposure alone is not broken by compatibility.** Downgrading leaves the hybrid no")
        w("worse than the classical policy on exposure, because the downgraded transfer is exactly the")
        w("transfer the classical policy would have sent. Refusing trades exposure for delivery, which is a")
        w("different objective, not a reversal within this one.")
    w("")
    w("What this says about the task: a single objective of exposure does not make the choice interesting,")
    w("with or without compatibility. A decision problem appears only when delivery and exposure are scored")
    w("together, and the exchange rate between them is a policy choice this benchmark cannot supply. Any")
    w("ranking that depends on one is reporting the author's exchange rate, not the model's judgement.\n")
    w(core.provenance_block("python scripts/pal06.py", ["palimpsest.oracle"],
                            {"small_worlds": len(rows), "violations": len(viol)}))
    (ROOT / a.out).write_text("\n".join(L) + "\n")
    print(f"wrote {a.out}: {len(rows)} small worlds, {len(viol)} dominance violations, {len(flips)} flips")


if __name__ == "__main__":
    main()
