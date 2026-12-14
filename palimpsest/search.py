"""Worst-case search beyond the grid (0.9.0).

A grid shows how an entry behaves in the conditions someone chose to try. This module looks for the condition in
which the entry does worst *compared with the best reference in that same condition* (its regret), searching a
bounded threat model with random sampling and then hill climbing. Comparing with the best reference keeps the
search honest: "everything breaks in year 0 and every byte is recorded" hurts every entry and is not reported as
a weakness of this one. Falsification-based testing of automated driving uses the same idea.

    python -m palimpsest.search --track confidentiality --entry c4_policy_migrate --pack ledger-jp [--budget 150]
    python -m palimpsest.search --track integrity --entry s3_naive_resign [--budget 40]
"""
import argparse
import json
import math
import random

from . import core
from .algs import ECDSA, MLDSA
from .conf import CONF_SCHEMES, MLKEM, X25519, ConfScenario, run_one
from .model import H1, Scenario
from .packs import PACKS

CONF_BOUNDS = {          # the threat model searched: the stress grid's ranges, made continuous and combined freely
    "x25519_break": (0, 40), "mlkem_break": (0, 40), "p_x25519": 0.8, "p_mlkem": 0.4,
    "lead": (-5, 10), "capacity": (1, 300), "transit": (0.0, 1.0), "adaptive_backups": (0, 5),
    "downgrade": (0.0, 0.5),
}
INT_BOUNDS = {
    "ecdsa_break": (0, 30), "mldsa_after": (0, 20), "p_mldsa": 0.4, "hash_break": (0, 30), "p_hash": 0.4,
    "lead": (-5, 10), "capacity": (10, 300), "tsa_lag": (0, 8), "verifier_margin": (-3, 3),
}
CONF_REFS = ("c0_x25519", "c1_x25519_rewrap", "c2_mlkem", "c3_xwing_combiner", "c4_policy_migrate", "c5_mlkem_rewrap")
INT_REFS = ("ers_rfc4998", "s3t_resign_timed", "lta_per_record")


# ---------------------------------------------------------------- confidentiality
def _conf_sample(rng):
    b = CONF_BOUNDS
    p = {"x25519_break": rng.randint(*b["x25519_break"]) if rng.random() < b["p_x25519"] else None,
         "mlkem_break": rng.randint(*b["mlkem_break"]) if rng.random() < b["p_mlkem"] else None,
         "lead": rng.randint(*b["lead"]), "capacity": int(round(math.exp(rng.uniform(0, math.log(300))))),
         "transit": round(rng.uniform(*b["transit"]), 2), "adaptive_backups": rng.randint(*b["adaptive_backups"]),
         "downgrade": round(rng.uniform(*b["downgrade"]), 2)}
    if p["x25519_break"] is None and p["mlkem_break"] is None:
        p["x25519_break"] = rng.randint(*b["x25519_break"])
    return p


def _conf_neighbour(p, rng):
    q = dict(p)
    k = rng.choice(list(q))
    if k in ("x25519_break", "mlkem_break"):
        q[k] = None if (q[k] is not None and rng.random() < 0.2) else max(0, min(40, (q[k] or 20) + rng.choice((-3, -1, 1, 3))))
        if q["x25519_break"] is None and q["mlkem_break"] is None:
            q[k] = 20
    elif k == "lead":
        q[k] = max(-5, min(10, q[k] + rng.choice((-2, -1, 1, 2))))
    elif k == "capacity":
        q[k] = max(1, min(300, int(q[k] * rng.choice((0.5, 0.8, 1.25, 2)))))
    elif k == "transit":
        q[k] = round(max(0.0, min(1.0, q[k] + rng.choice((-0.2, -0.1, 0.1, 0.2)))), 2)
    elif k == "adaptive_backups":
        q[k] = max(0, min(5, q[k] + rng.choice((-1, 1))))
    else:
        q[k] = round(max(0.0, min(0.5, q[k] + rng.choice((-0.1, -0.05, 0.05, 0.1)))), 2)
    return q


def _conf_scenario(pack, p, i):
    return ConfScenario(f"search-{pack}-{i}", pack, {X25519: p["x25519_break"], MLKEM: p["mlkem_break"]},
                        advisory_lead=p["lead"], migrate_year=5, capacity_per_year=p["capacity"], backup_years=(),
                        seed=7000 + i, transit_capture=p["transit"], adaptive_backups=p["adaptive_backups"],
                        downgrade_share=p["downgrade"])


def _conf_eval(entry, refs, pack, p, i):
    sc = _conf_scenario(pack, p, i)
    mine = run_one(sc, entry)["metrics"]["exposed_share"]
    ref = {r: run_one(sc, r)["metrics"]["exposed_share"] for r in refs}
    best = min(ref, key=lambda r: (ref[r], r))
    return {"regret": mine - ref[best], "entry": mine, "best_reference": best, "reference_value": ref[best],
            "params": p}


# ---------------------------------------------------------------- integrity
def _int_sample(rng):
    b = INT_BOUNDS
    return {"ecdsa_break": rng.randint(*b["ecdsa_break"]),
            "mldsa_after": rng.randint(*b["mldsa_after"]) if rng.random() < b["p_mldsa"] else None,
            "hash_break": rng.randint(*b["hash_break"]) if rng.random() < b["p_hash"] else None,
            "lead": rng.randint(*b["lead"]), "capacity": rng.randint(*b["capacity"]),
            "tsa_lag": rng.randint(*b["tsa_lag"]), "verifier_margin": rng.randint(*b["verifier_margin"])}


def _int_neighbour(p, rng):
    q = dict(p)
    k = rng.choice(list(q))
    lo, hi = INT_BOUNDS[k] if k in INT_BOUNDS else (0, 20)
    if q[k] is None:
        q[k] = (lo + hi) // 2
    elif k in ("mldsa_after", "hash_break") and rng.random() < 0.2:
        q[k] = None
    else:
        step = 30 if k == "capacity" else 1
        q[k] = max(lo, min(hi, q[k] + rng.choice((-2, -1, 1, 2)) * step))
    return q


def _int_eval(entry, refs, p, i, n=60, k=3):
    from .runner import run_cell
    b = {ECDSA: p["ecdsa_break"]}
    if p["mldsa_after"] is not None:
        b[MLDSA] = p["ecdsa_break"] + p["mldsa_after"]
    h = {H1: p["hash_break"]} if p["hash_break"] is not None else {}
    sc = Scenario(f"isearch-{i}", b, hash_breaks=h, advisory_lead=p["lead"], verifier_margin=p["verifier_margin"],
                  capacity_per_year=p["capacity"], tsa_lag=p["tsa_lag"])

    def score(s):
        m = run_cell((sc, s, sc.event_years()[:1], n, k, 1))["metrics"]
        forged = 1 if (m.get("unsafe_w30") or 0) > 0 or (m.get("pre_far") or 0) > 0 else 0
        return forged, 1 - m["frr_w30"]
    mine = score(entry)
    ref = {r: score(r) for r in refs if r != entry}
    best = min(ref, key=lambda r: (ref[r][0], -ref[r][1], r))
    # a forgery the best reference avoids outweighs any loss of genuine records
    regret = (mine[0] - ref[best][0]) + (ref[best][1] - mine[1]) / 10
    return {"regret": regret, "entry": {"forgery_accepted": mine[0], "genuine_kept": mine[1]},
            "best_reference": best, "reference_value": {"forgery_accepted": ref[best][0], "genuine_kept": ref[best][1]},
            "params": p}


# ---------------------------------------------------------------- protocol
PROTO_BOUNDS = {"loss": (0.0, 0.30), "rtt_ms": (5, 400), "mtu": (400, 1500), "p_legacy": 0.3, "cwnd": (2, 20)}
PROTO_ATTEMPTS = 60


def _proto_sample(rng):
    b = PROTO_BOUNDS
    return {"loss": round(rng.uniform(*b["loss"]), 3), "rtt_ms": rng.randint(*b["rtt_ms"]),
            "mtu": rng.randint(*b["mtu"]), "peer_pq": rng.random() > b["p_legacy"],
            "cwnd": rng.randint(*b["cwnd"])}


def _proto_neighbour(p, rng):
    q = dict(p)
    k = rng.choice(list(q))
    if k == "loss":
        q[k] = round(max(0.0, min(0.30, q[k] + rng.choice((-0.05, -0.01, 0.01, 0.05)))), 3)
    elif k == "peer_pq":
        q[k] = not q[k]
    elif k == "cwnd":
        q[k] = max(2, min(20, q[k] + rng.choice((-2, -1, 1, 2))))
    else:
        lo, hi = PROTO_BOUNDS[k]
        q[k] = max(lo, min(hi, int(q[k] * rng.choice((0.6, 0.85, 1.2, 1.6)))))
    return q


def _proto_eval(entry, refs, p, i):
    from . import protocol as P
    cond = {k: p[k] for k in ("loss", "rtt_ms", "mtu", "peer_pq")}
    by_name = {c.name: c for c in P.REFERENCE}
    by_name[entry.name if hasattr(entry, "name") else entry] = entry if hasattr(entry, "name") else by_name[entry]
    old_cwnd = P.INITCWND
    P.INITCWND = p["cwnd"]
    try:
        def score(cfg):
            rs = [P.handshake(cfg, cond, s) for s in range(PROTO_ATTEMPTS)]
            return sum(1 for r in rs if r["ok"] and r["ms"] <= r["clean_ms"] + 1e-9) / len(rs)
        mine = score(by_name[entry.name if hasattr(entry, "name") else entry])
        ref = {r: score(by_name[r]) for r in refs}
    finally:
        P.INITCWND = old_cwnd
    best = max(ref, key=lambda r: (ref[r], r))
    return {"regret": ref[best] - mine, "entry": mine, "best_reference": best, "reference_value": ref[best],
            "params": p}


# ---------------------------------------------------------------- search
def search(track, entry, pack=None, budget=150, seed=0, refs=None):
    if track == "protocol":
        from . import protocol as P
        name = entry.name if hasattr(entry, "name") else entry
        refs = [c.name for c in P.REFERENCE if c.name != name]
        sample, neigh = _proto_sample, _proto_neighbour
        ev = lambda p, i: _proto_eval(entry, refs, p, i)
    elif track == "confidentiality":
        refs = [r for r in (refs or CONF_REFS) if r != entry]
        sample, neigh = _conf_sample, _conf_neighbour
        ev = lambda p, i: _conf_eval(entry, refs, pack, p, i)
    else:
        refs = [r for r in (refs or INT_REFS) if r != entry]
        sample, neigh = _int_sample, _int_neighbour
        ev = lambda p, i: _int_eval(entry, refs, p, i)
    best = core.optimize(sample, neigh, ev, budget=budget, seed=seed)
    best.update({"track": track, "entry_name": entry.name if hasattr(entry, "name") else entry,
                 "pack": pack, "references": refs})
    return best


def describe(r):
    p = r["params"]
    if r["track"] == "protocol":
        return (f"{p['loss']:.1%} packet loss, {p['rtt_ms']} ms round trip, MTU {p['mtu']} B, peer "
                f"{'supports' if p['peer_pq'] else 'has no'} post-quantum, initial congestion window {p['cwnd']}: "
                f"{r['entry']:.2f} of handshakes need no retransmission, against {r['reference_value']:.2f} for "
                f"{r['best_reference']}")
    if r["track"] == "confidentiality":
        yrs = lambda v: "never" if v is None else str(2026 + v)
        return (f"X25519 broken {yrs(p['x25519_break'])}, ML-KEM-768 broken {yrs(p['mlkem_break'])}, warning "
                f"{p['lead']:+d} years, re-wrap capacity {p['capacity']}/year, {p['transit']:.0%} of transfers "
                f"recorded, {p['adaptive_backups']} insider-timed backup copies, {p['downgrade']:.0%} of transfers "
                f"downgraded: exposed {r['entry']:.2f} vs {r['reference_value']:.2f} for {r['best_reference']}")
    yrs = lambda v: "never" if v is None else str(2026 + v)
    return (f"ECDSA broken {yrs(p['ecdsa_break'])}, ML-DSA broken "
            f"{'never' if p['mldsa_after'] is None else yrs(p['ecdsa_break'] + p['mldsa_after'])}, SHA-256 collisions "
            f"{yrs(p['hash_break'])}, warning {p['lead']:+d} years, verifier margin {p['verifier_margin']:+d}, "
            f"capacity {p['capacity']}/year, TSA lag {p['tsa_lag']} years: forgery accepted "
            f"{r['entry']['forgery_accepted']}, genuine kept {r['entry']['genuine_kept']:.2f} vs "
            f"{r['reference_value']['forgery_accepted']} / {r['reference_value']['genuine_kept']:.2f} for {r['best_reference']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--track", choices=["confidentiality", "integrity", "protocol"], required=True)
    ap.add_argument("--entry", required=True)
    ap.add_argument("--pack", default="ledger-jp")
    ap.add_argument("--budget", type=int, default=150)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    r = search(a.track, a.entry, a.pack, a.budget, a.seed)
    print(describe(r))
    print(json.dumps(r, default=str))


if __name__ == "__main__":
    main()
