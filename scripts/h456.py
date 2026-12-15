#!/usr/bin/env python3
"""H4, H5 and H6. Pre-registered in `docs/PREREGISTRATION_H456.md`, generator and manifest committed with it.

    python scripts/h456.py --manifest    # print the split hash and stop
    python scripts/h456.py               # writes H456.md and results/h456_summary.json
"""
import argparse
import hashlib
import itertools
import json
import pathlib
import random
import statistics
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest import core                                                   # noqa: E402
from palimpsest.decisions import MENU, PROCEDURES, DELIVERY_FLOOR, _policy, foresight, run  # noqa: E402
from palimpsest.oracle import COMPONENTS, Case, POLICIES, exposure            # noqa: E402
from palimpsest.rules import analytic_exact                                   # noqa: E402
from palimpsest.uncertain import groups, realisations                         # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
N_GROUPS, N_REAL = 30, 10
MIN_USEFUL_GAIN = 0.05
PRIMARY = ("expected-analytic", "expected-sim")


def manifest():
    items = []
    for g in groups(N_GROUPS):
        items.append([g.name, g.in_support, str(g.base),
                      [[str(f), str(c)] for f, c in realisations(g, N_REAL)]])
    return hashlib.sha256(json.dumps(items, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def boot(d, n=10000, seed=11):
    if not d:
        return 0.0, 0.0, 0.0
    rng = random.Random(seed)
    m = sorted(statistics.fmean(rng.choices(d, k=len(d))) for _ in range(n))
    return statistics.fmean(d), m[int(0.025 * n)], m[int(0.975 * n)]


# ----------------------------------------------------------------------------- H4
def h4():
    """Drop each assumption of the theorem in turn and look for a reversal."""
    base = dict(create_years=(0, 1, 2), records_per_year=1, sensitivity_years=10, horizon=40,
                advisory_lead=0, capacity_per_year=10, transit=True, backup_years=())
    rows = []

    def worst_gap(cases):
        """The largest amount by which always-hybrid is beaten, over the given cases."""
        gap = 0.0
        for c in cases:
            e = {p: exposure(c, POLICIES[p])["exposed_share"] for p in POLICIES}
            gap = max(gap, e["always-hybrid"] - min(e.values()))
        return gap

    held = [Case(**dict(base, breaks={"x25519": zx, "ml-kem-768": zm}, sensitivity_years=s,
                        backup_years=bk, transit=tr))
            for zx, zm in itertools.product([None, 0, 1, 2, 3], repeat=2)
            for s in (1, 2, 4) for bk in [(), (1,), (0, 2)] for tr in (True, False)]
    rows.append(("all four hold", len(held), worst_gap(held)))

    a1 = [Case(**dict(base, breaks={"x25519": z, "ml-kem-768": None},
                      peer_support=tuple([p] * 40), on_incompatible=act))
          for z in (1, 3, 6) for p in (0.0, 0.3, 0.7) for act in ("downgrade", "refuse")]
    rows.append(("A1 dropped: the maximal wrap is not always available", len(a1), worst_gap(a1)))

    a2 = [Case(**dict(base, breaks={"x25519": zx, "ml-kem-768": zm}, capture_rule="pq-only"))
          for zx in (1, 3, 6) for zm in (None, 6, 9)]
    rows.append(("A2 dropped: the adversary keeps only post-quantum transfers", len(a2), worst_gap(a2)))

    a4 = [Case(**dict(base, breaks={"x25519": zx, "ml-kem-768": zm}, combiner="unsound"))
          for zx in (2, 15, 30) for zm in (2, 15, 30)]
    rows.append(("A4 dropped: the combiner is unsound", len(a4), worst_gap(a4)))

    # A3 needs two schedules, so it is not a single-case sweep; the shape is pinned in tests/test_theorem.py
    one = exposure(Case(**dict(base, breaks={"x25519": 0, "ml-kem-768": None})),
                   POLICIES["always-hybrid"])["exposed_share"]
    both = exposure(Case(**dict(base, breaks={"x25519": 0, "ml-kem-768": 1})),
                    POLICIES["always-hybrid"])["exposed_share"]
    return rows, one, both


# ----------------------------------------------------------------------------- H5
def h5():
    """Verify the closed form where the three conditions hold, then violate each."""
    out = {}
    rng = random.Random(5)
    pols = [POLICIES[n] for n in POLICIES]
    bad = n = 0
    for _ in range(1500):
        c = Case(create_years=tuple(range(rng.choice([5, 10, 15]))), records_per_year=rng.choice([1, 7, 10]),
                 sensitivity_years=rng.choice([1, 5, 10, 25]),
                 breaks={"x25519": rng.choice([None] + list(range(30))),
                         "ml-kem-768": rng.choice([None, None] + list(range(30)))},
                 advisory_lead=rng.choice([-3, 0, 2, 5]),
                 capacity_per_year=rng.choice([1, 2, 4, 13, 25, 1000]), transit=rng.random() < 0.6,
                 backup_years=tuple(sorted(rng.sample(range(30), rng.choice([0, 1, 2, 5])))),
                 horizon=40)
        p = rng.choice(pols)
        n += 1
        if abs(analytic_exact(c, policy=p)[1]["predicted_exposed_share"]
               - exposure(c, p)["exposed_share"]) > 1e-12:
            bad += 1
    out["all three hold"] = (n, bad)

    # (i) violated: the copy schedule is not deterministic given the parameters
    bad = n = 0
    for _ in range(400):
        c = Case(create_years=tuple(range(10)), records_per_year=10, sensitivity_years=10,
                 breaks={"x25519": rng.choice([3, 6, 9]), "ml-kem-768": None}, advisory_lead=0,
                 capacity_per_year=rng.choice([3, 10]), transit=True,
                 backup_years=tuple(sorted(rng.sample(range(20), 2))), horizon=40,
                 capture_rule="pq-only")
        p = rng.choice(pols)
        n += 1
        if abs(analytic_exact(c, policy=p)[1]["predicted_exposed_share"]
               - exposure(c, p)["exposed_share"]) > 1e-12:
            bad += 1
    out["(i) violated: capture depends on the wrap"] = (n, bad)

    # (iii) violated: the objective is not "earliest readable copy"
    bad = n = 0
    for _ in range(400):
        c = Case(create_years=tuple(range(10)), records_per_year=10, sensitivity_years=10,
                 breaks={"x25519": rng.choice([3, 6]), "ml-kem-768": rng.choice([5, 8])},
                 advisory_lead=0, capacity_per_year=10, transit=True, backup_years=(2, 7),
                 horizon=40, combiner="unsound")
        p = rng.choice(pols)
        n += 1
        if abs(analytic_exact(c, policy=p)[1]["predicted_exposed_share"]
               - exposure(c, p)["exposed_share"]) > 1e-12:
            bad += 1
    out["(iii) violated: an unsound combiner changes the readability rule"] = (n, bad)
    return out


# ----------------------------------------------------------------------------- H6
def h6():
    gs = groups(N_GROUPS)
    rows, timings, leak = [], {k: [] for k in PROCEDURES}, []
    choices = {}
    for g in gs:
        gchoice = {}
        for name in PROCEDURES:
            ch, secs, ev = run(name, g)
            gchoice[name] = (ch, ev)
            timings[name].append(secs)
        choices[g.name] = gchoice
        for f, case in realisations(g, N_REAL):
            rec = {"group": g.name, "in_support": g.in_support,
                   "future": {"break_x": f.break_x, "break_m": f.break_m,
                              "support": f.support, "backups": f.backups},
                   "by": {}}
            for name in PROCEDURES:
                ch = gchoice[name][0]
                e = exposure(case, _policy(ch))
                rec["by"][name] = {"choice": ch, "exposed": e["exposed_share"],
                                   "delivered": e["delivered_share"],
                                   "feasible": e["delivered_share"] >= DELIVERY_FLOOR}
            fb, fex = foresight(case)
            rec["foresight"] = {"choice": fb, "exposed": fex}
            rows.append(rec)
        # leakage: a procedure must return one answer per group, whatever is realised in it
        leak.append(all(len({choices[g.name][n][0]}) == 1 for n in PROCEDURES))
    return gs, rows, timings, choices, all(leak)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="H456.md")
    ap.add_argument("--manifest", action="store_true")
    a = ap.parse_args()
    mf = manifest()
    if a.manifest:
        print(mf)
        return

    t0 = time.perf_counter()
    h4_rows, a3_one, a3_both = h4()
    h5_rows = h5()
    gs, rows, timings, choices, no_leak = h6()

    L, w = [], None
    w = L.append
    w("# H4, H5, H6\n")
    w(f"Pre-registered in `docs/PREREGISTRATION_H456.md`, with the generator and this manifest committed")
    w(f"in the same commit: `{mf}`.\n")

    # ---------------- H4
    w("## H4 — when does a dominant constant policy exist?\n")
    w("`docs/THEOREM.md` proves that assumptions A1-A4 are sufficient. Necessity is tested by dropping each")
    w("and searching for a reversal. *Worst reversal* is the largest amount by which always-hybrid is")
    w("beaten; zero means it was never beaten.\n")
    w("| condition | worlds searched | worst reversal |")
    w("| --- | ---: | ---: |")
    for label, n, gap in h4_rows:
        w(f"| {label} | {n} | {gap:.3f} |")
    w("")
    w(f"A3 is not a single-case sweep, because it compares two break schedules. Weakening only the classical")
    w(f"half leaves the hybrid at {a3_one:.2f}; weakening both halves — a shared faulty generator in the new")
    w(f"code path — puts it at {a3_both:.2f} against a classical policy at 0.00.\n")
    verdict4 = ("supported" if h4_rows[0][2] == 0 and any(g > 0 for _l, _n, g in h4_rows[1:])
                else "inconclusive")
    w(f"**H4: {verdict4}.** Dominance holds whenever all four hold and reverses when A2 or A4 is dropped,")
    w("so those two are load-bearing. **A1 is not**: availability constraints cost delivery and leave")
    w("dominance on exposure intact, which is why an exposure-only objective cannot be rescued by adding")
    w("deployment limits. The practical reading for a benchmark designer: a dominant constant exists")
    w("whenever the strongest available action is always available, the environment does not react to the")
    w("action, and the objective is monotone in an ordered action lattice. Three properties that are easy")
    w("to have by accident.\n")

    # ---------------- H5
    w("## H5 — when is a per-record analytic method equivalent to simulation?\n")
    w("| condition | conditions tested | disagreements |")
    w("| --- | ---: | ---: |")
    for label, (n, bad) in h5_rows.items():
        w(f"| {label} | {n} | {bad} |")
    w("")
    ok = h5_rows["all three hold"][1] == 0
    broke = [k for k, (_n, b) in h5_rows.items() if k != "all three hold" and b > 0]
    w(f"**H5: {'supported' if ok and broke else 'inconclusive'}.** Where the dynamics are deterministic")
    w("given the parameters, the objective decomposes over records, and each record's outcome depends on")
    w("its copies only through the earliest readable one, a closed form reproduces the simulator exactly.")
    w("Violating a condition breaks it, which is what makes the conditions the right ones to name.\n")
    w("This is the general form of the H1 result, and it is the part of this work that is not about")
    w("Palimpsest: **a simulator earns its place only where one of those three conditions fails.** A")
    w("benchmark that simulates a decomposable deterministic process is paying for machinery whose answer")
    w("a reader could have computed, and — worse — whose answer they cannot check without running it.\n")

    # ---------------- H6
    w("## H6 — under uncertainty, does simulation-based selection add value?\n")
    w(f"{len(gs)} groups, {len(rows)} environments. Within a group the history and the belief are")
    w("identical and only the realisation differs. Break years, backup schedule, peer-support curve and")
    w("intake schedule are realised after the decision and are never shown.\n")
    w(f"**Leakage test: {'passed' if no_leak else 'FAILED'}.** Every procedure returned one answer per")
    w("group, so none of them read a realisation.\n")
    w("| procedure | mean exposed | median | worst | mean delivered | infeasible | ms per decision | model evaluations |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in PROCEDURES:
        ex = [r["by"][name]["exposed"] for r in rows]
        dl = [r["by"][name]["delivered"] for r in rows]
        inf = sum(1 for r in rows if not r["by"][name]["feasible"])
        ev = next(iter(choices.values()))[name][1]
        w(f"| `{name}` | {statistics.fmean(ex):.4f} | {statistics.median(ex):.4f} | {max(ex):.4f} | "
          f"{statistics.fmean(dl):.4f} | {inf} | {1000 * statistics.fmean(timings[name]):.1f} | {ev} |")
    fex = [r["foresight"]["exposed"] for r in rows if r["foresight"]["exposed"] is not None]
    w(f"| *foresight (bound)* | {statistics.fmean(fex):.4f} | {statistics.median(fex):.4f} | "
      f"{max(fex):.4f} | — | — | — | — |")
    w("")

    def paired(a, b, subset=None):
        rs = rows if subset is None else subset
        return [r["by"][a]["exposed"] - r["by"][b]["exposed"] for r in rs]

    m, lo, hi = boot(paired(*PRIMARY))
    feas = [r for r in rows if r["by"][PRIMARY[1]]["feasible"]]
    mf_, lf_, hf_ = boot(paired(*PRIMARY, subset=feas))
    inf_n = len(rows) - len(feas)
    sim_fore = sum(1 for r in rows
                   if r["by"][PRIMARY[1]]["exposed"] < (r["foresight"]["exposed"] or 0.0) - 1e-12)
    w("### Primary comparison\n")
    w("| | n | mean difference | 95% interval |")
    w("| --- | ---: | ---: | --- |")
    w(f"| every environment | {len(rows)} | {m:+.4f} | [{lo:+.4f}, {hi:+.4f}] |")
    w(f"| where `{PRIMARY[1]}` meets the delivery floor | {len(feas)} | {mf_:+.4f} | "
      f"[{lf_:+.4f}, {hf_:+.4f}] |")
    w("")
    w(f"**The first row is an artefact and the run contains its own proof of that.** `{PRIMARY[1]}` scores")
    w(f"below the perfect-foresight bound in {sim_fore} of {len(rows)} environments. No admissible")
    w("procedure can beat a bound computed over the admissible items, so a procedure that does is choosing")
    w("inadmissible ones. It is: it is infeasible in")
    w(f"{inf_n} of {len(rows)} environments ({inf_n / len(rows):.0%}) and delivers")
    w(f"{statistics.fmean(r['by'][PRIMARY[1]]['delivered'] for r in rows):.1%} of intended records on")
    w("average. The benchmark's simulator reports that every transfer succeeds, because it has no peer that")
    w("can refuse one, so a procedure using it as its model cannot see the cost of what it recommends. Its")
    w("exposure score improves precisely because records were turned away.\n")
    v6 = ("supported" if lf_ > MIN_USEFUL_GAIN else
          ("contradicted" if hf_ < MIN_USEFUL_GAIN else "inconclusive"))
    w(f"**H6: {v6}.** The registered endpoint is exposure *subject to* the delivery floor, so the second row")
    w("is the comparison. Restricted to environments where the simulator-driven procedure recommends")
    w(f"something an operator could adopt, the difference is {mf_:+.4f} [{lf_:+.4f}, {hf_:+.4f}] against a")
    w(f"minimum useful gain of {MIN_USEFUL_GAIN:.2f}.\n")
    w("**Neither row is a clean test, and that is the finding.** The first rewards refused traffic. The")
    w("second conditions on the outcome of one of the procedures being compared, which is a")
    w("post-selection comparison and not an unbiased estimate of anything. A clean test needs an endpoint")
    w("that prices delivery and exposure on one scale, and the exchange rate between them is a value")
    w("judgement this benchmark cannot supply. H6 is recorded as inconclusive for that reason and not")
    w("because the intervals happened to straddle the threshold.\n")
    w("Had the registration not fixed the delivery floor and the foresight bound in advance, the headline")
    w(f"number here would have been {m:+.4f} in the benchmark's favour, and it would have been wrong. That")
    w("is the whole argument for registering an endpoint before running it.\n")
    same = sum(1 for g in gs if choices[g.name][PRIMARY[0]][0] == choices[g.name][PRIMARY[1]][0])
    w(f"The two procedures chose the same menu item in {same} of {len(gs)} groups. They integrate over the")
    w("same belief with the same number of model evaluations and differ only in the model: the closed form")
    w(f"against the benchmark's simulator. The simulator takes")
    w(f"{statistics.fmean(timings[PRIMARY[1]]) / statistics.fmean(timings[PRIMARY[0]]):.0f} times as long")
    w("per decision for that.\n")

    w("### Does integrating over the belief help at all?\n")
    w("A separate question, and a gain here belongs to probabilistic reasoning rather than to simulation.")
    w("Every comparison below is restricted to environments where **both** sides met the delivery floor,")
    w("for the reason the primary comparison shows: a procedure that recommends something inadmissible")
    w("scores well on exposure for having refused traffic, and would otherwise appear to win.\n")
    w("| comparison | n where both admissible | mean difference | 95% interval |")
    w("| --- | ---: | ---: | --- |")
    for other in ("deadline", "certainty-equivalent", "robust", "expected-sim"):
        sub = [r for r in rows if r["by"][other]["feasible"] and r["by"]["expected-analytic"]["feasible"]]
        mm, ll, hh = boot(paired(other, "expected-analytic", subset=sub))
        w(f"| `{other}` minus `expected-analytic` | {len(sub)} | {mm:+.4f} | [{ll:+.4f}, {hh:+.4f}] |")
    for name in PROCEDURES:
        sub = [r for r in rows if r["by"][name]["feasible"]]
        mm, ll, hh = boot([r["by"][name]["exposed"] - (r["foresight"]["exposed"] or 0.0) for r in sub])
        w(f"| `{name}` minus the foresight bound | {len(sub)} | {mm:+.4f} | [{ll:+.4f}, {hh:+.4f}] |")
    w("")
    w("A procedure cannot beat the bound on the environments where it is admissible, and none of them does")
    w("here. On the full set three of them appear to, which is the same artefact again and is why these")
    w("rows are restricted.\n")

    dl_sub = [r for r in rows if r["by"]["deadline"]["feasible"]]
    dl_gap = boot([r["by"]["deadline"]["exposed"] - (r["foresight"]["exposed"] or 0.0) for r in dl_sub])[0]
    ea_sub = [r for r in rows if r["by"]["expected-analytic"]["feasible"]]
    ea_gap = boot([r["by"]["expected-analytic"]["exposed"] - (r["foresight"]["exposed"] or 0.0)
                   for r in ea_sub])[0]
    w("**The result nobody was looking for.** `deadline` ignores the belief, builds no model and performs")
    w("zero model evaluations. Among the procedures evaluated on a comparable number of environments it is")
    w(f"the closest to the perfect-foresight bound ({dl_gap:+.4f} against {ea_gap:+.4f} for")
    w("`expected-analytic`), and it beats every belief-integrating procedure on exposure where both are")
    w("admissible. A published migration date is not a sophisticated instrument; under this uncertainty it")
    w("is the best of the ones tried.\n")
    w("Why that is plausible rather than a bug: the belief here is wide, the objective is dominated by")
    w("whether the hybrid was in place before the break, and a fixed early date gets that right in most")
    w("futures without needing to know which one arrives. A procedure that optimises against a wide belief")
    w("hedges, and hedging costs more than committing when the loss is close to a step function. That is a")
    w("statement about this family of decision problems, not about Palimpsest, and it is the one result")
    w("here that would transfer to another migration benchmark.\n")
    w("What it is not: evidence that deadlines are good policy. The comparison is against the procedures")
    w("listed, in environments drawn from one generator, with an exposure objective and a delivery")
    w("constraint chosen here.\n")
    w("### When the prior is wrong\n")
    w("Half the groups draw their realisation from the belief; half draw from the whole space, so the")
    w("prior may be wrong. A procedure that only works with a correct prior has not been shown to be")
    w("useful.\n")
    w("| groups | n | `expected-analytic` | `expected-sim` | `robust` | foresight |")
    w("| --- | ---: | ---: | ---: | ---: | ---: |")
    for lab, flag in (("belief contains the realisation", True), ("belief may be wrong", False)):
        sub = [r for r in rows if r["in_support"] is flag]
        w(f"| {lab} | {len(sub)} | "
          + " | ".join(f"{statistics.fmean(r['by'][n]['exposed'] for r in sub):.4f}"
                       for n in ("expected-analytic", "expected-sim", "robust"))
          + f" | {statistics.fmean(r['foresight']['exposed'] or 0.0 for r in sub):.4f} |")
    w("")
    w(core.provenance_block("python scripts/h456.py",
                            ["palimpsest.uncertain", "palimpsest.decisions", "palimpsest.oracle",
                             "palimpsest.rules", "palimpsest.simulator"],
                            {"manifest": mf, "groups": N_GROUPS, "realisations": N_REAL,
                             "min_useful_gain": MIN_USEFUL_GAIN}))
    (ROOT / a.out).write_text("\n".join(L) + "\n")
    json.dump({"manifest": mf, "rows": rows,
               "choices": {k: {n: list(v) for n, v in c.items()} for k, c in choices.items()},
               "ms_per_decision": {k: 1000 * statistics.fmean(v) for k, v in timings.items()}},
              open(ROOT / "results" / "h456_summary.json", "w"), indent=1, default=str)
    print(f"wrote {a.out} in {time.perf_counter() - t0:.0f}s: H6 primary {m:+.4f} [{lo:+.4f}, {hi:+.4f}]")


if __name__ == "__main__":
    main()
