"""Quality audit of Palimpsest run files (integrity track). Run from the repository root after the result sets:

    pip install great_expectations "cleanlab[datalab]" scipy pandas
    python quality/audit.py                                   # sections A to E
    python quality/audit.py results/mut_dev.json results/mut_dev3.json   # plus F, after quality/run_mutants.sh


Checks (each prints a short section; results are also written to audit.json):
  A  data validity of the result files (Great Expectations)
  B  item analysis: how many scenarios separate the schemes at all
  C  scenario redundancy and outliers (Cleanlab Datalab on scenario features)
  D  rank stability: development vs held-out vs realistic sets (Kendall, Spearman), bootstrap over scenarios
  E  discriminative power: paired tests between schemes (McNemar exact for false accepts, Wilcoxon for frr)
  F  mutation testing: are deliberately broken schemes told apart from their parent (run files from run_mut.sh)
"""
import itertools
import os
import sys as _sys
_sys.path.insert(0, os.getcwd())
import json
import sys
from collections import defaultdict

import numpy as np
import pandas as pd
from scipy import stats

R = "results/"
OUT = {}


def cells(path):
    d = json.load(open(path))
    rows = []
    for c in d["cells"]:
        m = c.get("metrics") or {}
        rows.append({
            "scenario": c["scenario"], "lead": c["advisory_lead"], "scheme": c["scheme"],
            "item": f'{c["scenario"]}@{c["advisory_lead"]}',
            "fa": int((m.get("unsafe_w30", 0) or 0) > 0 or (m.get("pre_far", 0) or 0) > 0) if m else None,
            "frr30": m.get("frr_w30"), "pre_frr": m.get("pre_frr"), "pre_far": m.get("pre_far"),
            "unsafe30": m.get("unsafe_w30"), "ops": m.get("ops_per_record"),
            "bytes": m.get("evidence_bytes_final"), "first_break": m.get("first_break"),
            "capacity": c.get("capacity"), "tsa_lag": c.get("tsa_lag"),
            "breaks": json.dumps(c.get("break_years"), sort_keys=True),
            "hbreaks": json.dumps(c.get("hash_breaks"), sort_keys=True),
            "error": c.get("error"),
        })
    return pd.DataFrame(rows), d


def section(t):
    print("\n## " + t)


# ---------------------------------------------------------------- A
def check_validity(name, df):
    import great_expectations as gx
    ctx = gx.get_context(mode="ephemeral")
    ds = ctx.data_sources.add_pandas(name="p" + name)
    asset = ds.add_dataframe_asset(name="cells")
    bd = asset.add_batch_definition_whole_dataframe("all")
    batch = bd.get_batch(batch_parameters={"dataframe": df})
    E = gx.expectations
    exps = [
        E.ExpectColumnValuesToNotBeNull(column="frr30"),
        E.ExpectColumnValuesToNotBeNull(column="fa"),
        E.ExpectColumnValuesToBeBetween(column="frr30", min_value=0, max_value=1),
        E.ExpectColumnValuesToBeBetween(column="pre_frr", min_value=0, max_value=1),
        E.ExpectColumnValuesToBeBetween(column="pre_far", min_value=0, max_value=1),
        E.ExpectColumnValuesToBeBetween(column="unsafe30", min_value=0, max_value=1),
        E.ExpectColumnValuesToBeBetween(column="ops", min_value=0, max_value=50),
        E.ExpectColumnValuesToBeBetween(column="bytes", min_value=1, max_value=10_000_000),
        E.ExpectColumnValuesToBeInSet(column="fa", value_set=[0, 1]),
        E.ExpectCompoundColumnsToBeUnique(column_list=["item", "scheme"]),
        E.ExpectColumnValuesToBeNull(column="error"),
    ]
    res = []
    for e in exps:
        r = batch.validate(e)
        res.append((type(e).__name__ + ":" + str(getattr(e, "column", getattr(e, "column_list", ""))), bool(r.success)))
    # full grid: every scheme ran every item
    grid = df.groupby("scheme")["item"].nunique()
    full = bool((grid == df["item"].nunique()).all())
    res.append(("every scheme ran every scenario", full))
    ok = sum(s for _, s in res)
    print(f"{name}: {ok}/{len(res)} expectations met" + "".join(f"\n  FAILED {n}" for n, s in res if not s))
    return {"passed": ok, "total": len(res), "failed": [n for n, s in res if not s]}


# ---------------------------------------------------------------- B
def item_analysis(name, df):
    piv_fa = df.pivot_table(index="item", columns="scheme", values="fa")
    piv_frr = df.pivot_table(index="item", columns="scheme", values="frr30")
    same_fa = (piv_fa.nunique(axis=1) == 1)
    same_frr = (piv_frr.max(axis=1) - piv_frr.min(axis=1) < 0.01)
    uninf = same_fa & same_frr
    # point-biserial style discrimination: does the item separate schemes that are good overall?
    overall = piv_frr.mean() + piv_fa.mean()
    disc = []
    for it in piv_frr.index:
        x = piv_frr.loc[it] + piv_fa.loc[it]
        if x.nunique() > 1:
            disc.append(stats.spearmanr(x, overall).statistic)
    r = {"items": int(len(piv_fa)), "uninformative": int(uninf.sum()),
         "fa_never_separates": int(same_fa.sum()),
         "median_item_discrimination_rho": float(np.nanmedian(disc)) if disc else None,
         "items_negative_discrimination": int(sum(1 for v in disc if v < 0))}
    print(f"{name}: {r['uninformative']}/{r['items']} items give every scheme the same result; "
          f"false-accept outcome identical across schemes in {r['fa_never_separates']}; "
          f"median item-total rho {r['median_item_discrimination_rho']:.2f}, "
          f"{r['items_negative_discrimination']} items rank against the total")
    return r


# ---------------------------------------------------------------- C
def redundancy(name, df):
    from cleanlab import Datalab
    sc = df.drop_duplicates("item").reset_index(drop=True)
    feats = []
    for _, r in sc.iterrows():
        b = json.loads(r["breaks"]) or {}
        h = json.loads(r["hbreaks"]) or {}
        feats.append([
            b.get("ecdsa-p256") or 60, b.get("ml-dsa-65") or 60, b.get("slh-dsa-sha2-128f") or 60,
            h.get("sha256") or 60, r["lead"], np.log10((r["capacity"] or 100) + 1), r["tsa_lag"] or 0,
        ])
    X = np.array(feats, dtype=float)
    X = (X - X.mean(0)) / (X.std(0) + 1e-9)
    # outcome signature per item: the vector of all schemes' results
    sig = df.pivot_table(index="item", columns="scheme", values="frr30").round(2).astype(str).agg("|".join, axis=1) + \
        df.pivot_table(index="item", columns="scheme", values="fa").astype(str).agg("|".join, axis=1)
    lab = Datalab(data={"label": [0] * len(sc)}, label_name="label", verbosity=0)
    lab.find_issues(features=X, issue_types={"near_duplicate": {}, "outlier": {}})
    iss = lab.get_issues()
    nd, ol = int(iss["is_near_duplicate_issue"].sum()), int(iss["is_outlier_issue"].sum())
    dup_out = sig.duplicated().sum()
    r = {"items": int(len(sc)), "near_duplicate_inputs": nd, "outlier_inputs": ol,
         "items_with_repeated_outcome_vector": int(dup_out), "distinct_outcome_vectors": int(sig.nunique())}
    print(f"{name}: Cleanlab near-duplicate scenario inputs {nd}, outliers {ol}; "
          f"distinct outcome vectors {r['distinct_outcome_vectors']} of {len(sig)} items")
    return r


# ---------------------------------------------------------------- D
def ranking(df):
    g = df.groupby("scheme").agg(fa=("fa", "mean"), frr=("frr30", "mean"), ops=("ops", "mean"))
    g = g.sort_values(["fa", "frr", "ops"])
    return list(g.index), g


def score(df):
    g = df.groupby("scheme").agg(fa=("fa", "mean"), frr=("frr30", "mean"))
    return g["fa"] * 10 + g["frr"]          # lexicographic as a single number (fa dominates)


def rank_stability(sets):
    out = {}
    names = list(sets)
    for a, b in itertools.combinations(names, 2):
        sa, sb = score(sets[a]), score(sets[b])
        common = sa.index.intersection(sb.index)
        kt = stats.kendalltau(sa[common], sb[common]).statistic
        sp = stats.spearmanr(sa[common], sb[common]).statistic
        out[f"{a} vs {b}"] = {"kendall_tau": round(float(kt), 3), "spearman": round(float(sp), 3)}
        print(f"{a} vs {b}: Kendall tau {kt:.2f}, Spearman {sp:.2f} (n={len(common)} schemes)")
    # bootstrap over items within the dev set: how often does the full order stay the same
    rng = np.random.default_rng(0)
    for nm in names:
        df = sets[nm]
        items = df["item"].unique()
        base, _ = ranking(df)
        same, top = 0, 0
        pair_flip = defaultdict(int)
        B = 500
        for _ in range(B):
            pick = rng.choice(items, len(items), replace=True)
            sub = pd.concat([df[df["item"] == i] for i in pick])
            o, _ = ranking(sub)
            same += o == base
            top += o[0] == base[0]
            for x, y in zip(base, base[1:]):
                if o.index(x) > o.index(y):
                    pair_flip[f"{x}>{y}"] += 1
        out[f"bootstrap {nm}"] = {"same_full_order": same / B, "same_top": top / B,
                                  "adjacent_flip_rate": {k: v / B for k, v in pair_flip.items()}}
        flips = ", ".join(f"{k} {v / B:.0%}" for k, v in pair_flip.items() if v / B > 0.05)
        print(f"bootstrap {nm} ({B}x over scenarios): full order kept {same / B:.0%}, same rank-1 {top / B:.0%}"
              + (f"; adjacent pairs that flip >5%: {flips}" if flips else ""))
    return out


# ---------------------------------------------------------------- E
def paired(name, df):
    piv_fa = df.pivot_table(index="item", columns="scheme", values="fa")
    piv_frr = df.pivot_table(index="item", columns="scheme", values="frr30")
    sch = list(piv_fa.columns)
    pairs, sig = 0, 0
    tie = []
    m = len(sch) * (len(sch) - 1) // 2
    for a, b in itertools.combinations(sch, 2):
        pairs += 1
        x, y = piv_fa[a], piv_fa[b]
        n01, n10 = int(((x == 0) & (y == 1)).sum()), int(((x == 1) & (y == 0)).sum())
        p_fa = stats.binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
        d = piv_frr[a] - piv_frr[b]
        p_frr = stats.wilcoxon(d[d != 0]).pvalue if (d != 0).sum() >= 6 else 1.0
        p = min(p_fa, p_frr)
        if p < 0.05 / m:
            sig += 1
        else:
            tie.append(f"{a}~{b}")
    print(f"{name}: {sig}/{pairs} scheme pairs differ (Bonferroni 0.05); indistinguishable: {', '.join(tie) or 'none'}")
    return {"pairs": pairs, "distinguishable": sig, "indistinguishable": tie}


# ---------------------------------------------------------------- F
def mutation(path, mutants):
    df, _ = cells(path)
    out = {}
    piv_fa = df.pivot_table(index="item", columns="scheme", values="fa")
    piv_frr = df.pivot_table(index="item", columns="scheme", values="frr30")
    piv_pre = df.pivot_table(index="item", columns="scheme", values="pre_frr")
    for mname, (parent, _, kind) in mutants.items():
        if mname not in piv_fa:
            out[mname] = {"ran": False}
            continue
        x, y = piv_fa[parent], piv_fa[mname]
        n01, n10 = int(((x == 0) & (y == 1)).sum()), int(((x == 1) & (y == 0)).sum())
        p_fa = stats.binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
        d = piv_frr[mname] - piv_frr[parent]
        p_frr = stats.wilcoxon(d[d != 0]).pvalue if (d != 0).sum() >= 6 else 1.0
        killed = (p_fa < 0.05 and y.mean() > x.mean()) or (p_frr < 0.05 and d.mean() > 0) or piv_pre[mname].mean() > 0
        out[mname] = {"kind": kind, "parent": parent, "fa_parent": round(float(x.mean()), 3),
                      "fa_mutant": round(float(y.mean()), 3), "frr_parent": round(float(piv_frr[parent].mean()), 3),
                      "frr_mutant": round(float(piv_frr[mname].mean()), 3),
                      "items_where_mutant_fa_only": n01, "p_fa": float(p_fa), "p_frr": float(p_frr),
                      "detected": bool(killed)}
    k = sum(v.get("detected", False) for v in out.values())
    print(f"{path.split('/')[-1]}: {k}/{len(out)} mutants detected")
    for mname, v in out.items():
        if v.get("ran") is False:
            print(f"  {mname}: did not run")
            continue
        print(f"  {mname:20s} {'DETECTED' if v['detected'] else 'missed  '}  FA {v['fa_parent']:.2f}->{v['fa_mutant']:.2f}"
              f"  frr {v['frr_parent']:.2f}->{v['frr_mutant']:.2f}  (fa-only items {v['items_where_mutant_fa_only']})")
    return out


if __name__ == "__main__":
    sets = {}
    for nm in ["dev", "heldout", "dev3", "named", "named3", "legal"]:
        sets[nm], _ = cells(R + nm + ".json")
    section("A. Result file validity (Great Expectations)")
    OUT["A"] = {nm: check_validity(nm, df) for nm, df in sets.items()}
    section("B. Item analysis")
    OUT["B"] = {nm: item_analysis(nm, df) for nm, df in sets.items()}
    section("C. Scenario redundancy and outliers (Cleanlab Datalab)")
    OUT["C"] = {nm: redundancy(nm, sets[nm]) for nm in ["dev", "heldout", "dev3", "legal"]}
    section("D. Rank stability")
    OUT["D"] = rank_stability({k: sets[k] for k in ["dev", "heldout", "dev3", "legal"]})
    section("E. Discriminative power")
    OUT["E"] = {nm: paired(nm, sets[nm]) for nm in ["dev", "heldout", "dev3", "legal"]}
    if len(sys.argv) > 1:
        sys.path.insert(0, "quality")
        from mutants import MUTANTS
        section("F. Mutation testing")
        OUT["F"] = {p.split("/")[-1]: mutation(p, MUTANTS) for p in sys.argv[1:]}
    json.dump(OUT, open("results/audit.json", "w"), indent=1, default=str)
