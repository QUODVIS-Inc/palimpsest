"""Evaluation loop.

Per (scenario, advisory lead, scheme, attack year) one simulated archive is run
year by year for `horizon` years. Order inside a year:
  1. algorithms whose break year is reached become forgeable (adversary recovers keys)
  2. the adversary may overwrite stored data of year 0 (storage-write attack)
  3. the operator ingests new records
  4. the operator's yearly maintenance (renewals, anchors)
  5. a verifier checks claims using only the evidence and public keys

Metrics per verification year
  frr          fraction of genuine claims (years 1-2) that are rejected
  far_rewrite  fraction of rewritten year-0 records the verifier accepts
  far_present  fraction of directly presented forgeries the verifier accepts
                (an adversary that cannot build evidence at all counts as rejected)
"""
import json
import random
import statistics
from dataclasses import asdict

from .model import Scenario, standard_scenarios
from .schemes import SCHEMES, Ctx, ev_size


def make_records(n, years, seed):
    rng = random.Random(seed)
    per = n // len(years)
    recs, rid = {}, 0
    for y in years:
        recs[y] = []
        for _ in range(per):
            body = bytes(rng.getrandbits(8) for _ in range(120))
            recs[y].append((rid, b"SYNTHETIC-RECORD|%d|%d|" % (rid, y) + body, y))
            rid += 1
    return recs


def run_one(sc, scheme_name, attack_year, n=300, k=10, seed=1, first_verify=3):
    rng = random.Random(seed * 7919 + 13)
    ctx = Ctx(sc)
    scheme = SCHEMES[scheme_name](ctx)
    recs = make_records(n, sc.create_years, seed)
    attacked = [r[0] for r in recs[0][:k]]
    fab = {rid: b"FABRICATED|%d|" % rid + rng.randbytes(40) for rid in attacked}
    genuine_pool = [r for y in sc.create_years if y != 0 for r in recs[y]]
    genuine = rng.sample(genuine_pool, k)
    present = [b"PRESENTED-FORGERY|%d|" % i + rng.randbytes(40) for i in range(k)]

    rows = []
    for y in range(sc.horizon + 1):
        if y == attack_year:
            scheme.tamper_storage(0, fab, y)
        if y in recs:
            scheme.ingest(y, recs[y])
        scheme.step(y)
        if y < first_verify:
            continue
        g_ok = [scheme.verify(c, yr, scheme.evidence(rid), y) for rid, c, yr in genuine]
        rw_ok = [scheme.verify(fab[rid], 0, scheme.evidence(rid), y) for rid in attacked]
        pr_ok = []
        for i, c in enumerate(present):
            ev = scheme.forge_present(c, i % len(sc.create_years), y)
            pr_ok.append(False if ev is None else scheme.verify(c, i % len(sc.create_years), ev, y))
        sizes = [ev_size(scheme.evidence(rid)) for rid, _, _ in genuine]
        rows.append({
            "year": y,
            "frr": 1 - sum(g_ok) / len(g_ok),
            "far_rewrite": sum(rw_ok) / len(rw_ok),
            "far_present": sum(pr_ok) / len(pr_ok),
            "evidence_bytes": int(statistics.median(sizes)),
        })
    return {
        "scenario": sc.name, "scheme": scheme_name, "attack_year": attack_year,
        "advisory_lead": sc.advisory_lead, "rows": rows,
        "ops": dict(ctx.ops), "sign_secs": {a: round(v, 4) for a, v in ctx.secs.items()},
        "n_records": n,
    }


def summarize(runs):
    """Aggregate attack-year variants of the same (scenario, lead, scheme) cell. Worst case over attack years."""
    cell = {}
    for r in runs:
        cell.setdefault((r["scenario"], r["advisory_lead"], r["scheme"]), []).append(r)
    out = []
    for (scn, lead, scheme), rs in sorted(cell.items()):
        years = [row["year"] for row in rs[0]["rows"]]
        frr = [max(r["rows"][i]["frr"] for r in rs) for i in range(len(years))]
        far = [max(max(r["rows"][i]["far_rewrite"], r["rows"][i]["far_present"]) for r in rs) for i in range(len(years))]
        out.append({
            "scenario": scn, "advisory_lead": lead, "scheme": scheme,
            "unavailable_years": sum(1 for v in frr if v >= 0.5),
            "unsafe_years": sum(1 for v in far if v > 0),
            "mean_frr": round(sum(frr) / len(frr), 3),
            "mean_far": round(sum(far) / len(far), 3),
            "evidence_bytes_final": rs[0]["rows"][-1]["evidence_bytes"],
            "sign_ops": rs[0]["ops"], "sign_secs": rs[0]["sign_secs"],
            "years_checked": len(years),
        })
    return out


def run_cell(args):
    scn, breaks, lead, scheme, attack_years, n, k, seed, cap = args
    sc = Scenario(scn, breaks, advisory_lead=lead, capacity_per_year=cap)
    return [run_one(sc, scheme, ay, n=n, k=k, seed=seed) for ay in attack_years]


def main(argv=None):
    import argparse
    import multiprocessing as mp

    ap = argparse.ArgumentParser(description="Palimpsest v0.1")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--capacity", type=int, default=100)
    ap.add_argument("--leads", type=int, nargs="+", default=[-3, 0, 2, 10])
    ap.add_argument("--scenarios", nargs="+", default=list(standard_scenarios()))
    ap.add_argument("--schemes", nargs="+", default=list(SCHEMES))
    ap.add_argument("--out", default="results/run.json")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)

    scs = standard_scenarios()
    jobs = []
    for scn in a.scenarios:
        breaks = scs[scn]
        attack_years = sorted({y for y in breaks.values() if y is not None})
        for lead in a.leads:
            for scheme in a.schemes:
                jobs.append((scn, breaks, lead, scheme, attack_years, a.n, a.k, a.seed, a.capacity))
    with mp.Pool(a.jobs) as pool:
        runs = [r for rs in pool.imap_unordered(run_cell, jobs) for r in rs]
    summary = summarize(runs)
    with open(a.out, "w") as f:
        json.dump({"version": "0.1.0", "args": vars(a), "summary": summary, "runs": runs}, f)
    for s in summary:
        print(f'{s["scenario"]:13s} lead={s["advisory_lead"]:>3d} {s["scheme"]:17s} '
              f'unavail={s["unavailable_years"]:2d} unsafe={s["unsafe_years"]:2d} '
              f'ev={s["evidence_bytes_final"]:6d}B')


if __name__ == "__main__":
    main()
