#!/usr/bin/env python3
"""Draw the four candidate main figures of the paper (SVG). Figures 2-4 read committed results and compute nothing new;
Figure 1 is a constructed six-object example whose counts are computed here from the commit rule.

    python scripts/figures60.py [output-directory]        # default: docs/figures/paper
"""
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "figures" / "paper"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "axes.titlelocation": "left", "svg.hashsalt": "palimpsest-paper", "savefig.bbox": "tight"})
INK, MID, BLUE, ORANGE, GREEN = "#222222", "#6B6B6B", "#0072B2", "#A34700", "#00694E"
LAMBDAS = [.75, 1., 1.5, 2., 4.]
PROFILES = [("host", "Low per-file cost (measured on one machine)"), ("high-latency", "High per-file cost (assumed: 0.2 s per file)")]
XLABEL = "Time for a full renewal pass / time window before the break"


def res(n):
    return json.loads((ROOT / "results" / f"{n}.json").read_text())


def finish(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.svg", metadata={"Date": None})
    plt.close(fig)


def usable(units, break_time):
    """Objects whose unit has finished processing strictly before the break."""
    t, n = 0, 0
    for u in units:
        t += sum(u)
        if t < break_time:
            n += len(u)
    return n


def fig1():
    z = 5.2
    rows = [("One commitment per object", [[3], [1], [1], [1], [1], [1]], [[1], [1], [1], [1], [1], [3]]),
            ("Commitments fixed by the data\n(for example, one per project)", [[3], [1, 1, 1], [1, 1]], [[1, 1], [1, 1, 1], [3]]),
            ("Batches of two objects,\nformed in processing order", [[3, 1], [1, 1], [1, 1]], [[1, 1], [1, 1], [1, 3]]),
            ("One commitment for the\nwhole archive", [[3, 1, 1, 1, 1, 1]], [[1, 1, 1, 1, 1, 3]])]
    fig, axes = plt.subplots(4, 2, figsize=(7.2, 4.6))
    fig.subplots_adjust(left=.29, right=.99, hspace=.55, wspace=.12, top=.9, bottom=.15)
    for r, (label, *orders) in enumerate(rows):
        for c, units in enumerate(orders):
            ax = axes[r, c]
            ax.set(xlim=(-.1, 8.1), ylim=(-.15, 1.75))
            ax.axis("off")
            t = 0
            for u in units:
                end = t + sum(u)
                ok = end < z
                for p in u:
                    ax.add_patch(Rectangle((t + .04, 0), p - .08, .8, facecolor=BLUE if ok else "white", edgecolor=INK, lw=.7,
                                           hatch=None if ok else "///"))
                    t += p
                ax.plot([t, t], [-.12, .95], color=INK, lw=1.8)
            ax.plot([z, z], [-.15, 1.15], color=ORANGE, lw=1.2, ls="--")
            ax.text(0, 1.1, f"{usable(units, z)} of 6 usable", va="bottom")
            if r == 0:
                ax.text(z, 1.15, "break", color=ORANGE, ha="center", va="bottom", fontsize=7)
    for r, (label, *_) in enumerate(rows):
        b = axes[r, 0].get_position()
        fig.text(.005, b.y0 + b.height * .25, label, ha="left", va="center")
    for c, head in enumerate(["Expensive object first", "Expensive object last"]):
        fig.text(axes[0, c].get_position().x0, .965, head, ha="left")
    fig.text(.005, .015, "Constructed example, not data. Six objects, processed one at a time; five take 1 time unit and one takes 3. Box width is processing time.\n"
             "A thick bar ends a commitment unit: its objects become usable only when the whole unit is done. Filled: usable before the break (t = 5.2). Hatched: not usable.\n"
             "In the second row the commitment units themselves are reordered; their membership does not change.", fontsize=6.5, color=MID, va="bottom")
    finish(fig, "fig1_commitment_structures")


def fig2():
    d = res("pal49")
    g4 = {(c["profile"], c["lambda"]): c["gain_points"] for c in res("pal42")["cells"] if c["structure"] == "G4"}
    series = [("One per object; smallest first", "G1", d["per_object_and_batch"], BLUE, "o", "-", -.025),
              ("Batches of 1,000; smallest first", "G3:1000", d["per_object_and_batch"], GREEN, "s", "--", 0),
              ("One per project; shortest time per file first", "G2", d["fixed_units"], ORANGE, "^", "-.", .025)]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), sharey=True)
    fig.subplots_adjust(bottom=.43, wspace=.08, top=.9)
    for ax, (prof, title) in zip(axes, PROFILES):
        for label, s, rows, color, mk, ls, off in series:
            sel = {c["lambda"]: c for c in rows if c["profile"] == prof and c["structure"] == s}
            x = np.array(LAMBDAS) * np.exp(off)
            g = [sel[l]["gain_points"] for l in LAMBDAS]
            m = np.array([v["mean"] for v in g])
            ax.errorbar(x, m, yerr=[m - [v["p025"] for v in g], np.array([v["p975"] for v in g]) - m], color=color, marker=mk,
                        ms=3.5, ls=ls, lw=1, capsize=2, elinewidth=.8, label=label)
        ax.plot(LAMBDAS, [g4[prof, l] for l in LAMBDAS], color=INK, marker="x", ms=4, ls=":", lw=1, label="One for the whole archive; any order")
        ax.set_xscale("log")
        ax.set_xticks(LAMBDAS, [f"{l:g}" for l in LAMBDAS])
        ax.minorticks_off()
        ax.set_title(title)
        ax.axhline(0, color=MID, lw=.5, zorder=0)
    axes[0].set_ylabel("Gain over size-independent orders\n(percentage points of files usable)")
    fig.text(.55, .335, XLABEL, ha="center")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(.08, .315), ncol=2, fontsize=6.5)
    fig.text(.08, .005, "Semi-synthetic: sizes of 41,000 PyPI files (1,445 projects) observed; processing costs and break times modelled; no retention limit.\n"
             "Baseline: mean over 2,000 random orders that ignore size (for per-project commitments, 2,000 random orders of the projects). Markers: mean gain.\n"
             "Bars: 2.5% to 97.5% range over those orders for this one sample; this is not a confidence interval. Bars smaller than the marker are hidden.\n"
             "Ties: the whole-archive line is exactly zero for every order. Markers are offset slightly along the horizontal axis to stay visible.", fontsize=6.2, color=MID, va="bottom")
    finish(fig, "fig2_ordering_benefit")


def fig3():
    rows = res("pal49")["interventions"]
    acts = [("smallest-first", "Reorder: smallest file first", BLUE, "o", "-"), ("bandwidth x2", "Double the bandwidth", ORANGE, "^", "-."),
            ("start 25% of W earlier", "Start earlier by 25% of the window", GREEN, "s", "--"), ("overhead x1/2", "Halve the per-file cost", INK, "D", ":")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5), sharey=True)
    fig.subplots_adjust(bottom=.43, wspace=.08, top=.9)
    for ax, (prof, title) in zip(axes, PROFILES):
        sel = {c["lambda"]: c for c in rows if c["profile"] == prof and c["structure"] == "G1"}
        for key, label, color, mk, ls in acts:
            g = [sel[l]["gain_points"][key] for l in LAMBDAS]
            m = np.array([v["mean"] for v in g])
            ax.errorbar(LAMBDAS, m, yerr=[m - [v["p025"] for v in g], np.array([v["p975"] for v in g]) - m], color=color, marker=mk,
                        ms=3.5, ls=ls, lw=1, capsize=2, elinewidth=.8, label=label)
        ax.set_xscale("log")
        ax.set_xticks(LAMBDAS, [f"{l:g}" for l in LAMBDAS])
        ax.minorticks_off()
        ax.set_title(title)
        ax.axhline(0, color=MID, lw=.5, zorder=0)
    axes[0].set_ylabel("Gain from one action\n(percentage points of files usable)")
    fig.text(.55, .325, XLABEL, ha="center")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(.08, .305), ncol=2, fontsize=6.5)
    fig.text(.08, .005, "Semi-synthetic: sizes of 41,000 PyPI files observed; processing costs and break times modelled; one commitment per file; no retention limit.\n"
             "Each action alone, relative to no action, on the same 2,000 random size-independent orders. Markers: mean; bars: 2.5% to 97.5% range over orders\n"
             "(not a confidence interval). Where lines coincide, two actions have the same modelled effect. Earlier start assumes that every file already exists then.\n"
             "The actions do not cost the same and no cost model is applied.", fontsize=6.2, color=MID, va="bottom")
    finish(fig, "fig3_interventions")


def fig4():
    cell = next(c for c in res("pal43")["cells"] if c["lambda"] == 2.)
    pol = [("smallest-first", "Smallest file first"), ("largest-first", "Largest file first"),
           ("project-shortest-total-first", "Project with shortest total time first"), ("project-fewest-files-first", "Project with fewest files first"),
           ("latest-expiration-first", "Size-independent order, draw A"), ("random", "Size-independent order, draw B")]
    obj = [("U1 records", "Files usable"), ("U2 bytes", "Bytes usable"), ("U3 complete projects", "Projects fully usable")]
    v = 100 * np.array([[cell["utility"][p][o] for o, _ in obj] for p, _ in pol])
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    fig.subplots_adjust(left=.4, right=.99, top=.88, bottom=.28)
    ax.imshow(v, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    best = v.argmax(axis=0)
    for i in range(v.shape[0]):
        for j in range(v.shape[1]):
            ax.text(j, i, f"{v[i, j]:.1f}%" + ("  best" if best[j] == i else ""), ha="center", va="center", fontsize=7.5,
                    color="white" if v[i, j] > 55 else INK, fontweight="bold" if best[j] == i else None)
    ax.set_xticks(range(3), [o for _, o in obj])
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(pol)), [p for _, p in pol])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.text(.01, .015, "Semi-synthetic: sizes of 41,000 PyPI files in 1,445 projects observed; processing costs and break times modelled. One commitment per file, low per-file cost,\n"
             "full renewal pass takes twice the window, no retention limit. Cells: share of each quantity usable before the break, averaged over the modelled break times.\n"
             "Best: highest value in the column among the six orders shown, not an optimum. Draws A and B are one random order each; see the audit over 2,000 orders.\n"
             "No uncertainty interval is shown: each cell is one order on one sample.", fontsize=6.2, color=MID, va="bottom")
    finish(fig, "fig4_objectives")


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4):
        f()
