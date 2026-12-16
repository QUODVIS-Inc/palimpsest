#!/usr/bin/env python3
"""PAL-34 (exploratory): structural audit of the batch model used in PAL-31. Writes results/pal34.json.

Questions:
  1. Was "no ranking reversal between the record and batch models" close to guaranteed by construction?
  2. Does that survive other batch sizes, a fixed token overhead, size-dependent processing, and fixed evidence groups?
  3. Is the PAL-31 "offline optimum" for the batch model actually optimal?

All data are synthetic: the 400 PAL-31 archives, regenerated from seed 31.
"""
import itertools
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pal31  # noqa: E402

N, PASS = pal31.N, pal31.PASS


def run_order(order, p, expiry, batch, wait, groups=None):
    """Commit time per record under one executor. Expired records are skipped when reached.

    groups: optional label per record. A group is indivisible: it is reached at the position of its first member in
    `order`, all members are processed, and all commit together at the end of the group plus `wait`.
    """
    out = np.full(len(p), np.inf)
    t = 0.0
    if groups is not None:
        seen = set()
        for j in order:
            g = groups[j]
            if g in seen:
                continue
            seen.add(g)
            members = np.flatnonzero(groups == g)
            if expiry[members].max() <= t:
                continue
            t += p[members].sum() + wait
            out[members] = t
        return out
    open_ = []
    for j in order:
        if expiry[j] <= t:
            continue
        t += p[j]
        open_.append(j)
        if len(open_) == batch:
            t += wait
            out[open_] = t
            open_ = []
    if open_:
        t += wait
        out[open_] = t
    return out


def variants():
    """name -> function(archive) -> (per-record processing time, batch size, wait per batch, groups or None)."""
    out = {}
    for b in (1, 5, 20, 100):
        out[f"normalised_b{b}"] = (lambda a, b=b: (np.full(N, .5 * PASS / N), b, .5 * PASS * b / N, None))
    for tau in (.02, .2, .8):
        out[f"token_{tau}_b20"] = (lambda a, tau=tau: (np.full(N, .5 * PASS / N), 20, tau, None))
    out["size_dependent_b20"] = lambda a: (.5 * PASS * a["size"] / a["size"].sum(), 20, .2, None)
    out["partial_final_b30"] = lambda a: (np.full(N, .5 * PASS / N), 30, .5 * PASS * 30 / N, None)
    groups = np.random.default_rng(34).permutation(np.repeat(np.arange(N // 20), 20))
    out["fixed_groups_20"] = lambda a: (np.full(N, .5 * PASS / N), 20, .2, groups)
    return out


def utilities(a):
    """variant -> (train utility per order, test utility per order)."""
    res = {}
    V = variants()
    orders = [pal31.make_order(n, a["perm"], a["size"], a["created"], a["expiry"], a["train"]) for n in pal31.ORDERS]
    for v, f in V.items():
        p, b, wait, groups = f(a)
        tr, te = [], []
        for name, order in zip(pal31.ORDERS, orders):
            exp_for_skip = np.full(N, np.inf) if name == "oldest-first" else a["expiry"]
            c = run_order(order, p, exp_for_skip, b, wait, groups)
            tr.append(np.nanmean(pal31.continuity(c, a["expiry"], a["train"])))
            te.append(np.nanmean(pal31.continuity(c, a["expiry"], a["test"])))
        res[v] = (np.array(tr), np.array(te))
    return res


def compare(all_u, record):
    out = {}
    for v in variants():
        rev = pairs = 0
        loss = []
        for u, r in zip(all_u, record):
            kp = int(np.argmax(np.round(r[0], 12)))
            ke = int(np.argmax(np.round(u[v][0], 12)))
            loss.append(u[v][1][ke] - u[v][1][kp])
            for i, j in itertools.combinations(range(len(pal31.ORDERS)), 2):
                x, y = r[1][i] - r[1][j], u[v][1][i] - u[v][1][j]
                if abs(x) > .01 and abs(y) > .01:
                    pairs += 1
                    rev += int((x > 0) != (y > 0))
        loss = 100 * np.array(loss)
        out[v] = {"reversals": rev, "pairs_compared": pairs,
                  "record_planner_loss_mean_points": float(loss.mean()),
                  "record_planner_loss_p95_points": float(np.quantile(loss, .95)),
                  "record_planner_loss_max_points": float(loss.max()),
                  "best_order_mean_utility": float(np.mean([u[v][1].max() for u in all_u]))}
    return out


# ------------------------------------------------------------------ question 3: is the offline reference optimal?
def brute_force(p, b, wait, z, at_risk, early_flush):
    """Most at-risk records committed strictly before z, by exhaustive search.

    Actions: any ordered list of distinct records, cut into consecutive batches. Without early_flush every batch but
    the last must hold exactly b records (the last batch is whatever remains when the submitted list ends). With
    early_flush any batch may hold 1..b records.
    """
    n = len(p)
    best = 0
    for k in range(n + 1):
        for seq in itertools.permutations(range(n), k):
            if early_flush:
                cuts_iter = (c for m in range(k + 1) for c in itertools.combinations(range(1, k), m))
            else:
                cuts_iter = [tuple(range(b, k, b))]
            for cuts in cuts_iter:
                edges = [0, *cuts, k]
                if any(hi - lo > b for lo, hi in zip(edges, edges[1:])):
                    continue
                t, got = 0.0, 0
                for lo, hi in zip(edges, edges[1:]):
                    if lo == hi:
                        continue
                    t += sum(p[i] for i in seq[lo:hi]) + wait
                    if t < z:
                        got += sum(1 for i in seq[lo:hi] if at_risk[i])
                best = max(best, got)
    return best


def closed_form(p_risk, b, wait, z):
    """max K such that the K shortest at-risk records, in ceil(K/b) batches, all commit strictly before z."""
    s = np.sort(p_risk)
    best = 0
    for k in range(1, len(s) + 1):
        if s[:k].sum() + math.ceil(k / b) * wait < z:
            best = k
    return best


def pal31_reference(p_risk, b, wait, z):
    """What pal31.offline computes: submit every at-risk record, shortest first, flush when full or at the end."""
    s = np.sort(p_risk)
    c = run_order(np.arange(len(s)), s, np.full(len(s), np.inf), b, wait)
    return int((c < z).sum())


def optimality_check(instances=300):
    rng = np.random.default_rng(3401)
    agree_fixed = agree_flush = below = 0
    for _ in range(instances):
        n = 6
        p = rng.uniform(.1, 1.0, n)
        at_risk = rng.random(n) < .7
        b, wait = 3, float(rng.uniform(.2, 1.5))
        z = float(rng.uniform(.5, 6.0))
        cf = closed_form(p[at_risk], b, wait, z)
        agree_fixed += brute_force(p, b, wait, z, at_risk, False) == cf
        agree_flush += brute_force(p, b, wait, z, at_risk, True) == cf
        below += pal31_reference(p[at_risk], b, wait, z) < cf
    return {"instances": instances, "records": 6, "batch": 3,
            "closed_form_equals_brute_force_flush_at_list_end": int(agree_fixed),
            "closed_form_equals_brute_force_early_flush": int(agree_flush),
            "pal31_reference_strictly_below_optimum": int(below)}


def offline_gap(archives):
    """PAL-31's batch reference against the exact optimum, on the PAL-31 test breaks."""
    p, b, wait = np.full(N, .5 * PASS / N), 20, .5 * PASS * 20 / N
    ref, opt = [], []
    for a in archives:
        r_, o_ = [], []
        for z in a["test"]:
            risk = a["expiry"] > z
            m = int(risk.sum())
            if not m:
                continue
            full, rest = divmod(m, b)
            t_full = np.arange(1, full + 1) * (b * p[0] + wait)
            got = b * int((t_full < z).sum())
            if rest and (full * (b * p[0] + wait) + rest * p[0] + wait) < z:
                got += rest
            k = np.arange(1, m + 1)
            ok = k * p[0] + np.ceil(k / b) * wait < z
            r_.append(got / m)
            o_.append((k[ok].max() if ok.any() else 0) / m)
        ref.append(np.mean(r_))
        opt.append(np.mean(o_))
    d = 100 * (np.array(opt) - np.array(ref))
    return {"pal31_reference_mean": float(np.mean(ref)), "exact_optimum_mean": float(np.mean(opt)),
            "gap_mean_points": float(d.mean()), "gap_max_points": float(d.max()),
            "archives_with_gap_over_1_point": int((d > 1).sum())}


def counterexample():
    """Two orders whose ranking flips between record-level and batch-20 commitment, at one break time."""
    n = 40
    risk_a = np.r_[np.ones(15), np.zeros(5), np.ones(10), np.zeros(10)]
    risk_b = np.r_[np.ones(20), np.zeros(10), np.ones(5), np.zeros(5)]
    k_record, k_batch = 30, 20
    return {"records": n, "at_risk": int(risk_a.sum()),
            "record_level_committed": {"A": int(risk_a[:k_record].sum()), "B": int(risk_b[:k_record].sum())},
            "batch20_committed": {"A": int(risk_a[:k_batch].sum()), "B": int(risk_b[:k_batch].sum())}}


def run(n_archives=pal31.ARCHIVES):
    rng = np.random.default_rng(pal31.SEED)
    archives = [pal31.archive(rng) for _ in range(n_archives)]
    record = []
    for a in archives:
        s = pal31.study(a)
        record.append((np.array(s["train_u"]["record"]), s["test_u"]["record"]))
    all_u = [utilities(a) for a in archives]
    return {"archives": n_archives, "data": "synthetic (PAL-31, seed 31)",
            "against_record_model": compare(all_u, record),
            "offline_reference": offline_gap(archives),
            "optimality_check": optimality_check(), "counterexample": counterexample()}


def main():
    out = run()
    (ROOT / "results" / "pal34.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
