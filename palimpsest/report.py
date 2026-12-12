"""Turn results/*.json into results/RESULTS.md (tables only; numbers come straight from the run files)."""
import json
import math
import random
import sys

LEADS = [-3, 0, 2, 10]
ORDER = ["s0_lenient", "s0_strict", "s3_naive_resign", "s3t_resign_timed", "lta_per_record", "ers_rfc4998"]


def load(path):
    return json.load(open(path))


def boot_ci(xs, b=2000, seed=0):
    rng = random.Random(seed)
    n = len(xs)
    means = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(b))
    return sum(xs) / n, means[int(0.025 * b)], means[int(0.975 * b)]


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def named_table(cells, scn, key, fmt):
    rows = {(c["scheme"], c["advisory_lead"]): c["metrics"][key] for c in cells if c["scenario"] == scn}
    out = ["| scheme | " + " | ".join(f"lead {l:+d}" for l in LEADS) + " |", "| --- |" + " --- |" * len(LEADS)]
    for sch in ORDER:
        out.append(f"| {sch} | " + " | ".join(fmt(rows[(sch, l)]) for l in LEADS) + " |")
    return "\n".join(out)


def ci_row(name, xs, fmt="{:.2f}"):
    m, lo, hi = boot_ci(xs)
    return f"{fmt.format(m)} [{fmt.format(lo)}, {fmt.format(hi)}]"


def dev_tables(cells, title, filt):
    sel = [c for c in cells if filt(c)]
    n = len({c["scenario"] for c in sel})
    L = [f"### {title} ({n} scenarios)", "",
         "Mean over scenarios, with a 95% bootstrap interval over scenarios. `unsafe` = share of years in the window "
         "after the first break in which a forged or rewritten claim was accepted. `frr` = mean share of genuine claims "
         "rejected in the window. `P(false accept)` = share of scenarios with at least one false-accept year in the 30-year window "
         "(Wilson 95% interval).", "",
         "| scheme | unsafe, 10 y | unsafe, 30 y | frr, 10 y | frr, 30 y | P(false accept) | signing ops per record | evidence bytes, last year |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for sch in ORDER:
        cs = [c for c in sel if c["scheme"] == sch]
        if not cs:
            continue
        g = lambda k: [c["metrics"][k] for c in cs]
        k = sum(1 for v in g("unsafe_w30") if v > 0)
        p, lo, hi = wilson(k, len(cs))
        L.append(f"| {sch} | {ci_row(sch, g('unsafe_w10'))} | {ci_row(sch, g('unsafe_w30'))} | {ci_row(sch, g('frr_w10'))} | "
                 f"{ci_row(sch, g('frr_w30'))} | {p:.2f} [{lo:.2f}, {hi:.2f}] | {sum(g('ops_per_record')) / len(cs):.2f} | "
                 f"{sum(g('evidence_bytes_final')) / len(cs):,.0f} |")
    L.append("")
    return L


def main(named_json="results/v0_2_named.json", dev_json="results/v0_2_dev.json",
         prim_json="results/primitives.json", out="results/RESULTS.md"):
    nm, dv, prim = load(named_json), load(dev_json), load(prim_json)
    a = nm["args"]
    L = ["# Results (v0.2.0)", "",
         "All numbers are statements about the simulation model, not about the real world. "
         "Metrics are measured relative to the first break in each scenario (a 10-year and a 30-year window after it), "
         "so they do not depend on the 50-year horizon. Before the first break, every scheme must show zero false accepts "
         "and zero false rejects; the runs check this (`pre_far`, `pre_frr`).", "",
         "## A. Development set: 60 random scenarios (seed 2026)", "",
         f"Archive of {dv['args']['n']} synthetic records, {dv['args']['k']} claims per class per year, one attack at the earliest break year. "
         "Scenario draws: ECDSA break 6-20 (or none in hash-only scenarios), ML-DSA break 8-45 in 35% of signature scenarios, "
         "SHA-256 collisions 6-45 in some, advisory lead -4..+12, TSA lag 0-4 years, capacity 30-300 per year.", ""]
    cells = dv["cells"]
    L += dev_tables(cells, "All scenarios", lambda c: True)
    L += dev_tables(cells, "Operator learns of the break late or at the last moment (lead <= 0)", lambda c: c["advisory_lead"] <= 0)
    L += dev_tables(cells, "Operator learns of the break at least a year early (lead > 0)", lambda c: c["advisory_lead"] > 0)
    L += dev_tables(cells, "SHA-256 collisions occur", lambda c: bool(c["hash_breaks"]))
    L += dev_tables(cells, "Timestamp authority lags by 2 or more years", lambda c: c["tsa_lag"] >= 2)
    pre = max(max(c["metrics"]["pre_far"], c["metrics"]["pre_frr"]) for c in cells + nm["cells"])
    L += [f"Largest failure rate before the first break over all runs in this file: {pre}.", "",
          f"## B. Named scenarios (hand-written, {a['n']} records, {a['k']} claims per class, worst case over every break year as attack year)", "",
          "`lead` = years before a break that the operator learns of it (negative = after). "
          "Cells show the 30-year window after the first break.", ""]
    scns = list(dict.fromkeys(c["scenario"] for c in nm["cells"]))
    desc = {"std": "ECDSA breaks in year 15", "early": "ECDSA breaks in year 8", "pq-flaw": "ECDSA 12, ML-DSA 20",
            "pq-first": "ML-DSA 12, ECDSA 25", "double-early": "ECDSA and ML-DSA both in year 4",
            "hash-only": "SHA-256 collisions from year 10, no signature break",
            "sig+hash": "SHA-256 collisions from year 8, ECDSA 15",
            "tsa-slow": "ECDSA 15; the timestamp authority adopts new algorithms 4 years after the operator"}
    for scn in scns:
        L += [f"### `{scn}`: {desc.get(scn, '')}", "", "Share of years with a false accept:", "",
              named_table(nm["cells"], scn, "unsafe_w30", lambda v: f"{v:.2f}"), "",
              "Mean share of genuine claims rejected:", "",
              named_table(nm["cells"], scn, "frr_w30", lambda v: f"{v:.2f}"), ""]
    L += ["### Cost (scenario `std`, lead +2)", "",
          "| scheme | signing ops per record | evidence bytes, first checked year | evidence bytes, year 50 | signing ops by algorithm | signing seconds (this machine) |",
          "| --- | --- | --- | --- | --- | --- |"]
    for sch in ORDER:
        c = next(x for x in nm["cells"] if x["scenario"] == "std" and x["advisory_lead"] == 2 and x["scheme"] == sch)
        m = c["metrics"]
        ops = ", ".join(f"{k}: {v}" for k, v in c["ops"].items())
        secs = ", ".join(f"{k}: {v}" for k, v in c["sign_secs"].items())
        L.append(f"| {sch} | {m['ops_per_record']} | {m['evidence_bytes_first']:,} | {m['evidence_bytes_final']:,} | {ops} | {secs} |")
    L += ["", "## Primitive speed on the machine that produced these files", "",
          "| algorithm | signature bytes | public key bytes | sign/s | verify/s |", "| --- | --- | --- | --- | --- |"]
    for k, v in prim["algs"].items():
        L.append(f"| {k} | {v['sig_bytes']} | {v['pk_bytes']} | {v['sign_per_s']} | {v['verify_per_s']} |")
    L += ["", f"Python {prim['python']}, {prim['machine']}. CPU numbers from a shared 2-core cloud container with the "
          "PQClean builds that ship in the `pqcrypto` wheel; not tuned figures."]
    open(out, "w").write("\n".join(L) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
