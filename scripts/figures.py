#!/usr/bin/env python3
"""Figures for PR 3. Deterministic, from the stored results, no network, no style sheet.

    python scripts/figures.py        # writes figures/*.svg
"""
import json
import pathlib
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                      # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from palimpsest.oracle import Case, exposure, policy_migrate          # noqa: E402
from palimpsest.rules import RULES                                    # noqa: E402
from palimpsest.selectors import DELIVERY_FLOOR                       # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
INK, MISS, FA, OK = "#1b1b1b", "#b4432c", "#c79a2e", "#3f6f52"
plt.rcParams.update({"font.size": 9, "svg.fonttype": "none", "figure.dpi": 110})


def _h1_rows():
    sys.path.insert(0, str(ROOT / "scripts"))
    import h1                                                          # noqa: E402
    policy = policy_migrate(h1.MIGRATE_YEAR)
    rows = []
    for factor, levels in h1.FACTORS.items():
        for label, over in levels:
            rows.append(h1.row(f"{factor}: {label}", h1.build(**over), policy, h1.MIGRATE_YEAR))
    for label, kw in h1.CONTROLS:
        rows.append(h1.row(f"control: {label}", h1.build(**kw), policy, h1.MIGRATE_YEAR))
    return rows


def matched_figure():
    rows = _h1_rows()
    rules = ["mosca", "inventory", "analytic-fine"]
    fig, ax = plt.subplots(figsize=(7.2, 0.33 * len(rows) + 1.3))
    for j, r in enumerate(rows):
        y = len(rows) - j - 1
        for i, rule in enumerate(rules):
            v, t = r["verdicts"][rule], r["truth"]
            if v == t:
                c, m = OK, "correct"
            elif t == "at-risk":
                c, m = MISS, "missed"
            else:
                c, m = FA, "false alarm"
            ax.add_patch(plt.Rectangle((i, y), 0.92, 0.86, facecolor=c, edgecolor="none"))
        ax.text(-0.15, y + 0.43, r["label"], ha="right", va="center", color=INK)
        ax.text(len(rules) + 0.15, y + 0.43, f"{r['truth_share']:.3f}", ha="left", va="center", color=INK)
    ax.set_xlim(-3.6, len(rules) + 0.9)
    ax.set_ylim(-0.4, len(rows) + 0.6)
    for i, rule in enumerate(rules):
        ax.text(i + 0.46, len(rows) + 0.1, rule, ha="center", va="bottom", color=INK, fontweight="bold")
    ax.text(len(rules) + 0.15, len(rows) + 0.1, "true exposed", ha="left", va="bottom", color=INK)
    ax.axis("off")
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c) for c in (OK, MISS, FA)]
    ax.legend(handles, ["correct", "missed a real risk", "false alarm"], loc="lower left",
              bbox_to_anchor=(0.0, -0.13), ncol=3, frameon=False)
    ax.set_title("H1 — matched cases: one factor changes, the deadline rules cannot see it",
                 loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(OUT / "h1_matched.svg")
    plt.close(fig)


def benefit_cost_figure():
    d = json.loads((ROOT / "results" / "h2.json").read_text())
    conf = d["confirmation"]
    names = list(conf[0]["by"])
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    for n in names:
        ex = statistics.fmean(r["by"][n]["exposed"] for r in conf)
        dl = statistics.fmean(r["by"][n]["delivered"] for r in conf)
        prim = n in ("palimpsest", "greedy-analytic")
        ax.scatter([dl], [ex], s=70 if prim else 42, color=OK if prim else INK,
                   zorder=3, edgecolor="white", linewidth=0.8)
        ax.annotate(n, (dl, ex), textcoords="offset points", xytext=(7, -3), color=INK)
    ax.axvline(DELIVERY_FLOOR, color=MISS, linestyle="--", linewidth=1)
    ax.text(DELIVERY_FLOOR - 0.005, 0.02, "delivery floor", rotation=90, ha="right", color=MISS)
    ax.set_xlabel("records delivered (share of intended)")
    ax.set_ylabel("records exposed (share of intended)")
    ax.set_title("H2 — what each procedure buys, and with what", loc="left", color=INK)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "h2_benefit_cost.svg")
    plt.close(fig)


def heldout_figure():
    d = json.loads((ROOT / "results" / "h2.json").read_text())
    conf = d["confirmation"]
    fams = sorted({r["family"] for r in conf})
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    for k, f in enumerate(fams):
        sub = [r for r in conf if r["family"] == f]
        diffs = [r["by"]["greedy-analytic"]["exposed"] - r["by"]["palimpsest"]["exposed"] for r in sub]
        ax.scatter(diffs, [k] * len(diffs), color=INK, alpha=0.55, s=26, zorder=3)
        ax.scatter([statistics.fmean(diffs)], [k], color=OK, s=80, zorder=4, marker="D",
                   edgecolor="white", linewidth=0.8)
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.axvline(0.05, color=MISS, linestyle="--", linewidth=1)
    ax.text(0.0505, len(fams) - 0.4, "minimum useful gain", color=MISS, va="top")
    ax.set_yticks(range(len(fams)), fams)
    ax.set_xlim(-0.01, 0.07)
    ax.set_xlabel("exposure under the strongest baseline minus under Palimpsest (positive favours Palimpsest)")
    ax.set_title("H3 — held-out families: every paired difference is zero", loc="left", color=INK)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "h3_heldout.svg")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    matched_figure()
    benefit_cost_figure()
    heldout_figure()
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))
