#!/usr/bin/env python3
"""PAL-29: the estimands behind "renewal order improves continuity", kept apart. Writes results/pal29.json.

    python scripts/pal29.py

Grid and simulator are PAL-21's. Ingestion model M1 (records created before the break), external readiness.
An environment is one grid cell. It is eligible for at-risk continuity iff it has at least one record with
c < z < c + R; ineligible environments are counted and never scored as 100%.
"""
import itertools
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pal19  # noqa: E402
import pal21  # noqa: E402

COMPARISONS = (("newest-first", "oldest-live-first"), ("newest-first", "oldest-first"),
               ("oldest-live-first", "oldest-first"))
ORDERS = ("oldest-first", "oldest-live-first", "newest-first")


def quantile(sorted_xs, q):
    """Inverse of the empirical CDF (type 1): no interpolation, so every reported value is attained."""
    n = len(sorted_xs)
    k = max(0, min(n - 1, -(-int(q * 1000) * n // 1000) - 1))
    return sorted_xs[k]


def policy_summary(policy):
    cells = list(itertools.product(*pal19.GRID.values()))
    rows, excluded, natural_all = [], 0, 0
    for cell in cells:
        z, R = cell[0], cell[4]
        den = pal21.denominators("M1", z, R)
        natural_all += den["expired_before_break"]
        kept = {o: pal21.split(pal21.simulate("M1", o, policy, *cell), z, R) for o in ORDERS}
        assert len({k["expired_before_break"] for k in kept.values()}) == 1
        assert all(k["expired_before_break"] == den["expired_before_break"] for k in kept.values())
        if den["pre_break_at_risk"] == 0:
            excluded += 1
            continue
        rows.append((cell, den["pre_break_at_risk"], {o: kept[o]["pre_break_at_risk"] for o in ORDERS}))
    at_risk = sum(n for _, n, _ in rows)
    out = {"environments": {"total": len(cells), "eligible": len(rows), "excluded_no_at_risk_records": excluded},
           "at_risk_records": at_risk, "orders": {}, "paired": {}}
    for o in ORDERS:
        saved = sum(k[o] for _, _, k in rows)
        out["orders"][o] = {"continuous_by_renewal": saved, "continuous_by_expiry_before_break": natural_all,
                            "macro_at_risk_continuity": sum(k[o] / n for _, n, k in rows) / len(rows),
                            "micro_at_risk_continuity": saved / at_risk}
    for a, b in COMPARISONS:
        d = sorted((k[a] - k[b]) / n for _, n, k in rows)
        recs = [(k[a] - k[b], cell) for cell, _, k in rows]
        best, worst = max(recs, key=lambda t: t[0]), min(recs, key=lambda t: t[0])
        bins = [("loss", lambda x: x < 0), ("tie", lambda x: x == 0), ("(0, 0.10]", lambda x: 0 < x <= .10),
                ("(0.10, 0.25]", lambda x: .10 < x <= .25), ("(0.25, 0.50]", lambda x: .25 < x <= .50),
                ("(0.50, 1]", lambda x: x > .50)]
        wins = [x for x in d if x > 0]
        out["paired"][f"{a} minus {b}"] = {
            "net_records": sum(r for r, _ in recs),
            "macro_difference": sum(d) / len(d),
            "micro_difference": sum(r for r, _ in recs) / at_risk,
            "median_difference": statistics.median(d),
            "median_difference_among_wins": statistics.median(wins) if wins else None,
            "quantiles": {str(q): quantile(d, q) for q in (.05, .25, .5, .75, .9, .95)},
            "distribution": {name: sum(map(f, d)) for name, f in bins},
            "win": len(wins), "tie": d.count(0), "loss": sum(x < 0 for x in d),
            "max_gain": {"records": best[0], "at": dict(zip(pal19.GRID, best[1]))} if best[0] > 0 else None,
            "max_harm": {"records": -worst[0], "at": dict(zip(pal19.GRID, worst[1]))} if worst[0] < 0 else None,
        }
    return out


def main():
    out = {"ingestion_model": "M1", "readiness": "external", "grid": {k: list(v) for k, v in pal19.GRID.items()},
           "policies": {p: policy_summary(p) for p in pal19.POLICIES}}
    (ROOT / "results" / "pal29.json").write_text(json.dumps(out, indent=1) + "\n")
    for p, s in out["policies"].items():
        print(p, s["environments"], "at risk", s["at_risk_records"])
        for o, r in s["orders"].items():
            print(f"   {o:18s}", r)
        for c, r in s["paired"].items():
            print(f"   {c}: {json.dumps(r)}")


if __name__ == "__main__":
    main()
