#!/usr/bin/env python3
"""Draw the seven Directive 5.3 figures (SVG) from the committed results. Nothing is computed here.

    python scripts/figures53.py [output-directory]        # default: docs/figures/d53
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
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "figures" / "d53"
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 7.5,
                     "ytick.labelsize": 7.5, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "axes.titlelocation": "left", "svg.hashsalt": "palimpsest-d53", "savefig.bbox": "tight"})
INK, MID, BLUE, ORANGE = "#222222", "#6B6B6B", "#0072B2", "#A34700"
SEMI = "Semi-synthetic: file sizes observed (PyPI sample, 41,000 files); costs, break times and policies modelled."


def res(n):
    return json.loads((ROOT / "results" / f"{n}.json").read_text())


def finish(fig, name, note):
    fig.text(.0, -.02 if name == "fig1_commitment" else -.13, note, fontsize=7, color=MID, ha="left", va="top")
    fig.savefig(OUT / f"{name}.svg", metadata={"Date": None})
    plt.close(fig)


def heat(ax, z, xt, yt, fmt="{:.0f}"):
    ax.imshow(z, cmap="Blues", vmin=0, vmax=100, aspect="auto", origin="lower")
    for i in range(z.shape[0]):
        for j in range(z.shape[1]):
            ax.text(j, i, fmt.format(z[i, j] + 0.), ha="center", va="center", fontsize=7, color="white" if z[i, j] > 55 else INK)
    ax.set_xticks(range(len(xt)), xt)
    ax.set_yticks(range(len(yt)), yt)


def fig1():
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.axis("off")
    rows = [("G1  one unit per object", [1] * 8), ("G2  units fixed by the data", [3, 2, 3]),
            ("G3  batches of B objects", [4, 4]), ("G4  one unit for the archive", [8])]
    zx = 5.0
    for r, (label, units) in enumerate(rows):
        y, x, done = 3 - r, 0., 0
        ax.text(-.2, y + .25, label, ha="right", va="center")
        for u in units:
            ok = x + u < zx
            for k in range(u):
                ax.add_patch(Rectangle((x + k + .04, y), .92, .5, facecolor=BLUE if ok else "white", edgecolor=INK, lw=.7,
                                       hatch=None if ok else "///"))
            x += u
            ax.plot([x, x], [y - .08, y + .58], color=INK, lw=1.8)
            done += u if ok else 0
        ax.text(8.25, y + .25, f"{done} of 8 protected", va="center", fontsize=8)
    ax.plot([zx, zx], [-.25, 3.75], color=ORANGE, lw=1.2, ls="--")
    ax.text(zx, 3.86, "hash function breaks", color=ORANGE, ha="center", fontsize=8)
    ax.annotate("", (8, -.42), (0, -.42), arrowprops={"arrowstyle": "->", "color": INK, "lw": .8})
    ax.text(4, -.72, "time: each cell is one object being re-hashed; a thick bar is a new timestamp", ha="center", fontsize=8)
    ax.set_xlim(-4.6, 10.6)
    ax.set_ylim(-1, 4.1)
    ax.set_title("The same processing protects different numbers of objects, depending on when evidence is committed")
    finish(fig, "fig1_commitment", "Schematic, no data. Filled: new evidence exists before the break. Hatched: it does not, even if the object was already re-hashed.")


def fig2():
    g = [x for x in res("pal45")["grid"] if x["structure"] == "G1" and x["objective"] == "U1"]
    phis, lams = sorted({x["phi"] for x in g}), sorted({x["lambda"] for x in g})
    z = np.array([[next(x["gain_points"]["reorder"] for x in g if x["phi"] == p and x["lambda"] == l) for l in lams] for p in phis])
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    heat(ax, z, [f"{l:g}" for l in lams], [f"{p:g}" for p in phis])
    ax.set_xlabel("full-pass time / usable window  (λ)")
    ax.set_ylabel("size-dependent share of cost  (φ)")
    ax.set_title("Smallest-first gains nothing when the pass fits easily\nor cost does not depend on size")
    finish(fig, "fig2_lambda_phi", "Cell values: percentage points of objects protected, smallest-first minus a size-free order.\nG1 (per-object commitment) only. " + SEMI.replace("; costs", ";\ncosts"))


def fig3():
    cells = res("pal41")["cells"]
    arms = [("smallest-first", "smallest-first", BLUE, "o", "-"), ("start 25% of W earlier", "start 25% of W earlier", ORANGE, "s", "--"),
            ("bandwidth x2", "bandwidth ×2", INK, "^", "-."), ("overhead x1/2", "fixed overhead ×½", MID, "D", ":")]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7), sharey=True)
    for ax, p in zip(axes, ("host", "remote", "high-latency")):
        c = [x for x in cells if x["profile"] == p]
        xs = range(len(c))
        for key, label, col, m, ls in arms:
            ax.plot(xs, [x["gain_points"][key] for x in c], color=col, marker=m, ls=ls, ms=4, lw=1.2, label=label)
        ax.set_xticks(list(xs), [f"{x['lambda']:g}" for x in c])
        ax.set_title(f"{p}, φ = {c[0]['phi']:.2f}")
        ax.set_xlabel("λ")
    axes[0].set_ylabel("gain over size-free order (points)")
    axes[0].set_ylim(-3, 72)
    fig.legend(*axes[0].get_legend_handles_labels(), ncol=4, loc="lower center", bbox_to_anchor=(.5, .97))
    fig.suptitle("Which intervention gains most changes with the cost profile", x=.01, ha="left", y=1.13, fontsize=9)
    finish(fig, "fig3_interventions", "G1, static backlog, no costs attached to the interventions. Profiles: host measured on one VM; remote and high-latency assumed.\n" + SEMI)


def fig4():
    c = next(x for x in res("pal43")["cells"] if x["lambda"] == 2)
    names = list(c["utility"])
    keys = [("U1 records", "files protected"), ("U2 bytes", "bytes protected"), ("U3 complete projects", "projects fully protected")]
    fig, axes = plt.subplots(1, 3, figsize=(5.6, 2.6), sharey=True)
    y = np.arange(len(names))[::-1]
    for ax, (k, t) in zip(axes, keys):
        v = [100 * c["utility"][n][k] for n in names]
        best = int(np.argmax(v))
        ax.hlines(y, 0, v, color="#C8C8C8", lw=.8)
        ax.scatter(v, y, s=22, color=[ORANGE if i == best else MID for i in range(len(v))],
                   marker="o", zorder=3)
        ax.scatter([v[best]], [y[best]], s=90, facecolor="none", edgecolor=ORANGE, zorder=3)
        ax.set_xlim(-5, 110)
        ax.set_title(t)
        ax.set_xlabel("% before break")
    axes[0].set_yticks(y, names)
    fig.suptitle("Files, bytes and complete projects each have a different best order (λ = 2)", x=-.2, ha="left", y=1.04, fontsize=9)
    finish(fig, "fig4_objectives", "Ring: best of the six orders for that objective. G1, host cost profile, retention not binding.\n" + SEMI.replace("; costs", ";\ncosts"))


def fig5():
    cells = res("pal42")["cells"]
    lam = [.75, 1., 1.5, 2., 4.]
    series = [("G1", "G1 per object", BLUE, "o", "-"), ("G3:1000", "G3 batches of 1,000", "#4F8FB8", "s", "--"),
              ("G3:10000", "G3 batches of 10,000", MID, "^", "-."), ("G4", "G4 whole archive", ORANGE, "D", ":")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for ax, p in zip(axes, ("host", "high-latency")):
        for key, label, col, m, ls in series:
            ax.plot(range(5), [next(x["gain_points"] for x in cells if x["profile"] == p and x["lambda"] == l and x["structure"] == key) for l in lam],
                    color=col, marker=m, ls=ls, ms=4, lw=1.2, label=label)
        g2 = [next(x["u1"] for x in cells if x["profile"] == p and x["lambda"] == l and x["structure"] == "G2") for l in lam]
        ax.plot(range(5), [100 * (d["between time-per-file, within random"] - d["between random, within random"]) for d in g2],
                color=INK, marker="v", ls=(0, (5, 1)), ms=4, lw=1.2, label="G2 projects, units reordered")
        ax.set_xticks(range(5), [f"{l:g}" for l in lam])
        ax.set_xlabel("λ")
        ax.set_title(p)
    axes[0].set_ylabel("gain from size-aware order (points)")
    fig.legend(*axes[0].get_legend_handles_labels(), ncol=3, loc="lower center", bbox_to_anchor=(.5, .97))
    fig.suptitle("With one timestamp over the whole archive, the gain from reordering is zero", x=.01, ha="left", y=1.2, fontsize=9)
    finish(fig, "fig5_evidence_units", "No commit latency, no retention expiry. G2 is compared with a random order of the same units.\n" + SEMI)


def fig6():
    p45, p44 = res("pal45")["retention_sensitivity"], res("pal44")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"wspace": 1.0})
    styles = {"A": ("independent", BLUE, "o", "-"), "B": ("larger kept longer", ORANGE, "s", "--"), "C": ("smaller kept longer", INK, "^", "-."), "E": ("same for all", MID, "D", ":")}
    for k, (label, col, m, ls) in styles.items():
        r = [x for x in p45 if x["retention"] == k]
        v = [x["reorder_gain_points"] for x in r]
        a.plot(range(3), [x["mean"] for x in v], color=col, marker=m, ls=ls, ms=4, lw=1.2, label=label)
    a.set_xticks(range(3), ["1", "2", "4"])
    a.set_xlabel("λ")
    a.set_ylabel("smallest-first gain (points)")
    a.set_ylim(-3, 122)
    a.set_yticks([0, 25, 50, 75, 100])
    a.legend(ncol=2, loc="upper left", fontsize=7, handlelength=2, columnspacing=.8)
    a.set_title("Simulated retention moves the gain")
    rows = [("file bootstrap", p44["file_bootstrap"]["gain_points"]), ("project bootstrap", p44["project_cluster_bootstrap"]["gain_points"])]
    pts = [("largest project removed", p44["largest_projects_removed"]["1"]), ("10 largest removed", p44["largest_projects_removed"]["10"]),
           ("capped at 99th pct", p44["size_cap"]["0.99"]), ("lognormal sizes", p44["synthetic_tails"]["lognormal, matched log moments"]),
           ("Pareto α = 1.1", p44["synthetic_tails"]["Pareto alpha 1.1, matched median"]), ("Pareto α = 1.5", p44["synthetic_tails"]["Pareto alpha 1.5, matched median"])]
    labels = [r[0] for r in rows] + [q[0] for q in pts]
    y = np.arange(len(labels))[::-1]
    for i, (_, q) in enumerate(rows):
        b.plot([q["p025"], q["p975"]], [y[i]] * 2, color=BLUE, lw=1.4)
        b.scatter([q["median"]], [y[i]], color=BLUE, s=18, zorder=3)
    for i, (name, q) in enumerate(pts, start=2):
        synth = "sizes" in name or "Pareto" in name
        b.scatter([q["gain_points"]], [y[i]], s=22, zorder=3, facecolor="white" if synth else BLUE, edgecolor=BLUE)
    b.axvline(p44["base"]["gain_points"], color=MID, lw=.7, ls=":")
    b.set_yticks(y, labels)
    b.set_xlim(0, 60)
    b.set_xlabel("gain at λ = 2 (points)")
    b.set_title("Sample and tail choices, λ = 2")
    finish(fig, "fig6_sensitivity", "G1, host cost profile. Left: retention periods are simulated, 20 resamples of 5,000 files. Right: bars are 95% bootstrap ranges (500 draws),\nfilled points use observed sizes, open points fully synthetic sizes, dotted line the unmodified sample.")


def fig7():
    ex = res("pal39")["exogenous"]
    wins = ["1h", "1d", "7d", "30d", "90d", "365d"]
    ns = [41000., 1e6, 1e7, 1e8, 1e9]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9), sharey=True, gridspec_kw={"wspace": .08})
    for ax, p in zip(axes, ("host", "remote", "high-latency")):
        z = np.array([[next(x["gain_points"] for x in ex if x["profile"] == p and x["objects"] == n and x["window"] == w) for w in wins] for n in ns])
        heat(ax, z, wins, ["41k (observed)", "1M", "10M", "100M", "1B"])
        ax.set_title(p)
        ax.set_xlabel("usable window")
    axes[0].set_ylabel("objects in the archive")
    fig.suptitle("Even with per-object commitment, ordering gains little unless the archive is large or the window short", x=-.04, ha="left", y=1.04, fontsize=9)
    finish(fig, "fig7_applicability", "Cell values: points gained by smallest-first, G1, physical seconds, no renormalisation. Rows above 41k are extrapolated by resampling the observed sizes.\nUnder G4 (one timestamp over the whole archive) every cell would be 0. No operating archive was measured.")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (fig1, fig2, fig3, fig4, fig5, fig6, fig7):
        f()
    print(sorted(p.name for p in OUT.glob("*.svg")))
