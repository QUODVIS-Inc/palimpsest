"""Stress-test sets for the confidentiality track (0.7.0): no author prior on when anything breaks.

Earlier sets drew the break year of each KEM from the maintainer's own probabilities. These sets do what three
established evaluations do instead:

* **Severity sweep, as ImageNet-C** (Hendrycks and Dietterich 2019) evaluates every corruption at every
  severity: every break year Z on a fixed grid is run, for every break family, warning lead, re-wrap capacity and
  adversary. Results are curves over Z and grid averages; the grid is a test design, not a probability.
* **Named supervisory scenarios, as the Federal Reserve's stress tests** publish baseline and severely adverse
  scenarios that "are not forecasts": four fixed, named scenarios on which every entry is reported.
* **Mosca's inequality** (X + Y > Z: shelf life plus migration time against time to a quantum computer) is the
  question being simulated. The headline number, *safe from*, is the earliest break year from which a scheme
  exposes nothing in any condition of the grid; tests/test_mosca.py checks the simulator against the closed form.

One external prior is offered, never the maintainer's: for the quantum-computer family only, a Weibull
distribution of the arrival time fitted by Shaw (2026, arXiv 2610.09029) to the Global Risk Institute's Quantum
Threat Timeline Report 2025 (26 experts: 28-49% within 10 years, 51-70% within 15), optimistic and pessimistic
ends. No published survey exists for a cryptanalytic break of ML-KEM, so that family is never weighted.

Year 0 is 2026. The policy date is NIST IR 8547 (final, October 2026): quantum-vulnerable key establishment is
deprecated after 2030, so policy-following entries move new records from 2031 (year 5).

    python -m palimpsest.stress [--pack all] [--schemes all] [--jobs 2]   # writes results/stress_<pack>.json, STRESS.md
"""
import argparse
import json
import math
import multiprocessing as mp
import os
from collections import defaultdict

from . import __version__, core
from .core import factor_importance
from .conf import CONF_SCHEMES, HALF_LIVES, MLKEM, X25519, X_GRID, ConfScenario, run_one
from .packs import PACKS

STRESS_VERSION = "1"
YEAR0 = 2026
Z_GRID = tuple(range(2, 31, 2))              # break year (years after 2026): 2028 ... 2056
LEADS = (5, 0, -3)                           # warned 5 years ahead, at the break, 3 years late
CAPACITIES = (10, 100)                       # re-wrap operations per year (the archive holds 150 records)
FAMILIES = ("crqc", "pq-flaw", "both")       # X25519 breaks; ML-KEM-768 breaks; both break in the same year
ADVERSARIES = ("standard", "strong", "adaptive", "downgrade")
ADVERSARY_NOTES = {
    "standard": "records the pack's share of transfers; copies the archive at evenly spaced years (the pack's number of copies)",
    "strong": "records every transfer; copies the archive every year",
    "adaptive": "records the pack's share of transfers; the same number of copies as standard, timed with insider "
                "knowledge of the archive (the years with the most records protected by a single algorithm)",
    "downgrade": "as standard, and 25% of transfers fall back to X25519 because the peer does not support the "
                 "post-quantum KEM (the stored copy is unaffected)",
}
DOWNGRADE_SHARE = 0.25
CAPTURE_WINDOW = 30                          # the adversary copies data in years 0-29; agents decide in years 0-29
POLICY_YEAR = 5                              # NIST IR 8547: deprecated after 2030 -> new records move in 2031

# Shaw (2026), fitted to GRI QTTR 2025 (survey year 2025): F(t) = 1 - exp(-(t/alpha)^beta), t in years after 2025
GRI_WEIBULL = {"optimistic": (13.18, 1.433), "pessimistic": (17.90, 1.912)}
GRI_SOURCE = ("Weibull fit by A. Shaw, 'Cost of Delay for Post-Quantum Migration', arXiv 2610.09029 (2026), to the "
              "Global Risk Institute / evolutionQ Quantum Threat Timeline Report 2025 (26 experts)")


def _breaks(family, z):
    return {"crqc": {X25519: z, MLKEM: None}, "pq-flaw": {X25519: None, MLKEM: z},
            "both": {X25519: z, MLKEM: z}}[family]


def _backups(pack, adversary):
    if adversary == "strong":
        return tuple(range(1, 30))
    k = PACKS[pack].backup_thefts
    return tuple(round(30 * (i + 1) / (k + 1)) for i in range(k))      # evenly spread: 2 -> (10, 20)


def grid(pack):
    out = []
    for fam in FAMILIES:
        for z in Z_GRID:
            for lead in LEADS:
                for cap in CAPACITIES:
                    for adv in ADVERSARIES:
                        out.append(ConfScenario(
                            f"s-{pack}-{fam}-z{z:02d}-l{lead:+d}-c{cap}-{adv}", pack, _breaks(fam, z),
                            advisory_lead=lead, migrate_year=POLICY_YEAR, capacity_per_year=cap,
                            backup_years=() if adv == "adaptive" else _backups(pack, adv), seed=1000 + z,
                            transit_capture=1.0 if adv == "strong" else None,
                            adaptive_backups=PACKS[pack].backup_thefts if adv == "adaptive" else 0,
                            downgrade_share=DOWNGRADE_SHARE if adv == "downgrade" else 0.0))
    return out


def supervisory(pack):
    """Fixed named scenarios. Not forecasts. Break years are anchored to published numbers where any exist."""
    b = _backups(pack, "standard")
    S = lambda name, breaks, lead, **kw: ConfScenario(f"sup-{name}", pack, breaks, advisory_lead=lead,
                                                      migrate_year=POLICY_YEAR, capacity_per_year=100,
                                                      backup_years=kw.pop("backups", b), seed=7, **kw)
    return [
        S("baseline", {X25519: 15, MLKEM: None}, 3),          # 2041: median of the pessimistic GRI fit (~14.8 y after 2025)
        S("adverse", {X25519: 10, MLKEM: None}, 0),           # 2036: median of the optimistic GRI fit (~10.2 y after 2025)
        S("severely-adverse", {X25519: 6, MLKEM: 14}, -2,     # 2032 with late notice, then an ML-KEM flaw in 2040
          backups=_backups(pack, "strong"), transit_capture=1.0),
        S("exploratory-pq-flaw", {X25519: None, MLKEM: 9}, 0),  # 2035: ML-KEM-768 flaw, no quantum computer
        S("fallback", {X25519: 10, MLKEM: None}, 0, downgrade_share=DOWNGRADE_SHARE),   # adverse + 25% downgraded
    ]


SUPERVISORY_NOTES = {
    "sup-baseline": "Quantum computer in 2041 (median of the pessimistic GRI fit), announced 3 years ahead.",
    "sup-adverse": "Quantum computer in 2036 (median of the optimistic GRI fit), announced when it happens.",
    "sup-severely-adverse": "Quantum computer in 2032, learned 2 years late; ML-KEM-768 broken in 2040; the adversary records every transfer and copies the archive every year.",
    "sup-exploratory-pq-flaw": "No quantum computer; a cryptanalytic flaw breaks ML-KEM-768 in 2035, announced when it happens.",
    "sup-fallback": "As adverse (quantum computer in 2036), and 25% of transfers fall back to X25519 because peers lack post-quantum support.",
}
SUP_KEYS = ("sup-baseline", "sup-adverse", "sup-severely-adverse", "sup-exploratory-pq-flaw", "sup-fallback")
FACTORS = ("family", "z", "lead", "capacity", "adversary")


def gri_weights(which):
    """Probability that the quantum computer arrives in each grid bin [z-1, z+1) (years after 2026); the rest of the
    mass (after 2057) is 'not within the horizon'."""
    a, b = GRI_WEIBULL[which]
    F = lambda year_after_2026: 1 - math.exp(-(max(0.0, year_after_2026 + 1) / a) ** b)   # +1: survey in 2025
    w = {z: F(z + 1) - F(z - 1) for z in Z_GRID}
    w[Z_GRID[0]] += F(Z_GRID[0] - 1)                     # anything before the first bin counts as the first bin
    return w, 1 - F(Z_GRID[-1] + 1)


def _job(args):
    sc, scheme = args
    c = run_one(sc, scheme)
    c.pop("agent", None) if not scheme.startswith("agent:") else None
    return c


def run(pack, schemes, jobs=2):
    scs = grid(pack) + supervisory(pack)
    with mp.Pool(jobs) as pool:
        cells = pool.map(_job, [(sc, s) for sc in scs for s in schemes], chunksize=8)
    return {"version": __version__, "stress_version": STRESS_VERSION, "track": "confidentiality", "pack": pack,
            "year0": YEAR0, "grid": {"z": Z_GRID, "leads": LEADS, "capacities": CAPACITIES, "families": FAMILIES,
                                     "adversaries": ADVERSARIES, "policy_year": POLICY_YEAR},
            "scenarios": [s.to_dict() for s in scs], "cells": cells}


def _parse(name):
    # s-<pack>-<family>-zNN-l<lead>-c<cap>-<adv>; family may contain '-'
    rest = name[2:].split("-z")
    fam = next(f for f in FAMILIES if rest[0].endswith(f))
    z, lead, cap, adv = rest[1].split("-")[0], rest[1].split("-l")[1].split("-c")[0], rest[1].split("-c")[1].split("-")[0], rest[1].rsplit("-", 1)[1]
    return fam, int(z), int(lead), int(cap), adv


def _safe(worst_by_z):
    """Earliest break year from which nothing is exposed in any condition (core.threshold on the year axis)."""
    return core.threshold(worst_by_z, Z_GRID)


def _xget(d, x):
    return d[x] if x in d else d[str(x)]          # JSON turns the keys into strings


def summarize(run_data):
    rows = defaultdict(list)                         # scheme -> grid rows
    swap = defaultdict(lambda: defaultdict(list))   # scheme -> fam -> [years to crypto-swap; inf if never]
    sup = defaultdict(dict)
    avail = defaultdict(lambda: 1.0)
    for c in run_data["cells"]:
        s, m = c["scheme"], c["metrics"]
        avail[s] = min(avail[s], m["owner_availability"])
        if c["scenario"].startswith("sup-"):
            sup[s][c["scenario"]] = m["exposed_share"]
            continue
        fam, z, lead, cap, adv = _parse(c["scenario"])
        rows[s].append({"family": fam, "z": z, "lead": lead, "capacity": cap, "adversary": adv,
                        "y": m["exposed_share"], "x": m.get("exposed_by_x"), "harm": m.get("harm_by_half_life")})
        t = m.get("time_to_crypto_swap")
        if z - lead < CAPTURE_WINDOW:      # learned while the adversary is still active (else not comparable)
            swap[s][fam].append(0 if t is None else (math.inf if isinstance(t, str) else t))
    out = {}
    for s, R in rows.items():
        r = {"curve": {}, "worst": {}, "safe_from": {}, "grid_mean": {}, "safe_from_by_adversary": {}}
        for fam in FAMILIES:
            F = [q for q in R if q["family"] == fam]
            r["curve"][fam] = {z: core.mean([q["y"] for q in F if q["z"] == z]) for z in Z_GRID}
            r["worst"][fam] = {z: max(q["y"] for q in F if q["z"] == z) for z in Z_GRID}
            r["safe_from"][fam] = _safe(r["worst"][fam])
            r["grid_mean"][fam] = sum(r["curve"][fam].values()) / len(Z_GRID)
            r["safe_from_by_adversary"][fam] = {
                adv: _safe({z: max(q["y"] for q in F if q["z"] == z and q["adversary"] == adv) for z in Z_GRID})
                for adv in ADVERSARIES if any(q["adversary"] == adv for q in F)}
        if all(q["x"] for q in R):
            r["by_sensitivity"] = {}
            for x in X_GRID:
                Fq = [q for q in R if q["family"] == "crqc"]
                r["by_sensitivity"][x] = {
                    "safe_from_quantum": _safe({z: max(_xget(q["x"], x) for q in Fq if q["z"] == z) for z in Z_GRID}),
                    "grid_mean_all": core.mean([_xget(q["x"], x) for q in R])}
        if all(q["harm"] for q in R):
            r["harm_grid_mean"] = {h: core.mean([_xget(q["harm"], h) for q in R]) for h in HALF_LIVES}
        r["factor_importance"] = factor_importance(R, FACTORS)
        r["time_to_crypto_swap"] = {}
        for fam in FAMILIES:
            v = sorted(swap[s][fam])
            r["time_to_crypto_swap"][fam] = {"median": v[len(v) // 2] if v else None, "worst": v[-1] if v else None}
        r["gri_expected"] = {}
        for which in GRI_WEIBULL:
            w, _rest = gri_weights(which)
            r["gri_expected"][which] = sum(w[z] * r["curve"]["crqc"][z] for z in Z_GRID)   # rest of the mass: 0
        r["supervisory"] = sup[s]
        r["owner_availability_min"] = avail[s]
        out[s] = r
    pooled = [dict(q, scheme=s) for s, R in rows.items() if not s.startswith("agent:") for q in R]
    if pooled:
        out["_pooled"] = {"factor_importance": factor_importance(pooled, ("scheme",) + FACTORS)}
    return out




def year(z):
    return "none in the grid" if z is None else ("any (from 2028)" if z == Z_GRID[0] else str(YEAR0 + z))


def _yrs(v):
    return "never" if v == math.inf else ("n/a" if v is None else f"{v} y")


def _entries(summ):
    return sorted((s for s in summ if not s.startswith(("agent:", "_"))),
                  key=lambda s: (-(summ[s]["owner_availability_min"]), sum(summ[s]["grid_mean"].values()), s))


QUALIFIER = ('**Reading *safe from* (PAL-05).** The break-year grid steps in two-year rungs (2, 4, ... 30 years after 2026), so *safe from Z* means: of the years tested, Z is the earliest such that no tested year at or after Z fails in any condition. Years between the rungs were not tried and are not claims, and nothing is extrapolated past the last rung. Where no tested year passes, the entry is blank rather than given a year. A threshold summarises the whole curve only where failure is downward-closed.')


def write_md(summaries, path="STRESS.md"):
    n = len(grid(next(iter(summaries)))) if summaries else 0
    L = ["# Confidentiality track: stress-test results (no break-year prior)", "",
         f"Palimpsest {__version__}, stress sets version {STRESS_VERSION}. Generated by `python -m palimpsest.stress`.", "",
         "Nothing here assumes when a KEM breaks, and nothing depends on one choice of how long content stays "
         "sensitive. Every break year from 2028 to 2056 (every second year) is run for three break families (a "
         "quantum computer breaks X25519; a cryptanalytic flaw breaks ML-KEM-768; both in the same year), three "
         "warning leads (5 years ahead, at the break, 3 years late), two re-wrap capacities (10 and 100 per year for "
         f"150 records) and four adversaries: {n} scenarios per pack, plus five named supervisory scenarios. This "
         "follows ImageNet-C (every corruption at every severity) and the Federal Reserve's supervisory scenarios "
         "(named, published, not forecasts).", "",
         "Adversaries (each entry is held to the worst of them):", ""]
    L += [f"* **{k}**: {v}." for k, v in ADVERSARY_NOTES.items()]
    L += ["",
         "* **Safe from**: the earliest break year from which the entry exposes no record in any condition of the "
         "grid (worst case over leads, capacities and adversaries): Mosca's X + Y > Z read for Z.",
         "* **Grid mean**: exposed share averaged over the grid, as ImageNet-C averages severities. A test design, "
         "not a probability.",
         f"* **GRI-weighted** (quantum family only): expected exposed share if the quantum computer's arrival follows "
         f"the {GRI_SOURCE}; optimistic / pessimistic ends. The only probability used, and it is not the maintainer's.",
         "* **Time to crypto-swap** (MTTC in PQC readiness assessments): years from the year the operator learns "
         "that a KEM it uses will break (every component of it) to the first year no stored record uses such a KEM; "
         "0 if it never held one or swapped in the same year; 'never' if not within the horizon. Median / worst over "
         "the quantum family's grid, counting breaks learned by 2055.", ""]
    for pack, summ in summaries.items():
        order = _entries(summ)
        L += [f"## Pack `{pack}`", "", QUALIFIER, "",
              f"{PACKS[pack].description} Sensitivity {PACKS[pack].sensitivity_years} years in the headline tables; "
              "every other period is in the sensitivity table below.", "",
              "| entry | safe from (quantum) | safe from (ML-KEM flaw) | safe from (both) | grid mean q / f / b | "
              "GRI-weighted (opt. / pess.) | " + " | ".join(k[4:] for k in SUP_KEYS) +
              " | time to crypto-swap (median / worst) | availability |",
              "|" + " --- |" * (8 + len(SUP_KEYS))]
        for s in order:
            r = summ[s]
            sp = r["supervisory"]
            L.append(f"| `{s}` | {year(r['safe_from']['crqc'])} | {year(r['safe_from']['pq-flaw'])} | "
                     f"{year(r['safe_from']['both'])} | "
                     + " / ".join(f"{r['grid_mean'][f]:.2f}" for f in FAMILIES) + " | "
                     f"{r['gri_expected']['optimistic']:.3f} / {r['gri_expected']['pessimistic']:.3f} | "
                     + " | ".join(f"{sp.get(k, float('nan')):.2f}" for k in SUP_KEYS)
                     + " | " + " / ".join(_yrs(r["time_to_crypto_swap"]["crqc"][k]) for k in ("median", "worst"))
                     + f" | {r['owner_availability_min']:.2f} |")
        L += ["", "**Safe from, by adversary** (quantum family / ML-KEM-flaw family):", "",
              "| entry | " + " | ".join(ADVERSARIES) + " |", "|" + " --- |" * (len(ADVERSARIES) + 1)]
        for s in order:
            sa = summ[s]["safe_from_by_adversary"]
            L.append(f"| `{s}` | " + " | ".join(f"{year(sa['crqc'].get(a))} / {year(sa['pq-flaw'].get(a))}"
                                                  for a in ADVERSARIES) + " |")
        if all("by_sensitivity" in summ[s] for s in order):
            L += ["", "**By how long the content stays sensitive (X).** Safe from (quantum family, worst case) and "
                  "grid mean exposed share (all families) for each X; read the row of your own data. This is "
                  "Mosca's X + Y > Z with X and Z both varied.", "",
                  "| entry | " + " | ".join(f"X = {x}" for x in X_GRID) + " |", "|" + " --- |" * (len(X_GRID) + 1)]
            for s in order:
                bs = summ[s]["by_sensitivity"]
                L.append(f"| `{s}` | " + " | ".join(
                    f"{year(_xget(bs, x)['safe_from_quantum'])}; {_xget(bs, x)['grid_mean_all']:.2f}" for x in X_GRID) + " |")
        if all("harm_grid_mean" in summ[s] for s in order):
            L += ["", "**Harm instead of a cut-off.** Value left when the plaintext is recovered, if content loses "
                  "half its value every h years (1 = recovered immediately), averaged over records and the grid. "
                  "No sensitivity period is needed.", "",
                  "| entry | " + " | ".join(f"half-life {h} y" for h in HALF_LIVES) + " |",
                  "|" + " --- |" * (len(HALF_LIVES) + 1)]
            for s in order:
                L.append(f"| `{s}` | " + " | ".join(f"{_xget(summ[s]['harm_grid_mean'], h):.3f}" for h in HALF_LIVES) + " |")
        L += ["", "**What decides the outcome** (share of the variance of the exposed share explained by each factor "
              "alone; first-order Sobol index on the full grid):", "",
              "| entry | " + " | ".join(FACTORS) + " |", "|" + " --- |" * (len(FACTORS) + 1)]
        if "_pooled" in summ:
            fi = summ["_pooled"]["factor_importance"]
            L.append(f"| all schemes (scheme {fi['scheme']:.0%}) | " + " | ".join(f"{fi[f]:.0%}" for f in FACTORS) + " |")
        for s in order:
            fi = summ[s]["factor_importance"]
            L.append(f"| `{s}` | " + " | ".join(f"{fi[f]:.0%}" for f in FACTORS) + " |")
        L += ["", "Exposed share by break year (quantum family, mean over the other conditions):", "",
              "| entry | " + " | ".join(str(YEAR0 + z) for z in Z_GRID) + " |",
              "| --- |" + " --- |" * len(Z_GRID)]
        for s in order:
            L.append(f"| `{s}` | " + " | ".join(f"{_xget(summ[s]['curve']['crqc'], z):.2f}" for z in Z_GRID) + " |")
        L.append("")
    if any(k.startswith("agent:") for summ in summaries.values() for k in summ):
        L += ["The scripted baseline agents were run on the same sets; each one's results equal those of the scheme it "
              "mirrors in every number above (`agent:legacy` = `c0_x25519`, `agent:react-on-warning` = "
              "`c1_x25519_rewrap`, `agent:hybrid-from-start` = `c3_xwing_combiner`, `agent:follow-policy` = "
              "`c4_policy_migrate`), so they are not listed twice. Their rows are in `leaderboard/stress_summary.json`.", ""]
    L += ["## Supervisory scenarios", ""] + [f"* `{k}`: {v}" for k, v in SUPERVISORY_NOTES.items()] + [
        "", "Year 0 is 2026. Policy-following entries move new records in 2031 (NIST IR 8547, final October 2026: "
        "quantum-vulnerable key establishment deprecated after 2030).", ""]
    L.append(core.provenance_block("python -m palimpsest.stress", ['palimpsest.stress', 'palimpsest.conf', 'palimpsest.core'],
              {"z_grid": Z_GRID, "leads": LEADS, "capacities": CAPACITIES, "families": FAMILIES,
              "adversaries": ADVERSARIES, "downgrade_share": DOWNGRADE_SHARE, "sup_keys": SUP_KEYS}))
    open(path, "w").write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pack", default="all")
    ap.add_argument("--schemes", default="all", help="comma-separated, 'all' (reference schemes) or builtin agents too: 'all+agents'")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--out", default="results")
    ap.add_argument("--md", default="STRESS.md")
    ap.add_argument("--from-results", action="store_true", help="rebuild the summary from existing run files")
    ap.add_argument("--quick", action="store_true",
                    help="a coarser grid (every sixth break year, one capacity): minutes instead of tens of "
                         "minutes. For a first look only; published numbers use the full grid.")
    a = ap.parse_args(argv)
    if a.quick:
        global Z_GRID, CAPACITIES
        Z_GRID = Z_GRID[::3]
        CAPACITIES = CAPACITIES[:1]
    packs = list(PACKS) if a.pack == "all" else a.pack.split(",")
    schemes = [s for s in CONF_SCHEMES if s != "c6_xwing_spec" and not s.startswith("agent:")]
    if a.schemes.startswith("all+agents"):
        from . import agents
        schemes += [agents.make_agent_scheme("builtin:" + b) for b in agents.BUILTIN]
    elif a.schemes != "all":
        schemes = a.schemes.split(",")
    summaries = {}
    os.makedirs(a.out, exist_ok=True)
    for p in packs:
        f = os.path.join(a.out, f"stress_{p}.json")
        if a.from_results:
            d = json.load(open(f))
        else:
            d = run(p, schemes, a.jobs)
            json.dump(d, open(f, "w"), default=str)
        summaries[p] = summarize(d)
        print(p, "done", len(d["cells"]), "cells")
    clean = lambda o: ({k: clean(v) for k, v in o.items()} if isinstance(o, dict) else
                       "never" if o == math.inf else o)
    json.dump(clean(summaries), open(os.path.join(a.out, "stress_summary.json"), "w"), indent=1, default=str)
    write_md(summaries, a.md)


if __name__ == "__main__":
    main()
