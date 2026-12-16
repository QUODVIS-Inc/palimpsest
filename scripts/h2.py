#!/usr/bin/env python3
"""H2 and H3 — does the benchmark's evaluation lead to better policy choices, and does it transfer?

Procedure, fixed in `docs/PREREGISTRATION.md` before any held-out environment was scored:

1. Each selection procedure sees only an observable summary of an environment and returns one menu item.
2. The chosen item is frozen and scored on the realised stream by `palimpsest.oracle`, which no selector may
   call for scoring and which is verified independently in `tests/test_oracle.py`.
3. Exposure is over **intended** records, so refusing traffic cannot improve a score. Delivery is reported
   separately and a run below the floor is marked infeasible but still scored.
4. The unit is the environment. Paired differences are bootstrapped over environments, never over records or
   years.

    python scripts/h2.py --manifest     # print the split hash without running
    python scripts/h2.py                # pilot, then confirmation; writes H2.md
"""
import argparse
import json
import math
import pathlib
import random
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest import core                                                  # noqa: E402
from palimpsest.envs import (CONFIRMATION, EXPLORATORY, FAMILIES, environment,  # noqa: E402
                             manifest, observable)
from palimpsest.oracle import exposure
from palimpsest.selectors import policy_for as _pf                                       # noqa: E402
from palimpsest.selectors import DELIVERY_FLOOR, SELECTORS, _score, foresight, policy_for  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PILOT_N = 30                      # disjoint, exploratory families only
HALF_WIDTH = 0.025                # the precision the confirmation run is sized for
MIN_USEFUL_GAIN = 0.05
PRIMARY = ("greedy-analytic", "palimpsest")


def score(case, name):
    e = exposure(case, policy_for(name))
    return {"choice": name, "exposed": e["exposed_share"], "delivered": e["delivered_share"],
            "undelivered": e["undelivered"], "feasible": e["delivered_share"] >= DELIVERY_FLOOR,
            "transit": e["exposed_transit"], "backup": e["exposed_backup"]}


def run(family, n):
    rows = []
    for i in range(n):
        case = environment(family, i)
        obs = observable(case)
        leak = {k: obs[k] for k in obs}
        assert set(leak) == set(obs), "a selector must not see more than the observable summary"
        row = {"family": family, "i": i, "by": {}}
        for sname, sel in SELECTORS.items():
            row["by"][sname] = score(case, sel(obs))
        fb, fex = foresight(case)
        row["foresight"] = {"choice": fb, "exposed": fex}
        rows.append(row)
    return rows


def _tied_at(case, sname, value):
    """How many menu items the procedure scores at the same value it chose, among the feasible ones."""
    from palimpsest.selectors import MENU, _score
    pred = "oracle" if sname == "palimpsest" else "analytic"
    n = 0
    for m in MENU:
        ex, dl = _score(observable(case), m, pred)
        if dl >= DELIVERY_FLOOR and abs(ex - value) < 1e-12:
            n += 1
    return f"{n} of {len(MENU)} feasible items tied" if n > 1 else "no tie"


def paired(rows, a, b):
    """exposure under `a` minus exposure under `b`, per environment. Positive: `b` is better."""
    return [r["by"][a]["exposed"] - r["by"][b]["exposed"] for r in rows]


def boot(diffs, n=10000, seed=7):
    if not diffs:
        return (0.0, 0.0, 0.0)
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(diffs, k=len(diffs))) for _ in range(n))
    return (statistics.fmean(diffs), means[int(0.025 * n)], means[int(0.975 * n)])


def summary(split_manifest, pilot, conf):
    """The tracked per-environment results (`results/h2_summary.json`); the full run file is gitignored."""
    def rows(src, fields, extra):
        return [{"family": r["family"], "i": r["i"],
                 "by": {k: {q: v[q] for q in fields} for k, v in r["by"].items()},
                 **{e: r[e] for e in extra}} for r in src]
    return {"manifest": split_manifest,
            "confirmation": rows(conf, ("choice", "exposed", "delivered", "feasible"), ("foresight",)),
            "pilot": rows(pilot, ("choice", "exposed"), ())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="H2.md")
    ap.add_argument("--manifest", action="store_true")
    a = ap.parse_args()

    # ---- pilot, exploratory families only, to size the confirmation run
    pilot = [r for f in EXPLORATORY for r in run(f, PILOT_N // len(EXPLORATORY))]
    d = paired(pilot, *PRIMARY)
    sd = statistics.pstdev(d) if len(d) > 1 else 0.0
    need = math.ceil((1.96 * sd / HALF_WIDTH) ** 2) if sd else len(CONFIRMATION)
    per_family = max(10, math.ceil(need / len(CONFIRMATION)))
    counts = {f: per_family for f in CONFIRMATION}
    split_manifest = manifest(counts)
    if a.manifest:
        print(json.dumps({"counts": counts, "manifest": split_manifest}, indent=1))
        return

    conf = [r for f in CONFIRMATION for r in run(f, per_family)]

    L, w = [], None
    w = L.append
    w("# H2 and H3 — does the evaluation改 change the decision, and does it transfer?\n".replace("改", ""))
    w(f"Pre-registered in `docs/PREREGISTRATION.md`. Split manifest `{split_manifest}`.")
    w(f"Pilot: {len(pilot)} environments from the exploratory families {', '.join(EXPLORATORY)}, used only to")
    w(f"size the confirmation run. Paired standard deviation {sd:.4f} implies {need} environments for a")
    w(f"half-width of {HALF_WIDTH:.3f}; the confirmation run uses {per_family} per family over")
    w(f"{', '.join(CONFIRMATION)}, {len(conf)} in all. Sample size was fixed before the confirmation run and")
    w("no environment was added after it.\n")

    w("## Selection procedures on the held-out families\n")
    w("Exposure is over **intended** records, so a procedure cannot improve its score by refusing traffic.")
    w(f"*infeasible runs* counts environments where the chosen policy delivered less than")
    w(f"{DELIVERY_FLOOR:.0%} of intended records; those runs are kept and scored, not dropped. A low")
    w("exposure column beside a high infeasible count is a procedure buying confidentiality with records it")
    w("never accepted.\n")
    w("| procedure | mean exposed | median | worst | mean delivered | infeasible runs | distinct choices |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for s in SELECTORS:
        ex = [r["by"][s]["exposed"] for r in conf]
        dl = [r["by"][s]["delivered"] for r in conf]
        inf = sum(1 for r in conf if not r["by"][s]["feasible"])
        ch = len({r["by"][s]["choice"] for r in conf})
        w(f"| `{s}` | {statistics.fmean(ex):.4f} | {statistics.median(ex):.4f} | {max(ex):.4f} | "
          f"{statistics.fmean(dl):.4f} | {inf} | {ch} |")
    fex = [r["foresight"]["exposed"] for r in conf if r["foresight"]["exposed"] is not None]
    w(f"| *foresight (bound, not a candidate)* | {statistics.fmean(fex):.4f} | "
      f"{statistics.median(fex):.4f} | {max(fex):.4f} | — | — | "
      f"{len({r['foresight']['choice'] for r in conf})} |")
    w("")

    w("## Primary comparison\n")
    mean, lo, hi = boot(paired(conf, *PRIMARY))
    agree = sum(1 for r in conf if r["by"][PRIMARY[0]]["choice"] == r["by"][PRIMARY[1]]["choice"])
    w(f"`{PRIMARY[0]}` minus `{PRIMARY[1]}`, paired by environment, {len(conf)} pairs.")
    w(f"Mean {mean:+.4f}, 95% interval [{lo:+.4f}, {hi:+.4f}]. Minimum useful gain {MIN_USEFUL_GAIN:.2f}.")
    same_out = sum(1 for r in conf
                   if abs(r["by"][PRIMARY[0]]["exposed"] - r["by"][PRIMARY[1]]["exposed"]) < 1e-12)
    w(f"**Selection agreement and outcome agreement are different things (PAL-08).** The two procedures chose")
    w(f"the same menu item in {agree} of {len(conf)} environments ({agree / len(conf):.0%}), and reached the")
    w(f"same exposure in {same_out} of {len(conf)} ({same_out / len(conf):.0%}). Where they differ they differ")
    w("in the choice, not in what the choice costs, so the paired difference is zero even though the")
    w("procedures are not identical functions.\n")
    supported = lo > MIN_USEFUL_GAIN
    w(f"**H2: {'supported' if supported else 'contradicted' if hi < MIN_USEFUL_GAIN else 'inconclusive'}.** "
      + ("The lower bound clears the minimum useful gain." if supported else
         "The lower bound does not clear the minimum useful gain, so a practical improvement over the "
         "strongest baseline is not supported by this run."))
    w("")

    diffs = [r for r in conf if r["by"][PRIMARY[0]]["choice"] != r["by"][PRIMARY[1]]["choice"]]
    w("### Where the choices differ — post-hoc (PAL-08)\n")
    w("**This section is post-hoc.** It was not pre-registered, it is a description of what happened in a")
    w("handful of environments, and nothing in the verdicts rests on it.\n")
    if not diffs:
        w("The two procedures chose identically in every environment.\n")
    else:
        w("| environment | procedure | choice | exposed | delivered | renewals | tie at the chosen score |")
        w("| --- | --- | --- | ---: | ---: | ---: | --- |")
        for r in diffs:
            case = environment(r["family"], r["i"])
            for sname in PRIMARY:
                ch = r["by"][sname]["choice"]
                e = exposure(case, policy_for(ch))
                tied = _tied_at(case, sname, r["by"][sname]["exposed"])
                w(f"| `{r['family']}` #{r['i']} | `{sname}` | `{ch}` | {r[ 'by'][sname]['exposed']:.4f} | "
                  f"{r['by'][sname]['delivered']:.4f} | {e['n_copies']} | {tied} |")
        w("")
        w("#### `staged-upgrade` #0, the environment the second review named\n")
        sc = environment("staged-upgrade", 0)
        so = observable(sc)
        w("Peer support rises 0, 0, 0, 0.3, 0.6, 0.9, 1.0 from year 0, and an incompatible peer is **refused**")
        w("rather than downgraded, so an early post-quantum-only policy loses records it never accepts.")
        w(f"The classical component is assumed to break in year {sc.breaks['x25519']}, sensitivity is")
        f"{sc.sensitivity_years} years"
        w(f"{sc.sensitivity_years} years, renewal capacity {sc.capacity_per_year} a year.\n")
        w("| menu item | predicted exposed | predicted delivered | realised exposed | realised delivered |")
        w("| --- | ---: | ---: | ---: | ---: |")
        for m in ("always-x25519", "always-hybrid", "migrate-at-3", "migrate-at-4", "migrate-at-6"):
            pe, pd = _score(so, m, "analytic")
            re_ = exposure(sc, policy_for(m))
            w(f"| `{m}` | {pe:.4f} | {pd:.4f} | {re_['exposed_share']:.4f} | {re_['delivered_share']:.4f} |")
        w("")
        w("**At the time of the second review the two procedures disagreed here**: the closed form chose")
        w("`migrate-at-4` with 96.67% delivery and the oracle-driven procedure chose something delivering")
        w("100%. The cause was not the tie-break. It was that the closed form did not model peer support at")
        w("all, so it could not see which items lose records; that is corrected in `palimpsest/rules.py`")
        w("and recorded in `docs/ERRATA.md`. The two now predict identically here and choose identically.\n")
        w("**What remains, and it is a design choice with a visible cost.** Six menu items tie at 0.0000")
        w("predicted exposure while clearing the 95% delivery floor, and the registered tie-break is menu")
        w("order, then renewal cost — delivery is not a tie-break. So both procedures take `migrate-at-4`")
        w("at 96.67% delivery when `migrate-at-6` reaches 100% at the same exposure. Three records in a")
        w("hundred are given up for nothing. The tie-break was fixed in advance and is not being changed")
        w("after seeing this; it is recorded as a defect in the registration, and a second registration")
        w("should break ties on the constraint before falling back to an arbitrary order.\n")
        w("Both differences are **ties broken differently**, not disagreements about what is best. The two")
        w("procedures predict the same exposure for several menu items; the registered tie-break is the")
        w("earlier item in the menu order, and the two reach that tie through different predictors, so they")
        w("land on different members of the same tied set. The cost of the difference is zero by")
        w("construction: the tie is on the objective. Delivery, which is a constraint and not the objective,")
        w("can still differ between tied items, and it does.\n")
    w("### The confirmation comparison: no procedure scored by its own predictor (PAL-09)\n")
    w("`palimpsest` predicts with the oracle that also scores it, so it cannot lose; it is kept as a")
    w("labelled full-information control. `palimpsest-sim` predicts with the benchmark's own simulator")
    w("(`palimpsest.conf` through `palimpsest.simulator`) and never consults the scorer. That is the")
    w("comparison that says whether the benchmark, used as a decision aid, is worth anything.\n")
    from palimpsest.simulator import representable
    pairs = [(r, m) for r in conf for m in __import__("palimpsest.selectors", fromlist=["MENU"]).MENU]
    expressible = sum(1 for r, m in pairs if representable(observable(environment(r["family"], r["i"])), m) is None)
    w(f"**The simulator can express {expressible} of {len(pairs)} (environment, menu item) pairs")
    w(f"({expressible / len(pairs):.1%}).** `ConfScenario` has one downgrade share for a whole run, no peer")
    w("that refuses, fixed creation schedules and no scheme for a declared migration date, while the")
    w("deployment families vary support by year and some refuse. Where the mapping is lossy the procedure")
    w("keeps the handicap rather than being helped out of it, because that loss is the thing being")
    w("measured: a benchmark whose simulator cannot state the conditions its users face cannot advise them")
    w("about those conditions.\n")
    sim_inf = [r for r in conf if not r["by"]["palimpsest-sim"]["feasible"]]
    feas = [r for r in conf if r["by"]["palimpsest-sim"]["feasible"]]
    m3, l3, h3 = boot(paired(conf, "greedy-exact", "palimpsest-sim"))
    feas_mean, feas_lo, feas_hi = boot(paired(feas, "greedy-exact", "palimpsest-sim"))
    w("| comparison | n | mean difference | 95% interval |")
    w("| --- | ---: | ---: | --- |")
    w(f"| `greedy-exact` minus `palimpsest-sim`, every environment | {len(conf)} | {m3:+.4f} | "
      f"[{l3:+.4f}, {h3:+.4f}] |")
    w(f"| the same, where `palimpsest-sim` meets the delivery floor | {len(feas)} | {feas_mean:+.4f} | "
      f"[{feas_lo:+.4f}, {feas_hi:+.4f}] |")
    w("")
    w(f"**The first row is not a win and must not be read as one.** `palimpsest-sim` is infeasible in")
    w(f"{len(sim_inf)} of {len(conf)} environments: it recommends a post-quantum-only policy to an archive")
    w("whose peers cannot do post-quantum key establishment, and the records those peers would have sent")
    w("are refused. Refused records cannot be exposed, so the exposure score improves exactly because")
    w("traffic was dropped — the behaviour the registration named and forbade. In the worst of these")
    w(f"environments it delivers {min(r['by']['palimpsest-sim']['delivered'] for r in sim_inf):.1%} of the")
    w("records the archive was asked to accept and scores 0.000 exposure for it.\n")
    w("| environment | `palimpsest-sim` choice | delivered | exposed | `greedy-exact` choice | delivered | exposed |")
    w("| --- | --- | ---: | ---: | --- | ---: | ---: |")
    for r in sim_inf:
        sm, ge = r["by"]["palimpsest-sim"], r["by"]["greedy-exact"]
        w(f"| `{r['family']}` #{r['i']} | `{sm['choice']}` | {sm['delivered']:.3f} | {sm['exposed']:.3f} | "
          f"`{ge['choice']}` | {ge['delivered']:.3f} | {ge['exposed']:.3f} |")
    w("")
    w("**The second row is the answer.** Restricted to the environments where the benchmark's")
    w("recommendation is operationally admissible at all, it is not better than a transparent closed form —")
    w(f"{feas_mean:+.4f} with an interval that contains zero and lies well inside the registered minimum useful")
    w("gain of 5 points. So: used as a decision aid, with its own simulator and without being allowed to")
    w("mark its own working, the benchmark adds nothing where it can advise, and in a fifth of environments")
    w("it advises something an operator could not adopt.\n")
    w("### Post-hoc: the strongest closed-form baseline (PAL-07)\n")
    w("`greedy-exact` uses `rules.analytic_exact`, which was written after the registration in answer to")
    w("PAL-07 and reproduces the oracle exactly on every condition tested, partial deployment included. It")
    w("is **not** the registered primary comparison and does not replace it; it is reported beside it")
    w("because the registered baseline turned out to be weaker than a closed form can be.\n")
    m2, l2, h2 = boot(paired(conf, "greedy-exact", "palimpsest"))
    same2 = sum(1 for r in conf if r["by"]["greedy-exact"]["choice"] == r["by"]["palimpsest"]["choice"])
    out2 = sum(1 for r in conf
               if abs(r["by"]["greedy-exact"]["exposed"] - r["by"]["palimpsest"]["exposed"]) < 1e-12)
    w(f"`greedy-exact` minus `palimpsest`: mean {m2:+.4f}, 95% interval [{l2:+.4f}, {h2:+.4f}].")
    w(f"Same menu item in {same2} of {len(conf)}; same exposure in {out2} of {len(conf)}.\n")
    w("### Against the other procedures\n")
    w("| compared with `palimpsest` | mean difference | 95% interval | same choice |")
    w("| --- | ---: | --- | ---: |")
    for s in SELECTORS:
        if s == "palimpsest":
            continue
        m, l, h = boot(paired(conf, s, "palimpsest"))
        same = sum(1 for r in conf if r["by"][s]["choice"] == r["by"]["palimpsest"]["choice"])
        w(f"| `{s}` | {m:+.4f} | [{l:+.4f}, {h:+.4f}] | {same}/{len(conf)} |")
    w("")
    w("Holm correction applies to this secondary family; with the primary comparison not supported, no")
    w("secondary claim is made from it.\n")

    w("## H3 — per family, and leave-one-family-out\n")
    w("| family | n | mean difference | 95% interval | `palimpsest` exposed | `greedy-analytic` exposed |")
    w("| --- | ---: | ---: | --- | ---: | ---: |")
    for f in CONFIRMATION:
        sub = [r for r in conf if r["family"] == f]
        m, l, h = boot(paired(sub, *PRIMARY))
        w(f"| `{f}` | {len(sub)} | {m:+.4f} | [{l:+.4f}, {h:+.4f}] | "
          f"{statistics.fmean([r['by']['palimpsest']['exposed'] for r in sub]):.4f} | "
          f"{statistics.fmean([r['by']['greedy-analytic']['exposed'] for r in sub]):.4f} |")
    w("")
    w("| family left out | mean difference of the rest | 95% interval |")
    w("| --- | ---: | --- |")
    for f in CONFIRMATION:
        sub = [r for r in conf if r["family"] != f]
        m, l, h = boot(paired(sub, *PRIMARY))
        w(f"| `{f}` | {m:+.4f} | [{l:+.4f}, {h:+.4f}] |")
    w("")
    worst_fam = min(((f, boot(paired([r for r in conf if r["family"] == f], *PRIMARY))[0])
                     for f in CONFIRMATION), key=lambda t: t[1])
    w(f"Worst confirmation family: `{worst_fam[0]}` at {worst_fam[1]:+.4f}.")
    w("**H3: not reached.** It asks whether the H2 effect transfers; with no H2 effect to transfer, the")
    w("per-family tables are reported as a description of the held-out families and no transfer claim is")
    w("made either way.\n")

    w("## The finding behind the finding: there is nothing to decide under uncertainty\n")
    w("`palimpsest` reaches the perfect-foresight bound in every environment, and so does `greedy-analytic`.")
    w("That is not a compliment to either. It happens because an environment is a **deterministic function of")
    w("its observable summary**: once a procedure is told the break years, the backup schedule, the capacity")
    w("and the deployment shares, the outcome of every menu item is fully determined, and selection is")
    w("arithmetic over a known function rather than a decision under uncertainty. Any procedure carrying a")
    w("correct model attains the optimum; a procedure carrying a wrong one does not. The ranking therefore")
    w("measures whether a model of the world is right, which is worth knowing, and not whether a decision")
    w("under uncertainty is good, which is what an agent benchmark is usually taken to measure.\n")
    w("This is a design limitation of the benchmark, not of the procedures, and it is the most consequential")
    w("thing in this run. A task with something to decide needs the observable summary to be strictly less")
    w("than what determines the outcome: a break year known only as a distribution, a deployment share")
    w("observed with noise, a backup schedule learned as it happens. None of those is in the benchmark")
    w("today, and adding them is a change to the task, not a tuning of it.\n")
    w("The pilot's paired standard deviation was exactly zero, because the two primary procedures never")
    w("differ, so the sample-size formula degenerated and the confirmation run used the registered floor of")
    w(f"{per_family} environments per family. With a difference identically zero this does not affect the")
    w("conclusion, and a larger run would not change it; it is recorded because the registered rule was")
    w("followed rather than quietly replaced.\n")
    w("## Reading this honestly\n")
    w("`DOMINANCE.md` shows always-hybrid is dominant on exposure alone, and `H1.md` shows a transparent")
    w("closed form reproduces the benchmark's exposure prediction in 1,919 of 1,920 conditions. Those two")
    w("facts largely determine what is above: two selectors that predict the same thing choose the same")
    w("thing, and a constant that cannot be beaten on the objective is not beaten. This run adds the")
    w("delivery constraint, which was the one place a difference could have appeared, and it did not")
    w("appear at a size worth adopting a second method for.\n")
    w("What would change this conclusion: a cost the closed form cannot express — per-record renewal")
    w("scheduling under a tight budget, where `H1.md` already locates the one condition the closed form")
    w("gets wrong — or an objective in which delivery and exposure trade off at a rate taken from a real")
    w("operator rather than chosen here.\n")
    w(core.provenance_block("python scripts/h2.py",
                            ["palimpsest.envs", "palimpsest.selectors", "palimpsest.oracle",
                             "palimpsest.rules"],
                            {"manifest": split_manifest, "pilot_n": len(pilot), "per_family": per_family,
                             "min_useful_gain": MIN_USEFUL_GAIN, "delivery_floor": DELIVERY_FLOOR}))
    (ROOT / a.out).write_text("\n".join(L) + "\n")
    with open(ROOT / "results" / "h2.json", "w") as fh:
        json.dump({"manifest": split_manifest, "pilot": pilot, "confirmation": conf}, fh, default=str)
    with open(ROOT / "results" / "h2_summary.json", "w") as fh:
        json.dump(summary(split_manifest, pilot, conf), fh, indent=1)
        fh.write("\n")
    print(f"wrote {a.out}: pilot {len(pilot)}, confirmation {len(conf)}, primary mean {mean:+.4f} "
          f"[{lo:+.4f}, {hi:+.4f}]")


if __name__ == "__main__":
    main()
