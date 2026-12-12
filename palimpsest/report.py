"""Turn results/*.json into results/RESULTS.md (tables only; numbers come straight from the run files)."""
import json
import sys

LEADS = [-3, 0, 2, 10]
ORDER = ["s0_lenient", "s0_strict", "s1_ers_agg", "s3_naive_resign", "s3t_resign_timed"]


def load(path):
    return json.load(open(path))


def table(summary, scn, field, fmt):
    rows = {(s["scheme"], s["advisory_lead"]): s for s in summary if s["scenario"] == scn}
    out = ["| scheme | " + " | ".join(f"lead {l:+d}" for l in LEADS) + " |", "| --- |" + " --- |" * len(LEADS)]
    for sch in ORDER:
        out.append(f"| {sch} | " + " | ".join(fmt(rows[(sch, l)][field]) for l in LEADS) + " |")
    return "\n".join(out)


def main(main_json="results/v0_1_main.json", prim_json="results/primitives.json", out="results/RESULTS.md"):
    d, prim = load(main_json), load(prim_json)
    summ = d["summary"]
    scns = list(dict.fromkeys(s["scenario"] for s in summ))
    L = ["# Results (v0.1.0)", "",
         f"Archive of {d['args']['n']} synthetic records (years 0-2), horizon 50 years, "
         f"capacity {d['args']['capacity']} record-operations per year, "
         f"{d['args']['k']} claims per class per year, seed {d['args']['seed']}.",
         "`lead` = years before a break that the operator learns of it (negative = after).", ""]
    for scn in scns:
        L += [f"## Scenario `{scn}`", "", "False-accept years (a forged or rewritten claim was accepted):", "",
              table(summ, scn, "unsafe_years", lambda v: str(v)), "",
              "Mean share of genuine claims rejected over the checked years:", "",
              table(summ, scn, "mean_frr", lambda v: f"{v:.2f}"), "",
              "Evidence bytes for one record at year 50:", "",
              table(summ, scn, "evidence_bytes_final", lambda v: f"{v:,}"), ""]
    L += ["## Operator signing work (scenario `std`, lead +2)", "",
          "| scheme | signing operations | signing seconds (this machine) |", "| --- | --- | --- |"]
    for sch in ORDER:
        s = next(x for x in summ if x["scenario"] == "std" and x["advisory_lead"] == 2 and x["scheme"] == sch)
        ops = ", ".join(f"{k}: {v}" for k, v in s["sign_ops"].items())
        secs = ", ".join(f"{k}: {v}" for k, v in s["sign_secs"].items())
        L.append(f"| {sch} | {ops} | {secs} |")
    L += ["", "## Primitive speed on the machine that produced these files", "",
          "| algorithm | signature bytes | public key bytes | sign/s | verify/s |", "| --- | --- | --- | --- | --- |"]
    for k, v in prim["algs"].items():
        L.append(f"| {k} | {v['sig_bytes']} | {v['pk_bytes']} | {v['sign_per_s']} | {v['verify_per_s']} |")
    L += ["", f"Python {prim['python']}, {prim['machine']}. These are CPU numbers from a shared 2-core "
          "cloud container with the PQClean builds that ship in the `pqcrypto` wheel. They are not tuned figures."]
    open(out, "w").write("\n".join(L) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
