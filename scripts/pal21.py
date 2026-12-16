#!/usr/bin/env python3
"""PAL-21: how much of the renewal-order effect depends on how records created after the break are treated.

    python scripts/pal21.py   # results/pal21.json

The grid is PAL-19's (3,240 conditions per policy, 15 cohorts of 10 records). Four ingestion models:

  M0  legacy. Records keep arriving under the old algorithm after the break. One created in year c >= z counts
      as continuous if it gets a successor token in year c. This is what integrity_oracle does today.
  M1  pre-break only. Records with c >= z are not ingested: not queued, not scored.
  M2  secure by default. Records with c >= z are born under the successor: continuous, not queued, no cost.
      The cost of creating them safely is NOT modelled.
  M3  delayed deployment, delay d. Records with z <= c < z+d are as in M0, records with c >= z+d as in M2. The
      on-warning policy, which otherwise stops at z, keeps issuing tokens until z+d so that these can be served.

Orders: oldest-first, newest-first, risk-first (knows z) as in integrity_oracle, plus
  oldest-live-first  oldest-first, but a record is skipped once its retention has ended or once it is known to be
                     unrecoverable (the break has happened and the record had no successor token). Uses only what an
                     operator knows in year y. This is the simple baseline.
  clairvoyant        the maximum any schedule can keep, knowing z. An upper bound, not a policy.

A cohort simulator is used because records in a cohort are interchangeable. Under M0 it is checked against
integrity_oracle.analytic_exact on every cell for the three oracle orders.
"""
import itertools
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pal19  # noqa: E402

COHORTS, N, HORIZON = pal19.COHORTS, pal19.PER_YEAR, 60
ORDERS = ("oldest-first", "newest-first", "risk-first", "oldest-live-first")
MODELS = {"M0": None, "M1": "drop", "M2": 0, "M3-d1": 1, "M3-d3": 3, "M3-d5": 5}


def renewal_years(policy, z, lead, lag, until, readiness):
    ready = z - lead + lag if readiness == "external" else max(0, z - lead) + lag
    if policy == "on-warning":
        return [y for y in range(max(0, z - lead), until) if y >= ready]
    if policy == "deadline-5":
        return [y for y in range(5, HORIZON) if y >= ready]
    raise ValueError(policy)


def cohorts_of(model, z):
    """(cohorts that exist under the old algorithm and may need a token, cohorts born safe)."""
    d = MODELS[model]
    if d is None:
        return list(range(COHORTS)), []
    if d == "drop":
        return [c for c in range(COHORTS) if c < z], []
    return [c for c in range(COHORTS) if c < z + d], [c for c in range(COHORTS) if c >= z + d]


def needs_token(c, z, R):
    return c >= z or c + R > z


def usable(c, y, z):
    """Does a successor token issued in year y make record c continuous?"""
    return y == c if c >= z else c <= y < z


def simulate(model, order, policy, z, lead, C, lag, R, readiness="external", years=None):
    """Records kept per cohort, as {creation year: count}. `years` overrides the policy's renewal years."""
    legacy, safe = cohorts_of(model, z)
    d = MODELS[model]
    until = z + d if isinstance(d, int) else z
    if years is None:
        years = renewal_years(policy, z, lead, lag, until, readiness)
    kept = {c: (N if c + R <= HORIZON else 0) for c in safe}
    for c in legacy:
        kept[c] = 0 if needs_token(c, z, R) or c + R > HORIZON else N
    if order == "clairvoyant":
        # Pre-break records share one deadline z and post-break records can use only their own creation year,
        # so the two groups never compete and serving any eligible record in each year is optimal.
        left = {c: N for c in legacy if needs_token(c, z, R) and c + R <= HORIZON}
        for y in years:
            budget = C
            for c in sorted(left):
                if budget and usable(c, y, z):
                    k = min(budget, left[c])
                    left[c] -= k
                    kept[c] += k
                    budget -= k
        return kept
    left = {c: N for c in legacy}
    for y in years:
        queue = [c for c in legacy if c <= y and left[c]]
        if order == "oldest-first":
            queue.sort()
        elif order == "newest-first":
            queue.sort(reverse=True)
        elif order == "risk-first":
            queue.sort(key=lambda c: (not c + R > z, -(c + R)))
        elif order == "oldest-live-first":
            queue = sorted(c for c in queue if c + R > y and not (y >= z and c != y))
        else:
            raise ValueError(order)
        budget = C
        for c in queue:
            k = min(budget, left[c])
            left[c] -= k
            budget -= k
            if needs_token(c, z, R) and usable(c, y, z) and c + R <= HORIZON:
                kept[c] += k
            if not budget:
                break
    return kept


def split(kept, z, R):
    """Counts by class: expired before the break, pre-break at risk, post-break."""
    out = {"expired_before_break": 0, "pre_break_at_risk": 0, "post_break": 0}
    for c, k in kept.items():
        key = "post_break" if c >= z else "pre_break_at_risk" if c + R > z else "expired_before_break"
        out[key] += k
    return out


def denominators(model, z, R):
    legacy, safe = cohorts_of(model, z)
    return split({c: N for c in legacy + safe}, z, R)


def summarise(model, policy, readiness="external"):
    cells = list(itertools.product(*pal19.GRID.values()))
    orders = ORDERS + ("clairvoyant",)
    res = {o: [split(simulate(model, o, policy, *c, readiness=readiness), c[0], c[4]) for c in cells]
           for o in orders}
    den = [denominators(model, c[0], c[4]) for c in cells]
    out = {"conditions": len(cells), "orders": {}}
    total = {o: [sum(r.values()) for r in res[o]] for o in orders}
    n_all = [sum(d.values()) for d in den]
    base = total["oldest-first"]
    for o in orders:
        row = {"retained_records": sum(total[o]),
               "overall_continuity": sum(k / n for k, n in zip(total[o], n_all)) / len(cells)}
        for cls in ("pre_break_at_risk", "post_break"):
            elig = [(r[cls], d[cls]) for r, d in zip(res[o], den) if d[cls]]
            row[cls] = {"eligible_conditions": len(elig),
                        "continuity": sum(k / n for k, n in elig) / len(elig) if elig else None,
                        "retained": sum(k for k, _ in elig), "records": sum(n for _, n in elig)}
        row["expired_before_break"] = sum(d["expired_before_break"] for d in den)
        gaps = [u - k for u, k in zip(total["clairvoyant"], total[o])]
        row["optimality_gap"] = {"conditions_below": sum(g > 0 for g in gaps), "records": sum(gaps),
                                 "max_records": max(gaps)}
        if o != "oldest-first":
            gain = [k - b for k, b in zip(total[o], base)]
            i = max(range(len(cells)), key=lambda j: gain[j])
            row["vs_oldest_first"] = {
                "better": sum(g > 0 for g in gain), "tie": sum(g == 0 for g in gain), "worse": sum(g < 0 for g in gain),
                "net_records": sum(gain),
                "relative": sum(gain) / sum(base) if sum(base) else None,
                "net_by_class": {cls: sum(a[cls] - b[cls] for a, b in zip(res[o], res["oldest-first"]))
                                 for cls in den[0]},
                "max": {"records": gain[i], "at": dict(zip(pal19.GRID, cells[i])),
                        "by_class": {cls: res[o][i][cls] - res["oldest-first"][i][cls] for cls in den[0]}}}
        out["orders"][o] = row
    live = total["oldest-live-first"]
    gain = [k - b for k, b in zip(total["newest-first"], live)]
    i = max(range(len(cells)), key=lambda j: gain[j])
    out["newest_first_vs_oldest_live_first"] = {
        "better": sum(g > 0 for g in gain), "tie": sum(g == 0 for g in gain), "worse": sum(g < 0 for g in gain),
        "net_records": sum(gain), "max": {"records": gain[i], "at": dict(zip(pal19.GRID, cells[i]))}}
    return out


def crosscheck():
    from palimpsest import integrity_oracle as io
    bad = n = 0
    for policy in pal19.POLICIES:
        for cell in itertools.product(*pal19.GRID.values()):
            for o in io.ORDERS:
                n += 1
                bad += sum(simulate("M0", o, policy, *cell).values()) != pal19.kept(o, policy, *cell)
    return {"compared": n, "mismatches": bad}


def main():
    out = {"grid": {k: list(v) for k, v in pal19.GRID.items()}, "cohorts": COHORTS, "records_per_cohort": N,
           "crosscheck_M0_against_analytic_exact": crosscheck(),
           "external_readiness": {p: {m: summarise(m, p) for m in MODELS} for p in pal19.POLICIES},
           "local_readiness_sensitivity": {p: {m: summarise(m, p, "local") for m in ("M0", "M1")}
                                           for p in pal19.POLICIES}}
    (ROOT / "results" / "pal21.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["crosscheck_M0_against_analytic_exact"])
    for readiness in ("external_readiness", "local_readiness_sensitivity"):
        print(f"== {readiness}")
        for p, models in out[readiness].items():
            for m, s in models.items():
                nf, live = s["orders"]["newest-first"]["vs_oldest_first"], s["newest_first_vs_oldest_live_first"]
                print(f"{p:10s} {m:5s} newest-oldest net {nf['net_records']:6d} b/t/w {nf['better']}/{nf['tie']}/{nf['worse']}"
                      f" max {nf['max']['records']:3d} {nf['max']['by_class']} | vs live net {live['net_records']:6d}"
                      f" b/t/w {live['better']}/{live['tie']}/{live['worse']} max {live['max']['records']}")


if __name__ == "__main__":
    main()
