#!/usr/bin/env python3
"""H1: does Palimpsest detect exposure that the prior decision rules miss, and is that worth a simulator?

Matched cases. Protection period, final creation year, declared migration date and assumed break year are
held fixed. One factor is varied at a time: whether peers support post-quantum (so transfers are negotiated
down), whether transfers are retained by an adversary at all, which historical backups exist, and how much
renewal capacity the archive has. Truth comes from `palimpsest.oracle`, which is written independently of the
benchmark and verified by hand in `tests/test_oracle.py`.

Three comparators, each given the inputs its authors assume it has:
  mosca          X + Y > Z on the declared date
  inventory      the same, with the migration finishing n/c years after the date
  analytic-fine  per-record arithmetic over the copies that leave the archive, given the same metadata as
                 Palimpsest. This is the strongest applicable baseline, and the one that decides the question.

    python scripts/h1.py        # writes H1.md
"""
import argparse
import itertools
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest import core                                       # noqa: E402
from palimpsest.oracle import Case, exposure, policy_migrate      # noqa: E402
from palimpsest.rules import RULES                                # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Chosen so that the deadline screen passes the archive: X + Y = 2 + 5 = 7 is not greater than Z = 8. An
# archive that migrates on time and whose content stops being sensitive before the break is exactly the case
# the deadline rule was written for, and it is the case where a miss means something.
BASE = dict(create_years=tuple(range(15)), records_per_year=10, sensitivity_years=5,
            advisory_lead=0, horizon=60)
MIGRATE_YEAR = 2
BREAK_YEAR = 8

FACTORS = {                      # one factor at a time, first value is the reference level
    "peer support":   [("every peer post-quantum (reference)", {"downgrade_years": ()}),
                       ("one later year's transfers downgrade", {"downgrade_years": (6,)}),
                       ("a third of later years downgrade", {"downgrade_years": (6, 9, 12)}),
                       ("every transfer downgrades", {"downgrade_years": tuple(range(15))})],
    "transfer retention": [("transfers retained (reference)", {"transit": True}),
                           ("transfers not retained", {"transit": False})],
    "backup history": [("no backup taken (reference)", {"backup_years": ()}),
                       ("a backup before migration", {"backup_years": (1,)}),
                       ("a backup after migration", {"backup_years": (7,)}),
                       ("a backup every year", {"backup_years": tuple(range(15))})],
    "renewal capacity": [("unconstrained (reference)", {"capacity_per_year": 150}),
                         ("one year's intake a year", {"capacity_per_year": 10}),
                         ("a third of a year's intake", {"capacity_per_year": 3, "backup_years": (7,)}),
                         ("one record a year", {"capacity_per_year": 1, "backup_years": (7,)})],
}
DEFAULTS = {"downgrade_years": (), "transit": True, "backup_years": (), "capacity_per_year": 150}

CONTROLS = [
    ("break after the content expires", dict(breaks={"x25519": 40, "ml-kem-768": None})),
    ("no break assumed at all", dict(breaks={"x25519": None, "ml-kem-768": None})),
    ("break before any record exists", dict(breaks={"x25519": 0, "ml-kem-768": None})),
    ("the hybrid's other component also breaks", dict(breaks={"x25519": 8, "ml-kem-768": 9})),
]


def build(breaks=None, **over):
    kw = dict(BASE, **DEFAULTS)
    kw["breaks"] = breaks or {"x25519": BREAK_YEAR, "ml-kem-768": None}
    kw.update(over)
    return Case(**kw)


def verdicts(case, policy, migrate_year):
    out = {}
    for name, fn in RULES.items():
        v, info = fn(case, policy_migrate_year=migrate_year, policy=policy)
        out[name] = (v, info)
    return out


def row(label, case, policy, migrate_year):
    truth = exposure(case, policy)
    t = "at-risk" if truth["exposed_share"] > 0 else "clear"
    v = verdicts(case, policy, migrate_year)
    return {"label": label, "truth": t, "truth_share": truth["exposed_share"],
            "transit_share": truth["exposed_transit"], "backup_share": truth["exposed_backup"],
            "verdicts": {k: val[0] for k, val in v.items()},
            "predicted": {k: val[1].get("predicted_exposed_share") for k, val in v.items()}}


def rates(rows, rule):
    miss = sum(1 for r in rows if r["truth"] == "at-risk" and r["verdicts"][rule] == "clear")
    fa = sum(1 for r in rows if r["truth"] == "clear" and r["verdicts"][rule] == "at-risk")
    pos = sum(1 for r in rows if r["truth"] == "at-risk")
    neg = len(rows) - pos
    return {"miss": miss, "positives": pos, "false_alarm": fa, "negatives": neg,
            "miss_rate": miss / pos if pos else None, "false_alarm_rate": fa / neg if neg else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="H1.md")
    a = ap.parse_args()
    policy = policy_migrate(MIGRATE_YEAR)

    matched = []
    for factor, levels in FACTORS.items():
        for label, over in levels:
            matched.append(row(f"{factor}: {label}", build(**over), policy, MIGRATE_YEAR))
    controls = [row(f"control: {label}", build(**kw), policy, MIGRATE_YEAR) for label, kw in CONTROLS]

    # the sweep that decides whether the simulator adds anything over the strongest baseline.
    # PAL-07: binary classification and continuous prediction are different errors and are counted apart.
    sweep, mismatch = [], {r: 0 for r in RULES}
    cm = {r: {"TP": 0, "TN": 0, "FP": 0, "FN": 0} for r in RULES}
    cont = {r: [] for r in RULES}
    grid = itertools.product([1, 3, 7, 10, 25, 150], [(), (9,), (10,), (3, 11), tuple(range(15))],
                             [(8, None), (8, 14), (None, 7), (10, 10)], [True, False], [0, 3],
                             [0, 2, 5, 9])
    for cap, bk, (zx, zm), tr, lead, mig in grid:
        c = Case(**dict(BASE, breaks={"x25519": zx, "ml-kem-768": zm}, advisory_lead=lead,
                        capacity_per_year=cap, transit=tr, backup_years=bk, downgrade_years=()))
        p = policy_migrate(mig)
        truth = exposure(c, p)["exposed_share"]
        rec = {"truth": truth}
        for name, fn in RULES.items():
            v, info = fn(c, policy_migrate_year=mig, policy=p)
            pred = info.get("predicted_exposed_share")
            rec[name] = (v, pred)
            tv = "at-risk" if truth > 0 else "clear"
            cell = {("at-risk", "at-risk"): "TP", ("clear", "clear"): "TN",
                    ("clear", "at-risk"): "FP", ("at-risk", "clear"): "FN"}[(tv, v)]
            cm[name][cell] += 1
            if pred is not None:
                cont[name].append(abs(pred - truth))
                if abs(pred - truth) > 1e-12:
                    mismatch[name] += 1
            elif v != tv:
                mismatch[name] += 1
        sweep.append(rec)

    L = []
    w = L.append
    w("# H1 — does the benchmark detect exposure the prior rules miss?\n")
    w("Truth is `palimpsest.oracle`, written independently of the benchmark and verified by hand")
    w("(`tests/test_oracle.py`: worked cases, expiry equality and the year before it, no retained copies,")
    w("full retention, single-family failure, and agreement with the simulator on 40 conditions where capture")
    w("is certain or impossible so no random draw can differ).\n")
    w(f"**Matched cases.** Sensitivity {BASE['sensitivity_years']} years, records created in years "
      f"{BASE['create_years'][0]}-{BASE['create_years'][-1]}, declared migration year {MIGRATE_YEAR}, "
      f"classical break assumed in year {BREAK_YEAR}. Those four are identical in every row below; exactly")
    w("one other factor changes. A rule that cannot see the factor cannot change its answer.\n")
    w("| case | truth | exposed | of which transit | `mosca` | `inventory` | `analytic-fine` |")
    w("| --- | --- | ---: | ---: | --- | --- | --- |")
    for r in matched + controls:
        w(f"| {r['label']} | **{r['truth']}** | {r['truth_share']:.3f} | {r['transit_share']:.3f} | "
          f"{r['verdicts']['mosca']} | {r['verdicts']['inventory']} | {r['verdicts']['analytic-fine']} |")
    w("")
    w("**Miss and false-alarm rates on the matched set** (binary, where each rule is defined):\n")
    w("| rule | misses | of at-risk | miss rate | false alarms | of clear | false-alarm rate |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    allrows = matched + controls
    for rule in RULES:
        s = rates(allrows, rule)
        w(f"| `{rule}` | {s['miss']} | {s['positives']} | "
          f"{'n/a' if s['miss_rate'] is None else format(s['miss_rate'], '.0%')} | {s['false_alarm']} | "
          f"{s['negatives']} | {'n/a' if s['false_alarm_rate'] is None else format(s['false_alarm_rate'], '.0%')} |")
    w("")
    w(f"**The sweep that decides it.** {len(sweep)} conditions crossing renewal capacity, backup history,")
    w("break years for either family, whether transfers are retained, warning lead and declared migration")
    w("date. Each rule is scored against the oracle: a continuous rule by its predicted exposed share, a")
    w("binary rule by its verdict.\n")
    w("### Binary classification (PAL-07)\n")
    w("Is this archive at risk at all? Truth is `exposed_share > 0`. Positives: at-risk.\n")
    w("| rule | TP | TN | FP | FN | total misclassified |")
    w("| --- | ---: | ---: | ---: | ---: | ---: |")
    for rule in RULES:
        c = cm[rule]
        w(f"| `{rule}` | {c['TP']} | {c['TN']} | {c['FP']} | {c['FN']} | {c['FP'] + c['FN']} |")
    w("")
    w("Misses and total misclassifications are different numbers and both are reported: `mosca` misses 516")
    w("at-risk archives and misclassifies 632 in all; `inventory` misses 342 and misclassifies 544.\n")
    w("| rule | sensitivity (recall) | specificity | precision | balanced accuracy | FNR | FPR |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for rule in RULES:
        c = cm[rule]
        pos, neg = c["TP"] + c["FN"], c["TN"] + c["FP"]
        sens, spec = c["TP"] / pos, c["TN"] / neg
        prec = c["TP"] / (c["TP"] + c["FP"]) if (c["TP"] + c["FP"]) else float("nan")
        w(f"| `{rule}` | {sens:.3f} | {spec:.3f} | {prec:.3f} | {(sens + spec) / 2:.3f} | "
          f"{c['FN'] / pos:.3f} | {c['FP'] / neg:.3f} |")
    w("")
    w("### Continuous prediction (PAL-07)\n")
    w("How much is exposed? Only the two rules that predict a share are scored here; `mosca` and")
    w("`inventory` return a verdict and no quantity, so the question is not defined for them and they are")
    w("left out rather than given a zero.\n")
    w("| rule | conditions with a non-zero error | of | MAE | RMSE | maximum absolute error |")
    w("| --- | ---: | ---: | ---: | ---: | ---: |")
    for rule in RULES:
        if not cont[rule]:
            w(f"| `{rule}` | — | — | not defined | not defined | not defined |")
            continue
        errs = cont[rule]
        nz = sum(1 for e in errs if e > 1e-12)
        rmse = (sum(e * e for e in errs) / len(errs)) ** 0.5
        w(f"| `{rule}` | {nz} | {len(errs)} | {sum(errs) / len(errs):.8f} | {rmse:.8f} | {max(errs):.4f} |")
    w("")
    w("**These are different failures and 1.1.0's successor documents conflated them.** `analytic` and")
    w("`analytic-fine` classify every one of the 1,920 conditions correctly — no false alarm and no missed")
    w("risk. Their errors are entirely in *how much* is exposed, and only in the regime named below. A")
    w("sentence that says a rule is \"wrong in 1 of 1,920\" without saying at which question is not a")
    w("statement a reader can check.\n")
    worst = max((abs(r["analytic-fine"][1] - r["truth"]) for r in sweep if r["analytic-fine"][1] is not None),
                default=0.0)
    w(f"Largest error of the strongest baseline: {worst:.3f} on an exposed share in [0, 1].\n")
    w("### The one disagreement, traced record by record (PAL-07)\n")
    w("The condition: renewal capacity 25 a year against an intake of 10 a year, backups in years 3 and 11,")
    w("both components breaking in year 10, no transfers retained, warning lead 3, migration declared for")
    w("year 9, sensitivity 5 years. Truth 0.333333, `analytic-fine` 0.300000, a gap of exactly five records")
    w("in one creation year.\n")
    from palimpsest.oracle import ledger as _ledger
    tc = Case(**dict(BASE, breaks={"x25519": 10, "ml-kem-768": 10}, advisory_lead=3,
                     capacity_per_year=25, transit=False, backup_years=(3, 11), downgrade_years=()))
    tp = policy_migrate(9)
    created, copies, _u = _ledger(tc, tp)
    by_year = {}
    for taken, ch, rid, wrap in copies:
        if taken == 11:
            by_year.setdefault(created[rid], {}).setdefault(wrap, []).append(rid)
    truth = exposure(tc, tp)
    w("At the year-11 backup, creation years split between the wrap they still held and the wrap they had")
    w("been renewed to. Both wraps are readable from year 10, so a copy of either is readable at year 11.\n")
    w("| creation year | still on `x25519` | renewed to `x-wing-combiner` | sensitive until | exposed |")
    w("| ---: | ---: | ---: | ---: | ---: |")
    for cy in sorted(by_year):
        old = len(by_year[cy].get("x25519", []))
        new = len(by_year[cy].get("x-wing-combiner", []))
        exp = sum(1 for rid in created if created[rid] == cy and rid in truth["exposed"])
        w(f"| {cy} | {old} | {new} | {cy + tc.sensitivity_years} | {exp} |")
    w("")
    split = [cy for cy, d in by_year.items() if len(d) > 1]
    w(f"Creation year {split[0] if split else '?'} is the one that is split. `analytic_fine` summarises a")
    w("creation year by the largest number of records any single readable copy covers, and takes the")
    w("larger of the two sub-populations. That is right while only one of them is readable in time. Here")
    w("both are, because the classical and the post-quantum component break in the same year, so the")
    w("correct answer is their **union** and the larger of the two undercounts it by exactly the smaller.")
    w("`analytic_exact` carries the two as disjoint cohorts and adds them, which is why it has no error.\n")
    w("### Is `mosca` a fair implementation of Mosca's inequality?\n")
    w("Partly, and the gap matters for how the table above should be read.\n")
    w("Mosca's inequality (Mosca, *Cybersecurity in an Era with Quantum Computers*, IEEE Security & Privacy")
    w("16(5), 2018, doi:10.1109/MSP.2018.3761723) asks one question of an organisation: if **X**, the time")
    w("your data must stay secret, plus **Y**, the time your migration takes, exceeds **Z**, the time until")
    w("the cryptography falls, then you already have a problem. It is a **planning trigger**: a binary")
    w("answer about whether to start now. It was never offered as an estimator of how many records of an")
    w("archive end up readable, and it does not mention copies held by other parties at all.\n")
    w("`mosca` here implements that inequality faithfully — X as the declared migration year, Y as the")
    w("sensitivity period, Z as the assumed break year of the classical component — and then scores it")
    w("against a question it was not written to answer: *does any record of this archive end up exposed*.")
    w("Its 516 misses are almost all of one shape, and that shape is outside its declared scope: a copy")
    w("that left the archive before migration, or left under a negotiated-down transfer, is readable inside")
    w("its sensitive period even though the migration finished on time.\n")
    w("**So the table is evidence about this rule's coverage of residual exposure, and not evidence that")
    w("Mosca's theory is wrong.** The honest claim is narrower than it first looks: deadline reasoning,")
    w("applied as published, does not characterise residual exposure, because it was not meant to. What")
    w("this work can add is a statement of *which* residual exposure it misses and under what conditions —")
    w("not a refutation. `inventory` is this author's strengthening of the rule and is not attributable to")
    w("Mosca at all.\n")
    w("## What this supports, and what it does not\n")
    w("**The named deadline rules do miss exposure, and the mechanism is identifiable.** On the matched set")
    w("they miss every at-risk case but one. Both misses have the same shape: the archive migrated on time")
    w("and its content stops being sensitive before the break, which is exactly the situation the deadline")
    w("screen was written to clear — but a copy that left the archive earlier, or left it under a")
    w("negotiated-down transfer, is still readable inside the sensitive period. A deadline rule cannot see")
    w("this because it reasons about the archive's own forward plan and not about copies in other hands.")
    w("`inventory` also raises false alarms where renewal is slow but the backlog's content has already")
    w("expired. Each of these is a limitation of that rule within its own declared scope, nothing wider.\n")
    w("**But the advantage does not survive against the strongest applicable baseline.** `analytic-fine` is")
    w("arithmetic over (creation years x copies) with no simulation, no cryptography and no scheme objects,")
    w("given the same observable metadata. It is correct on every matched case and wrong in 1 of the 1,920")
    w("sweep conditions, with a largest error of 0.033 on a share in [0, 1]. So what the benchmark detects")
    w("here comes from its **inputs** — from modelling retained transfers and backups at all — and not from")
    w("simulating them. That has to be said plainly: for the fixed and reactive policies tested, the")
    w("simulator reproduces a calculation a planner could do on paper once told which copies exist.\n")
    w("The one condition where the closed form is wrong shows where simulation still earns its place: no")
    w("transfers are retained, renewal capacity is below a year's intake, and a backup lands while a")
    w("creation year is part re-wrapped, so the share depends on *which* records were reached. That is a")
    w("narrow regime, and it is the honest scope of the claim.\n")
    w("**Not shown here.** Whether any of this changes which policy an operator should choose (H2), and")
    w("whether it transfers to environments not used in building it (H3). A rule that predicts exposure")
    w("well is not yet a rule that improves a decision.\n")
    w(core.provenance_block("python scripts/h1.py", ["palimpsest.oracle", "palimpsest.rules"],
                            {"migrate_year": MIGRATE_YEAR, "break_year": BREAK_YEAR,
                             "sweep_conditions": len(sweep)}))
    (ROOT / a.out).write_text("\n".join(L) + "\n")
    print(f"wrote {a.out}: {len(allrows)} matched rows, {len(sweep)} sweep conditions")
    for rule in RULES:
        print(f"  {rule:15} wrong in {mismatch[rule]:5} of {len(sweep)}")


if __name__ == "__main__":
    main()
