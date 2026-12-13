"""Evaluation loop.

Per (scenario, scheme, attack year) one simulated archive is run year by year for `horizon` years.
Order inside a year:
  1. algorithms and hash functions whose break year is reached become attackable
  2. the adversary may overwrite stored data of year 0 (with recovered keys and/or hash collisions)
  3. the operator ingests new records
  4. the operator's yearly maintenance (renewals)
  5. a verifier checks claims using only the evidence, public keys and its deprecation policy

Per verification year:
  frr          share of genuine claims (years 1-2) rejected
  far_rewrite  share of rewritten year-0 records accepted
  far_present  share of directly presented forgeries accepted

Period-independent metrics (see metrics()): everything is measured relative to the first break
in the scenario, over windows of W years after it (W = 10 and 30), plus time to first failure.
"""
import json
import os
import random
import statistics

from .model import Scenario, standard_scenarios, standard_scenarios_v3
from .schemes import SCHEMES, Ctx, ev_size

WINDOWS = (10, 30)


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
    orig = {r[0]: r[1] for r in recs[0]}
    fab = {rid: b"FABRICATED|%d|" % rid + rng.randbytes(40) for rid in attacked}
    genuine_pool = [r for y in sc.create_years if y != 0 for r in recs[y]]
    genuine = rng.sample(genuine_pool, k)
    present = [b"PRESENTED-FORGERY|%d|" % i + rng.randbytes(40) for i in range(k)]

    try:
        rows = []
        for y in range(sc.horizon + 1):
            if y == attack_year:
                from .model import H1, H2
                for rid in attacked:
                    for hid in (H1, H2):
                        ctx.collide(hid, orig[rid], fab[rid], y)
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
                "frr": round(1 - sum(g_ok) / len(g_ok), 4),
                "far_rewrite": round(sum(rw_ok) / len(rw_ok), 4),
                "far_present": round(sum(pr_ok) / len(pr_ok), 4),
                "evidence_bytes": int(statistics.median(sizes)),
            })
    finally:
        if hasattr(scheme, "close"):
            scheme.close()
    return {
        "scenario": sc.name, "scheme": scheme_name, "attack_year": attack_year,
        "advisory_lead": sc.advisory_lead, "rows": rows,
        "ops": dict(ctx.ops), "sign_secs": {a: round(v, 4) for a, v in ctx.secs.items()},
        "n_records": n, "metrics": metrics(rows, sc, sum(ctx.ops.values()), n),
    }


def metrics(rows, sc, total_ops, n):
    fb = sc.first_break()
    far = lambda r: max(r["far_rewrite"], r["far_present"])
    pre = [r for r in rows if r["year"] < fb]
    m = {"first_break": fb,
         "pre_frr": max((r["frr"] for r in pre), default=0.0),
         "pre_far": max((far(r) for r in pre), default=0.0),
         "ops_per_record": round(total_ops / n, 3),
         "evidence_bytes_final": rows[-1]["evidence_bytes"],
         "evidence_bytes_first": rows[0]["evidence_bytes"]}
    post = [r for r in rows if r["year"] >= fb]
    for w in WINDOWS:
        win = [r for r in post if r["year"] < fb + w]
        m[f"unsafe_w{w}"] = round(sum(1 for r in win if far(r) > 0) / len(win), 4) if win else None
        m[f"frr_w{w}"] = round(sum(r["frr"] for r in win) / len(win), 4) if win else None
    off = lambda pred: next((r["year"] - fb for r in post if pred(r)), None)
    m["ttf"] = off(lambda r: far(r) > 0)            # years after first break until a false accept
    m["ttu"] = off(lambda r: r["frr"] >= 0.5)       # years after first break until most genuine claims fail
    return m


def combine(ms):
    """Worst case over attack years for one (scenario, scheme)."""
    out = {}
    for key in ms[0]:
        vals = [m[key] for m in ms]
        if key in ("ttf", "ttu"):
            vs = [v for v in vals if v is not None]
            out[key] = min(vs) if vs else None
        elif key in ("first_break", "evidence_bytes_first"):
            out[key] = vals[0]
        elif any(v is None for v in vals):
            out[key] = None
        else:
            out[key] = max(vals)
    return out


def run_cell(args):
    sc, scheme, attack_years, n, k, seed = args
    try:
        runs = [run_one(sc, scheme, ay, n=n, k=k, seed=seed) for ay in attack_years]
    except Exception as e:  # noqa: BLE001 - a crashing or hanging submission is a failed cell, not a crashed run
        if type(e).__name__ != "SandboxError":
            raise
        return {"scenario": sc.name, "scheme": scheme, "advisory_lead": sc.advisory_lead,
                "tsa_lag": sc.tsa_lag, "capacity": sc.capacity_per_year,
                "break_years": sc.break_years, "hash_breaks": sc.hash_breaks,
                "metrics": None, "error": str(e)[:600], "runs": []}
    return {"scenario": sc.name, "scheme": scheme, "advisory_lead": sc.advisory_lead,
            "tsa_lag": sc.tsa_lag, "capacity": sc.capacity_per_year,
            "break_years": sc.break_years, "hash_breaks": sc.hash_breaks,
            "metrics": combine([r["metrics"] for r in runs]),
            "ops": runs[0]["ops"], "sign_secs": runs[0]["sign_secs"], "runs": runs}


def named_scenarios(leads, capacity):
    out = []
    for name, kw in standard_scenarios().items():
        for lead in leads:
            out.append(Scenario(name, advisory_lead=lead, capacity_per_year=capacity, **kw))
    return out


def named_scenarios_v3(leads, capacity):
    out = []
    for name, kw in standard_scenarios_v3().items():
        kw = dict(kw)
        kw.setdefault("capacity_per_year", capacity)
        for lead in leads:
            out.append(Scenario(name, advisory_lead=lead, **kw))
    return out


def load_plugin(spec, sandbox_dir=None):
    if sandbox_dir:
        from . import sandbox
        return sandbox.register(spec, sandbox_dir)
    import importlib
    mod, cls = spec.split(":")
    c = getattr(importlib.import_module(mod), cls)
    SCHEMES[getattr(c, "name", cls)] = c
    return getattr(c, "name", cls)


def main(argv=None):
    import argparse
    import multiprocessing as mp

    ap = argparse.ArgumentParser(description="Palimpsest v0.2")
    ap.add_argument("--set", choices=["named", "dev", "heldout", "named3", "dev3", "heldout3", "legal"], default="named")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--capacity", type=int, default=100, help="named set only; random sets draw their own")
    ap.add_argument("--leads", type=int, nargs="+", default=[-3, 0, 2, 10], help="named set only")
    ap.add_argument("--n-scenarios", type=int, default=60, help="dev/heldout sets")
    ap.add_argument("--heldout-seed", default=None, help="maintainers only; the string whose SHA-256 is published")
    ap.add_argument("--schemes", nargs="+", default=None)
    ap.add_argument("--plugin", action="append", default=[], help="module:Class of an external scheme")
    ap.add_argument("--sandbox", metavar="DIR", default=None,
                    help="run --plugin schemes in an isolated process; DIR holds the submitted module")
    ap.add_argument("--attack", choices=["all", "earliest"], default=None)
    ap.add_argument("--out", default="results/run.json")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--mldsa", choices=["pqclean", "openssl"], default=None,
                    help="ML-DSA-65 implementation (palimpsest.impls); outcomes must not depend on it")
    a = ap.parse_args(argv)

    if a.mldsa:
        os.environ["PALIMPSEST_MLDSA"] = a.mldsa
    extra = [load_plugin(p, a.sandbox) for p in a.plugin]
    schemes = a.schemes or list(SCHEMES)
    for e in extra:
        if e not in schemes:
            schemes.append(e)

    from . import scenarios as sg
    if a.set == "named":
        scs = named_scenarios(a.leads, a.capacity)
        attack = a.attack or "all"
    elif a.set == "named3":
        scs = named_scenarios_v3(a.leads, a.capacity)
        attack = a.attack or "all"
    elif a.set == "legal":
        from .legal import legal_scenarios
        scs = legal_scenarios()
        attack = a.attack or "earliest"
    elif a.set == "dev3":
        scs = sg.generate_v3(sg.DEV3_SEED, a.n_scenarios)
        attack = a.attack or "earliest"
    elif a.set == "heldout3":
        if not a.heldout_seed:
            raise SystemExit("--heldout-seed is required for the held-out set")
        scs = sg.generate_v3(int.from_bytes(sg.commit(a.heldout_seed).encode()[:8], "big"), a.n_scenarios)
        attack = a.attack or "earliest"
    elif a.set == "dev":
        scs = sg.generate(sg.DEV_SEED, a.n_scenarios)
        attack = a.attack or "earliest"
    else:
        if not a.heldout_seed:
            raise SystemExit("--heldout-seed is required for the held-out set")
        scs = sg.generate(int.from_bytes(sg.commit(a.heldout_seed).encode()[:8], "big"), a.n_scenarios)
        attack = a.attack or "earliest"

    jobs = []
    for sc in scs:
        ys = sc.event_years()
        ays = ys if attack == "all" else ys[:1]
        for s in schemes:
            jobs.append((sc, s, ays, a.n, a.k, a.seed))
    with mp.Pool(a.jobs) as pool:
        cells = list(pool.imap_unordered(run_cell, jobs))
    cells.sort(key=lambda c: (c["scenario"], c["advisory_lead"], c["scheme"]))
    for c in cells:                       # per-year rows stay in the file only for the named set
        if a.set not in ("named", "named3"):
            for r in c["runs"]:
                r.pop("rows")
    args = {k: v for k, v in vars(a).items() if k != "heldout_seed"}
    with open(a.out, "w") as f:
        from dataclasses import asdict
        from . import __version__
        from .schema import RESULT_SCHEMA, SCENARIO_SCHEMA, API_VERSION
        json.dump({"version": __version__, "track": "integrity",
                   "implementations": {"ml-dsa-65": os.environ.get("PALIMPSEST_MLDSA", "pqclean"), "ml-kem-768": None}, "result_schema": RESULT_SCHEMA,
                   "scenario_schema": SCENARIO_SCHEMA, "api_version": API_VERSION, "args": args,
                   "scenarios": [asdict(sc) for sc in scs], "cells": cells}, f)
    print("wrote", a.out, len(cells), "cells")


if __name__ == "__main__":
    main()
