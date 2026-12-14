"""Write RESULTS_CONF.md from confidentiality run files.

    python -m palimpsest.report_conf results/conf_dev_*.json results/conf_named_*.json -o RESULTS_CONF.md
"""
import argparse
import json
from collections import defaultdict

from .report import boot_ci, wilson


def fmt(ci, p=2):
    return f"{ci[0]:.{p}f} [{ci[1]:.{p}f}, {ci[2]:.{p}f}]"


def table(cells):
    by = defaultdict(list)
    for c in cells:
        by[c["scheme"]].append(c["metrics"])
    rows = []
    for s, ms in by.items():
        anyx = [1 if m["exposed_share"] > 0 else 0 for m in ms]
        rows.append({
            "scheme": s,
            "exp": boot_ci([m["exposed_share"] for m in ms]),
            "tr": sum(m["exposed_transit"] for m in ms) / len(ms),
            "bk": sum(m["exposed_backup"] for m in ms) / len(ms),
            "any": wilson(sum(anyx), len(anyx)),
            "avail": min(m["owner_availability"] for m in ms),
            "bytes": sum(m["wrap_bytes_per_record"] for m in ms) / len(ms),
            "ops": sum(m["kem_ops_per_record"] for m in ms) / len(ms),
        })
    rows.sort(key=lambda r: (r["exp"][0], r["ops"]))
    out = ["| scheme | exposed share | via transit | via backup | P(any exposure) | owner availability (min) | wrap bytes / record | KEM ops / record |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        out.append(f"| {r['scheme']} | {fmt(r['exp'])} | {r['tr']:.2f} | {r['bk']:.2f} | {fmt(r['any'])} | {r['avail']:.2f} | {r['bytes']:,.0f} | {r['ops']:.2f} |")
    return out


def named_table(cells):
    schemes = sorted({c["scheme"] for c in cells})
    scen = sorted({c["scenario"] for c in cells})
    v = {(c["scenario"], c["scheme"]): c["metrics"]["exposed_share"] for c in cells}
    out = ["| scenario | " + " | ".join(schemes) + " |", "| --- |" + " --- |" * len(schemes)]
    for s in scen:
        out.append(f"| {s} | " + " | ".join(f"{v[(s, k)]:.2f}" for k in schemes) + " |")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("-o", "--out", default="docs/legacy/RESULTS_CONF.md")
    a = ap.parse_args(argv)
    runs = [json.load(open(p)) for p in a.runs]
    L = ["# Confidentiality track: results", "",
         "Share of records whose plaintext the adversary recovers within the pack's sensitivity window, from ciphertext "
         "recorded in transit or copied from backups, when the KEM that wrapped the data key breaks. The break is "
         "simulated (the adversary receives the decapsulation key from the break year on); decapsulation, key "
         "derivation and AES-256-GCM decryption are real. Intervals are 95% (bootstrap over scenarios for the mean, "
         "Wilson for the share). Scenario priors and sensitivity periods are the author's choices; see `palimpsest/packs.py`.",
         ""]
    for d in runs:
        if d["args"]["set"] != "dev":
            continue
        pk = d["pack"]
        L += [f"## Pack `{pk['name']}`: development set ({len(d['scenarios'])} scenarios, {pk['records_per_year'] * len(pk['create_years'])} records each)", "",
              pk["description"], "",
              f"Retention {pk['retention_years']} years; sensitivity {pk['sensitivity_years']} years; "
              f"{pk['transit_capture']:.0%} of transfers recorded; {pk['backup_thefts']} backup copies stolen.", ""]
        for k, v in pk["sources"].items():
            L.append(f"* Source for `{k}`: {v}")
        for v in pk["assumed"]:
            L.append(f"* Assumed: {v}")
        L += [""] + table(d["cells"]) + [""]
    for d in runs:
        if d["args"]["set"] != "named":
            continue
        L += [f"## Pack `{d['pack']['name']}`: named scenarios (exposed share)", ""]
        L += [f"* `{s['name']}`: breaks {s['kem_breaks']}, operator warned {s['advisory_lead']} years ahead, "
              f"policy migration in year {s['migrate_year']}, re-wrap capacity {s['capacity_per_year']}/year, backups stolen in {s['backup_years']}"
              for s in d["scenarios"]]
        L += [""] + named_table(d["cells"]) + [""]
    L += ["## Reading the numbers", "",
          "* Re-wrapping a data key under a new KEM protects copies taken afterwards. It does not help copies already "
          "recorded: those keep the old wrap. That is the harvest-now-decrypt-later gap that `c1` and `c4` show.",
          "* A hybrid (`c3_xwing_combiner`) and ML-KEM alone (`c2_mlkem`) differ only in scenarios where ML-KEM breaks and X25519 "
          "does not (yet). How often that happens is set by the generator's priors, not measured.",
          "* Owner availability is 1.00 for every reference scheme: no scheme here loses a key. The metric is there to "
          "catch submissions whose re-wrapping corrupts records.",
          "* Wrap bytes count the KEM ciphertext plus the wrapped data key; the record ciphertext is the same for every scheme.", ""]
    open(a.out, "w").write("\n".join(L))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
