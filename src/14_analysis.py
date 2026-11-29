"""Gap measures and synthesis (analysis plan section 4; deviations D3-D7).

Inputs : data_local/final/studies_checked.csv, data_local/final/results_checked.csv, regulatory/fssai_status_lookup.csv
Outputs: data_local/outputs/ (kept local until publication): gap_pairs.csv, gap_summary.json, meta_prevalence.csv,
         meta_exceedance.csv, sensitivity.csv

1. Regulatory coverage of detections: each detected drug x food pair (drug-level rows, use_detection_pair) is looked up
   in the FSSAI status for the period in which the samples were collected: tolerance / prohibited / not listed.
   Studies whose period is uncertain between two periods are evaluated in both (reported as a sensitivity analysis).
2. Prohibited substances: studies and pairs with detections of substances prohibited at the time of sampling.
3. Prevalence and exceedance by food: one estimate per study x food x subgroup. The 'any antibiotic' row is used where
   reported; otherwise the drug row with the most positives (a lower bound, flagged). Random-effects meta-analysis of
   logit proportions (Paule-Mandel tau-squared, 0.5 continuity correction for 0 or n), Clopper-Pearson CIs for single
   studies, I-squared and 95% prediction intervals. Screening-only results are reported separately from confirmatory.
4. Time: the same summaries by period.
Export-evidence records are excluded from all pooled estimates and summarised separately.

Usage:  python -X utf8 -I src/14_analysis.py
"""
import json
import os

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.meta_analysis import combine_effects
from statsmodels.stats.proportion import proportion_confint

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIN = os.path.join(REPO, "data_local", "final")
OUT = os.path.join(REPO, "data_local", "outputs")


def truthy(s):
    return s.astype(str).str.lower().isin(["true", "1", "yes"])


def num(s):
    return pd.to_numeric(s, errors="coerce")


def load():
    S = pd.read_csv(os.path.join(FIN, "studies_checked.csv"), dtype=str)
    R = pd.read_csv(os.path.join(FIN, "results_checked.csv"), dtype=str)
    S["search_arm"], R["search_arm"] = "database", "database"
    r2s, r2r = os.path.join(FIN, "studies_checked_round2.csv"), os.path.join(FIN, "results_checked_round2.csv")
    if os.path.exists(r2s):                                   # citation-search and grey-literature records (round 2)
        S2, R2 = pd.read_csv(r2s, dtype=str), pd.read_csv(r2r, dtype=str)
        S2["search_arm"] = S2["record_id"].str[0].map({"C": "citation", "G": "grey"})
        R2["search_arm"] = R2["record_id"].str[0].map({"C": "citation", "G": "grey"})
        S, R = pd.concat([S, S2], ignore_index=True), pd.concat([R, R2], ignore_index=True)
    R = R.merge(S[["record_id", "evidence_type", "sampling_period_assigned", "basis"]], on="record_id", how="left")
    for c in ("n_tested", "n_positive", "n_above_limit", "conc_mean", "conc_max"):
        R[c] = num(R[c])
    R["food"] = R["food_cat"].replace({"milk_product": "milk"})
    return S, R


def periods(p):
    return ["P1", "P2"] if str(p).startswith("unknown") else [p]


UNIFORM_CLASSES = {"nitrofurans": ["furazolidone", "nitrofurazone", "furaltadone", "nitrofurantoin"],
                   "nitroimidazoles": ["metronidazole", "dimetridazole", "ronidazole", "ipronidazole"]}


def gap_pairs(R, L):
    d = R[truthy(R["use_detection_pair"]) & (R["level"] == "drug") & R["drug_inn"].notna()].copy()
    # detected: positives counted, or samples above a limit, or concentrations reported; or (no counts or
    # concentrations at all) the source names the drug as detected - adjudicators set use_detection_pair only then
    no_data = d[["n_tested", "n_positive", "n_above_limit", "conc_mean", "conc_max"]].isna().all(axis=1)
    d["detected"] = ((d["n_positive"] > 0) | (d["n_above_limit"] > 0)
                     | (d["n_positive"].isna() & ((d["conc_mean"] > 0) | (d["conc_max"] > 0))) | no_data)
    d = d[d["detected"]]
    look = L.set_index(["period", "drug_inn", "food_cat"])[["status", "limit_mg_kg", "basis"]]
    # D9: class-level detections count when every member of the class has the same FSSAI status for that food and
    # period (nitrofurans, nitroimidazoles); quantified detections only (positives, above-limit counts or concentrations)
    c = R[truthy(R["use_detection_pair"]) & (R["level"] == "class") & R["drug_class"].isin(list(UNIFORM_CLASSES))].copy()
    c = c[(c["n_positive"] > 0) | (c["n_above_limit"] > 0) | (c["conc_mean"] > 0) | (c["conc_max"] > 0)]
    keep = []
    for _, r in c.iterrows():
        mem = UNIFORM_CLASSES[r["drug_class"]]
        ok = all(len({(look.loc[(p_, m, r["food"]), "status"] if (p_, m, r["food"]) in look.index else "not listed") for m in mem}) == 1
                 for p_ in periods(r["sampling_period_assigned"]))
        if ok:
            r = r.copy()
            r["drug_inn"] = mem[0]                       # status lookup via a member; reported as the class below
            r["class_level_pair"] = r["drug_class"]
            keep.append(r)
    if keep:
        d = pd.concat([d, pd.DataFrame(keep)], ignore_index=True)
    rows = []
    for _, r in d.iterrows():
        for p in periods(r["sampling_period_assigned"]):
            k = (p, r["drug_inn"], r["food"])
            st = look.loc[k] if k in look.index else None
            cls = r.get("class_level_pair") if isinstance(r.get("class_level_pair"), str) else None
            rows.append({"record_id": r["record_id"], "row_id": r["row_id"], "evidence_type": r["evidence_type"],
                         "class_level": bool(cls), "lookup_drug": r["drug_inn"],
                         "period": p, "period_uncertain": len(periods(r["sampling_period_assigned"])) > 1,
                         "drug_inn": (cls + " (class)") if cls else r["drug_inn"], "drug_class": r["drug_class"], "food": r["food"],
                         "status": st["status"] if st is not None else "not listed",
                         "fssai_limit_mg_kg": st["limit_mg_kg"] if st is not None else None,
                         "fssai_basis": st["basis"] if st is not None else ""})
    G = pd.DataFrame(rows)
    # one pair per study x drug x food x period (subgroups collapse)
    G = G.drop_duplicates(["record_id", "drug_inn", "food", "period"]).copy()
    C = pd.read_csv(os.path.join(REPO, "regulatory", "comparator_lookup.csv"))[
        ["drug_inn", "food_cat", "codex_status", "codex_mrl", "eu_status", "eu_mrl"]]
    G = G.merge(C.rename(columns={"food_cat": "food", "drug_inn": "lookup_drug"}), how="left", on=["lookup_drug", "food"])
    G["codex_status"] = G["codex_status"].fillna("no Codex MRL")
    G["eu_status"] = G["eu_status"].fillna("not authorised")
    W = pd.read_csv(os.path.join(REPO, "regulatory", "who_mia_map.csv"))[["drug_inn", "who_category"]]
    G = G.merge(W.rename(columns={"drug_inn": "lookup_drug"}), how="left", on="lookup_drug")
    by_class = {"tetracyclines": "HIA", "sulfonamides": "HIA", "diaminopyrimidines": "HIA", "fluoroquinolones": "HPCIA",
                "quinolones": "HPCIA", "aminoglycosides": "CIA", "amphenicols": "HIA", "nitrofurans": "IA",
                "nitroimidazoles": "HIA", "macrolides": "CIA", "polymyxins": "HPCIA"}       # WHO MIA 2024 class level
    G["who_category"] = G["who_category"].fillna(G["drug_class"].map(by_class))
    return G


def pooled(df, k_col, n_col):
    df = df[df[n_col] > 0].copy()
    if df.empty:
        return None
    x, n = df[k_col].to_numpy(float), df[n_col].to_numpy(float)
    if len(df) == 1:
        lo, hi = proportion_confint(x[0], n[0], method="beta")
        return {"k_studies": 1, "events": int(x[0]), "n": int(n[0]), "pooled": x[0] / n[0], "lo": lo, "hi": hi,
                "tau2": None, "i2": None, "pi_lo": None, "pi_hi": None}
    cc = ((x == 0) | (x == n)).astype(float) * 0.5
    xa, na = x + cc, n + 2 * cc
    y = np.log(xa / (na - xa))
    v = 1 / xa + 1 / (na - xa)
    res = combine_effects(y, v, method_re="iterated")
    sf = res.summary_frame()
    est, lo, hi = sf.loc["random effect", ["eff", "ci_low", "ci_upp"]]
    tau2 = float(res.tau2)
    se = float(sf.loc["random effect", "sd_eff"])
    k = len(df)
    tcrit = stats.t.ppf(0.975, k - 2) if k > 2 else np.nan
    pi = (est - tcrit * np.sqrt(tau2 + se ** 2), est + tcrit * np.sqrt(tau2 + se ** 2)) if k > 2 else (np.nan, np.nan)
    ex = lambda z: float(1 / (1 + np.exp(-z)))  # noqa: E731
    return {"k_studies": k, "events": int(x.sum()), "n": int(n.sum()), "pooled": ex(est), "lo": ex(lo), "hi": ex(hi),
            "tau2": tau2, "i2": max(0.0, float(res.i2)), "pi_lo": ex(pi[0]) if k > 2 else None, "pi_hi": ex(pi[1]) if k > 2 else None}


def study_estimates(R):
    """One row per study x food x subgroup: 'any' row if available, else the drug/class row with most positives."""
    d = R[truthy(R["use_prevalence"]) & (R["evidence_type"] != "export_evidence") & R["n_tested"].notna()].copy()
    out = []
    for (rid, food, sub), g in d.groupby(["record_id", "food", d["subgroup"].fillna("all")]):
        a = g[g["level"] == "any"]
        if len(a):
            r, basis = a.iloc[0], "any"
        else:
            g2 = g.sort_values("n_positive", ascending=False)
            r, basis = g2.iloc[0], "max_single_drug_lower_bound"
        nab = r["n_above_limit"]
        if basis != "any" and g["n_above_limit"].notna().any():          # exceedance: drug row with most samples above limit
            nab = g["n_above_limit"].max()
        out.append({"record_id": rid, "food": food, "subgroup": sub, "basis_row": basis, "row_id": r["row_id"],
                    "n_tested": r["n_tested"], "n_positive": r["n_positive"], "n_above_limit": nab,
                    "method_type": r["method_type"], "period": r["sampling_period_assigned"], "abstract": r["basis"] == "abstract"})
    E = pd.DataFrame(out)
    # one estimate per study x food: sum subgroups only when they partition the sample (subgroup rows), else 'all'
    agg = E.groupby(["record_id", "food"], as_index=False).agg(
        n_tested=("n_tested", "sum"), n_positive=("n_positive", lambda s: s.sum(min_count=1)),
        n_above_limit=("n_above_limit", lambda s: s.sum(min_count=1)), method_type=("method_type", "first"),
        period=("period", "first"), abstract=("abstract", "first"), basis_row=("basis_row", lambda s: ";".join(sorted(set(s)))),
        subgroups=("subgroup", lambda s: ";".join(sorted(set(s)))))
    return E, agg


def main():
    os.makedirs(OUT, exist_ok=True)
    S, R = load()
    L = pd.read_csv(os.path.join(REPO, "regulatory", "fssai_status_lookup.csv"))
    G = gap_pairs(R, L)
    G.to_csv(os.path.join(OUT, "gap_pairs.csv"), index=False)
    surv = G[(G["evidence_type"] != "export_evidence") & ~G["period_uncertain"]]
    surv_all = G[G["evidence_type"] != "export_evidence"]
    summ = {
        "detected_pairs_primary": int(len(surv)),
        "status_share_primary": surv["status"].value_counts().to_dict(),
        "status_by_food": surv.groupby(["food", "status"]).size().unstack(fill_value=0).to_dict("index"),
        "status_by_period": surv.groupby(["period", "status"]).size().unstack(fill_value=0).to_dict("index"),
        "studies_with_prohibited_detection": sorted(surv.loc[surv["status"] == "prohibited", "record_id"].unique()),
        "prohibited_pairs": surv.loc[surv["status"] == "prohibited", ["record_id", "drug_inn", "food", "period"]].to_dict("records"),
        "not_listed_drugs": surv.loc[surv["status"] == "not listed"].groupby(["drug_inn", "food"]).size().to_dict(),
        "who_category_of_detected_pairs": surv["who_category"].fillna("unclassified").value_counts().to_dict(),
        "not_listed_with_codex_or_eu_mrl": int(((surv["status"] == "not listed") & ((surv["codex_status"] == "MRL") | (surv["eu_status"] == "MRL"))).sum()),
        "not_listed_hpcia": sorted(set(surv.loc[(surv["status"] == "not listed") & (surv["who_category"] == "HPCIA"), "drug_inn"])),
        "uncertain_period_pairs": G[G["period_uncertain"]][["record_id", "drug_inn", "food", "period", "status"]].to_dict("records"),
    }
    summ["not_listed_drugs"] = {f"{k[0]}|{k[1]}": v for k, v in summ["not_listed_drugs"].items()}

    E, A = study_estimates(R)
    A.to_csv(os.path.join(OUT, "study_estimates.csv"), index=False)
    rows = []
    for food, g in A.groupby("food"):
        for label, gg in [("all", g), ("confirmatory", g[g["method_type"] == "confirmatory"]), ("screening", g[g["method_type"] == "screening"])]:
            p = pooled(gg.dropna(subset=["n_positive"]), "n_positive", "n_tested")
            if p:
                rows.append({"food": food, "subset": label, "measure": "positive", **p})
            ex = gg.dropna(subset=["n_above_limit"])
            p = pooled(ex, "n_above_limit", "n_tested")
            if p:
                rows.append({"food": food, "subset": label, "measure": "above_limit", **p})
    M = pd.DataFrame(rows)
    M.to_csv(os.path.join(OUT, "meta_by_food.csv"), index=False)

    sens = []
    flags = S.set_index("record_id")
    for name, drop in [("exclude_abstract_only", flags.index[flags["sens_abstract_only"].astype(str) == "True"]),
                       ("exclude_location_inferred", flags.index[flags["sens_location_inferred"].astype(str) == "True"]),
                       ("exclude_preprint", flags.index[flags["sens_preprint"].astype(str) == "True"]),
                       ("related_group_keep_R0070_only", ["R0033", "R0037"]),
                       ("exclude_n_lt_20", A.loc[A["n_tested"] < 20, "record_id"]),
                       ("exclude_lower_bound_rows", A.loc[A["basis_row"].str.contains("lower_bound"), "record_id"])]:
        g = A[~A["record_id"].isin(list(drop))]
        for food, gg in g.groupby("food"):
            p = pooled(gg.dropna(subset=["n_positive"]), "n_positive", "n_tested")
            if p:
                sens.append({"analysis": name, "food": food, "measure": "positive", **p})
    # row-level sensitivity analyses: re-derive study estimates after filtering result rows
    det = R["derived_min_gt0"].astype(str).eq("True") if "derived_min_gt0" in R else pd.Series(False, index=R.index)
    offal = R["food_detail"].fillna("").str.contains("offal|liver|kidney", case=False)
    for name, keep in [("exclude_C0366_derived_rows", ~det),
                       ("exclude_treated_animals_C0412", R["record_id"] != "C0412"),
                       ("exclude_offal_rows", ~offal),
                       ("database_arm_only", R["search_arm"] == "database"),
                       ("exclude_grey_literature", R["search_arm"] != "grey"),
                       ("confirmatory_rows_only", R["method_type"] == "confirmatory")]:
        _, A2 = study_estimates(R[keep])
        for food, gg in A2.groupby("food"):
            for meas, col in (("positive", "n_positive"), ("above_limit", "n_above_limit")):
                p = pooled(gg.dropna(subset=[col]), col, "n_tested")
                if p:
                    sens.append({"analysis": name, "food": food, "measure": meas, **p})
    pd.DataFrame(sens).to_csv(os.path.join(OUT, "sensitivity.csv"), index=False)
    summ["meta_primary"] = M[M["subset"] == "all"][["food", "measure", "k_studies", "n", "pooled", "lo", "hi", "i2"]].round(3).to_dict("records")
    summ["export_evidence"] = G[G["evidence_type"] == "export_evidence"][["record_id", "drug_inn", "food", "status"]].to_dict("records")
    json.dump(summ, open(os.path.join(OUT, "gap_summary.json"), "w"), indent=1, default=str)
    print(json.dumps({k: summ[k] for k in ("detected_pairs_primary", "status_share_primary", "status_by_period",
                                           "studies_with_prohibited_detection", "who_category_of_detected_pairs",
                                           "not_listed_with_codex_or_eu_mrl", "not_listed_hpcia")}, indent=1, default=str))
    print(M[M["subset"] == "all"][["food", "measure", "k_studies", "n", "pooled", "lo", "hi", "i2", "pi_lo", "pi_hi"]].round(3).to_string())


if __name__ == "__main__":
    main()
