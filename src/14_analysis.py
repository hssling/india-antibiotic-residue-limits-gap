"""Gap measures and synthesis (analysis plan section 4; deviations D3-D10).

Inputs : data_local/final/studies_checked*.csv, data_local/final/results_checked*.csv (database, citation and grey arms),
         regulatory/fssai_status_lookup.csv, regulatory/study_periods.csv, regulatory/comparator_lookup.csv,
         regulatory/who_mia_map.csv
Outputs (local until publication): data_local/outputs/gap_pairs.csv, gap_summary.json, study_estimates.csv,
         meta_by_food.csv, subgroups.csv, sensitivity.csv

1. Regulatory coverage of detections. Each detected drug x food pair is classified by its FSSAI status in the period in
   which the samples were collected (regulatory/study_periods.csv; one rule for all studies, D10): tolerance /
   prohibited / prohibited in seafood processing units (2011 text) / not listed. P0 (before 5 Aug 2011) predates the
   regulations and is reported separately. Studies whose period is uncertain are evaluated in each possible period and
   kept out of the primary measure. Detected = positives, above-limit counts or concentrations reported; drugs named as
   detected without a count enter through a quoted allow-list; class-level detections count when every member of the
   class has the same status (D9).
2. Prohibited substances: pairs and studies, with the study's data-integrity flags.
3. Prevalence by food: one estimate per study x food (the study's 'all' row when it has one; otherwise row blocks are
   summed; one muscle tissue for poultry). Random-effects meta-analysis of logit proportions (Paule-Mandel; 0.5
   continuity correction only for 0 or n), Clopper-Pearson CIs for single studies, I-squared and 95% prediction
   intervals; pooled only when at least 3 studies contribute. Exceedance is pooled from confirmatory methods only and is
   labelled 'above the authors' benchmark', stratified by whether that benchmark is FSSAI.
4. Subgroups (setting, period) and sensitivity analyses (plan section 4 and D10), including a binomial GLMM.
Export-evidence records are excluded from all pooled estimates.

Usage:  python -X utf8 -I src/14_analysis.py
"""
import json
import os
import re

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.meta_analysis import combine_effects
from statsmodels.stats.proportion import proportion_confint

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIN = os.path.join(REPO, "data_local", "final")
if not os.path.isdir(FIN):                      # public release: the quote-free dataset in data/extracted/
    FIN = os.path.join(REPO, "data", "extracted")
OUT = os.path.join(REPO, "data_local", "outputs")
MIN_K = 3
# drugs named as detected without any count or concentration (D10): row_id -> verbatim source text
STATED_DETECTIONS = {"G01-40": "Oxy-tetracycline was the main antibiotic detected (FSSAI NMQS 2018 report)"}
CLASS_MEMBERS = {
    "tetracyclines": ["tetracycline", "oxytetracycline", "chlortetracycline", "doxycycline"],
    "fluoroquinolones": ["enrofloxacin", "ciprofloxacin", "norfloxacin", "ofloxacin", "levofloxacin", "danofloxacin",
                         "difloxacin", "marbofloxacin", "sarafloxacin"],
    "quinolones": ["enrofloxacin", "ciprofloxacin", "norfloxacin", "ofloxacin", "danofloxacin", "difloxacin",
                   "marbofloxacin", "sarafloxacin", "flumequine", "oxolinic acid", "nalidixic acid"],
    "sulfonamides": ["sulfadiazine", "sulfamethazine", "sulfamethoxazole", "sulfathiazole", "sulfaquinoxaline",
                     "sulfaclozine", "sulfachlorpyridazine", "sulfadoxine", "sulfamerazine", "sulfadimethoxine"],
    "aminoglycosides": ["streptomycin", "dihydrostreptomycin", "gentamicin", "neomycin", "kanamycin", "apramycin"],
    "macrolides": ["erythromycin", "tylosin", "tilmicosin", "spiramycin", "azithromycin"],
    "amphenicols": ["chloramphenicol", "florfenicol", "thiamphenicol"],
    "nitrofurans": ["furazolidone", "nitrofurazone", "furaltadone", "nitrofurantoin"],
    "nitroimidazoles": ["metronidazole", "dimetridazole", "ronidazole", "ipronidazole"],
    "beta-lactams": ["amoxicillin", "ampicillin", "benzylpenicillin", "cloxacillin", "ceftiofur", "cefalexin", "cefapirin"],
    "polymyxins": ["colistin"],
}
WHO_BY_CLASS = {"tetracyclines": "HIA", "sulfonamides": "HIA", "diaminopyrimidines": "HIA", "fluoroquinolones": "HPCIA",
                "quinolones": "HPCIA", "aminoglycosides": "CIA", "amphenicols": "HIA", "nitrofurans": "IA",
                "nitroimidazoles": "HIA", "macrolides": "CIA", "polymyxins": "HPCIA"}
INTEGRITY_FLAGGED = ["R0334", "R0271"]       # D10: implausible values / conflicting sample size


def truthy(s):
    return s.astype(str).str.lower().isin(["true", "1", "yes"])


def num(s):
    return pd.to_numeric(s, errors="coerce")


def load():
    S = pd.read_csv(os.path.join(FIN, "studies_checked.csv"), dtype=str)
    R = pd.read_csv(os.path.join(FIN, "results_checked.csv"), dtype=str)
    S["search_arm"], R["search_arm"] = "database", "database"
    r2s, r2r = os.path.join(FIN, "studies_checked_round2.csv"), os.path.join(FIN, "results_checked_round2.csv")
    if os.path.exists(r2s):
        S2, R2 = pd.read_csv(r2s, dtype=str), pd.read_csv(r2r, dtype=str)
        S2["search_arm"] = S2["record_id"].str[0].map({"C": "citation", "G": "grey"})
        R2["search_arm"] = R2["record_id"].str[0].map({"C": "citation", "G": "grey"})
        S, R = pd.concat([S, S2], ignore_index=True), pd.concat([R, R2], ignore_index=True)
    P = pd.read_csv(os.path.join(REPO, "regulatory", "study_periods.csv"), dtype=str)
    missing = set(S["record_id"]) - set(P["record_id"])
    if missing:
        raise SystemExit(f"no period assignment for {sorted(missing)}")
    S = S.merge(P[["record_id", "periods", "certain"]], on="record_id", how="left")
    S["period_certain"] = S["certain"].str.upper().eq("TRUE")
    R = R.merge(S[["record_id", "evidence_type", "periods", "period_certain", "basis", "related_records"]], on="record_id", how="left")
    for c in ("n_tested", "n_positive", "n_above_limit", "conc_mean", "conc_max"):
        R[c] = num(R[c])
    R["food"] = R["food_cat"].replace({"milk_product": "milk"})
    return S, R


def periods(p):
    return str(p).split(";")


def detected_mask(d):
    return ((d["n_positive"] > 0) | (d["n_above_limit"] > 0) | (d["conc_mean"] > 0) | (d["conc_max"] > 0)
            | d["row_id"].isin(list(STATED_DETECTIONS)))


def gap_pairs(R, L):
    look = L.set_index(["period", "drug_inn", "food_cat"])[["status", "limit_mg_kg", "basis"]]

    def st(p, drug, food):
        if p == "P0":
            return ("pre-regulation (P0)", None, "")
        k = (p, drug, food)
        return tuple(look.loc[k]) if k in look.index else ("not listed", None, "")

    base = R[truthy(R["use_detection_pair"])].copy()
    d = base[(base["level"] == "drug") & base["drug_inn"].notna()]
    d = d[detected_mask(d)].assign(lookup_drug=lambda x: x["drug_inn"], class_level=False)
    c = base[(base["level"] == "class") & base["drug_class"].isin(list(CLASS_MEMBERS))]
    c = c[detected_mask(c)]
    keep = []
    for _, r in c.iterrows():                                   # D9: uniform status across all members
        mem = CLASS_MEMBERS[r["drug_class"]]
        if all(len({st(p, m, r["food"])[0] for m in mem}) == 1 for p in periods(r["periods"])):
            keep.append(r.to_dict() | {"lookup_drug": mem[0], "class_level": True,
                                       "drug_inn": f"{r['drug_class']} (class)"})
    d = pd.concat([d, pd.DataFrame(keep)], ignore_index=True) if keep else d
    rows = []
    for _, r in d.iterrows():
        ps = periods(r["periods"])
        for p in ps:
            s_, lim, bas = st(p, r["lookup_drug"], r["food"])
            rows.append({"record_id": r["record_id"], "row_id": r["row_id"], "evidence_type": r["evidence_type"],
                         "class_level": r["class_level"], "lookup_drug": r["lookup_drug"], "drug_inn": r["drug_inn"],
                         "drug_class": r["drug_class"], "food": r["food"], "period": p,
                         "period_uncertain": not bool(r["period_certain"]), "status": s_, "fssai_limit_mg_kg": lim,
                         "fssai_basis": bas})
    G = pd.DataFrame(rows).drop_duplicates(["record_id", "drug_inn", "food", "period"]).copy()
    C = pd.read_csv(os.path.join(REPO, "regulatory", "comparator_lookup.csv"))[
        ["drug_inn", "food_cat", "codex_status", "codex_mrl", "eu_status", "eu_mrl"]]
    G = G.merge(C.rename(columns={"food_cat": "food", "drug_inn": "lookup_drug"}), how="left", on=["lookup_drug", "food"])
    G["codex_status"] = G["codex_status"].fillna("no Codex MRL")
    G["eu_status"] = G["eu_status"].fillna("not authorised")
    W = pd.read_csv(os.path.join(REPO, "regulatory", "who_mia_map.csv"))[["drug_inn", "who_category"]]
    G = G.merge(W.rename(columns={"drug_inn": "lookup_drug"}), how="left", on="lookup_drug")
    G["who_category"] = G["who_category"].fillna(G["drug_class"].map(WHO_BY_CLASS))
    G["integrity_flagged"] = G["record_id"].isin(INTEGRITY_FLAGGED)
    return G


def pooled(df, k_col, n_col, min_k=1):
    df = df[(df[n_col] > 0) & df[k_col].notna()].copy()
    if df.empty or len(df) < min_k:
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
    res = combine_effects(y, v, method_re="iterated")           # 'iterated' = Paule-Mandel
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


MUSCLE = re.compile(r"muscle|breast|thigh|leg|meat", re.I)
TISSUE = re.compile(r"liver|kidney|fat|muscle|breast|thigh|leg|gizzard", re.I)


def fssai_only(src):
    s = str(src or "").lower()
    return "fssai" in s and not any(t in s for t in ("|", ";", " and ", "eu", "codex", "fda", "jecfa", "kit", "other", "eic"))


def pick(g):
    """Choose one row from a block: the 'any' row if present, else the drug/class row with most positives."""
    a = g[g["level"] == "any"]
    if len(a):
        r, basis = a.iloc[0], "any"
    else:
        r, basis = g.sort_values("n_positive", ascending=False, na_position="last").iloc[0], "max_single_drug_lower_bound"
    nab = r["n_above_limit"] if basis == "any" else (g["n_above_limit"].max() if g["n_above_limit"].notna().any() else np.nan)
    contrib = g if basis != "any" else g[g["level"] == "any"]
    contrib = contrib[contrib["n_above_limit"].notna()]
    lsrc = "; ".join(sorted(set(contrib["limit_source"].dropna().astype(str))))
    fs_ok = len(contrib) > 0 and all(fssai_only(x) for x in contrib["limit_source"])
    return r, basis, nab, lsrc, fs_ok


def study_estimates(R):
    """One estimate per study x food (D10): the 'all' row when it exists, otherwise row blocks summed."""
    d = R[truthy(R["use_prevalence"]) & (R["evidence_type"] != "export_evidence") & R["n_tested"].notna()].copy()
    d["sub"] = d["subgroup"].fillna("all").astype(str)
    out = []
    for (rid, food), g in d.groupby(["record_id", "food"]):
        allrows = g[g["sub"].str.lower().str.startswith("all")]
        if food == "poultry_meat" and g["sub"].str.contains(TISSUE).any() and not len(allrows):
            mus = g[g["sub"].str.contains(MUSCLE) | g["food_detail"].fillna("").str.contains(r"muscle|breast", case=False)]
            mus = mus[~mus["food_detail"].fillna("").str.contains(r"liver|kidney|offal|fat", case=False)]
            first = mus.groupby("sub")["n_tested"].max().sort_values(ascending=False).index[:1]
            g, rule = mus[mus["sub"].isin(first)], "one muscle tissue"
        elif len(allrows):
            g, rule = allrows, "all-sample row"
        else:
            rule = "blocks summed"
        blocks = []
        for _, b in g.groupby(["sub", g["species"].fillna(""), g["n_tested"]]):
            if rid == "C0366" and b["drug_inn"].notna().sum() + b["drug_class"].notna().sum() <= 2 and b["n_tested"].iloc[0] == 11:
                continue                                       # D11.8: single-drug block, not an any-antibiotic denominator
            r, basis, nab, lsrc, fs_ok = pick(b)
            blocks.append({"n_tested": r["n_tested"], "n_positive": r["n_positive"], "n_above_limit": nab,
                           "basis": basis, "method": r["method_type"], "lsrc": lsrc, "fs_ok": fs_ok})
        B = pd.DataFrame(blocks)
        if rule != "blocks summed":
            B = B.sort_values("n_tested", ascending=False).head(1)
        lsrc = "; ".join(sorted(set(";".join(B["lsrc"].dropna().astype(str)).split(";")) - {"", "nan"}))
        out.append({"record_id": rid, "food": food, "rule": rule, "n_blocks": len(B),
                    "n_tested": B["n_tested"].sum(), "n_positive": B["n_positive"].sum(min_count=len(B)),
                    "n_above_limit": B["n_above_limit"].sum(min_count=len(B)),
                    "basis_row": ";".join(sorted(set(B["basis"]))),
                    "method_type": "confirmatory" if (B["method"] == "confirmatory").all() else
                    ("screening" if (B["method"] == "screening").all() else "mixed/unknown"),
                    "limit_source": lsrc, "fssai_rows_ok": bool(B["fs_ok"].all())})
    A = pd.DataFrame(out)
    # D11.4: FSSAI benchmark only if every contributing row names FSSAI alone, the period is certain, and FSSAI had a
    # limit for each contributing drug-food row in that period
    per = R.drop_duplicates("record_id").set_index("record_id")
    L = pd.read_csv(os.path.join(REPO, "regulatory", "fssai_status_lookup.csv")).set_index(["period", "drug_inn", "food_cat"])["status"]
    ok = []
    for _, a in A.iterrows():
        cert = bool(per.loc[a["record_id"], "period_certain"])
        p = str(per.loc[a["record_id"], "periods"])
        rows = R[(R["record_id"] == a["record_id"]) & (R["food"] == a["food"]) & (R["level"] == "drug") & R["n_above_limit"].notna()]
        lim_ok = all((p, d, f) in L.index and L.loc[(p, d, f)] == "tolerance" for d, f in zip(rows["drug_inn"], rows["food_cat"]))
        ok.append(bool(a["fssai_rows_ok"] and cert and p != "P0" and lim_ok))
    A["benchmark_fssai"] = ok
    return A


def setting3(s):
    """D11.3: 'not reported' first; then farm-level vs retail/market; otherwise mixed/other."""
    s = str(s or "").lower()
    if s.startswith("not reported") or not s:
        return "mixed/other"
    farm = re.search(r"farm|collection|producer|individual|apiar", s)
    retail = re.search(r"retail|market|shop|vendor|outlet|supermarket|booth", s)
    if farm and not retail:
        return "farm"
    if retail and not farm:
        return "retail/market"
    return "mixed/other"


def glmm_sensitivity(A, food):
    """Binomial GLMM (random intercept per study) fitted by MAP/Laplace (fit_map, D11.1); returns the pooled proportion at
    the posterior mode with a Laplace-approximate 95% interval (mode +/- 1.96 SD, back-transformed) (D13.4)."""
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
    g = A[(A["food"] == food) & A["n_positive"].notna() & (A["n_tested"] > 0)]
    if len(g) < MIN_K:
        return None
    rows = []
    for i, r in enumerate(g.itertuples()):
        k, n = int(r.n_positive), int(r.n_tested)
        rows += [{"y": 1, "study": i}] * k + [{"y": 0, "study": i}] * (n - k)
    D = pd.DataFrame(rows)
    m = BinomialBayesMixedGLM.from_formula("y ~ 1", {"study": "0 + C(study)"}, D).fit_map()   # D11.1: MAP/Laplace
    b, sd = float(m.fe_mean[0]), float(m.fe_sd[0])
    ex = lambda z: float(1 / (1 + np.exp(-z)))  # noqa: E731
    # D13.5: the optimiser differs between runs in the 6th decimal; 4 decimals keep the output byte-reproducible
    return {"pooled": round(ex(b), 4), "lo": round(ex(b - 1.96 * sd), 4), "hi": round(ex(b + 1.96 * sd), 4), "k_studies": len(g)}


def meta_by_food(A, label, min_k=MIN_K):
    rows = []
    for food, g in A.groupby("food"):
        p = pooled(g, "n_positive", "n_tested", min_k)
        if p:
            rows.append({"food": food, "subset": label, "measure": "positive", **p})
        conf = g[g["method_type"] == "confirmatory"]
        p = pooled(conf, "n_above_limit", "n_tested", min_k)
        if p:
            rows.append({"food": food, "subset": label, "measure": "above_authors_benchmark_confirmatory", **p})
        p = pooled(conf[conf["benchmark_fssai"]], "n_above_limit", "n_tested", min_k)
        if p:
            rows.append({"food": food, "subset": label, "measure": "above_FSSAI_benchmark_confirmatory", **p})
    return rows


def coverage_summary(G, label):
    surv = G[(G["evidence_type"] != "export_evidence") & ~G["period_uncertain"] & (G["period"] != "P0")]
    pairs = surv.drop_duplicates(["drug_inn", "food"])          # distinct drug x food pairs (status at first period seen)
    stud = surv.groupby("record_id")["status"].apply(set)
    return {"label": label, "study_pairs": int(len(surv)), "status_study_pairs": surv["status"].value_counts().to_dict(),
            "distinct_drug_food_pairs": int(len(pairs)),
            "status_distinct_pairs": surv.groupby(["drug_inn", "food"])["status"].agg(lambda s: "/".join(sorted(set(s))))
            .value_counts().to_dict(),
            "studies": int(len(stud)),
            "studies_with_not_listed_detection": int(sum("not listed" in s for s in stud)),
            "studies_with_prohibited_detection": sorted(surv.loc[surv["status"] == "prohibited", "record_id"].unique())}


def main():
    os.makedirs(OUT, exist_ok=True)
    S, R = load()
    L = pd.read_csv(os.path.join(REPO, "regulatory", "fssai_status_lookup.csv"))
    G = gap_pairs(R, L)
    G.to_csv(os.path.join(OUT, "gap_pairs.csv"), index=False)
    surv = G[(G["evidence_type"] != "export_evidence") & ~G["period_uncertain"] & (G["period"] != "P0")]
    summ = {
        "coverage_primary": coverage_summary(G, "primary (certain periods, P1a-P4)"),
        "coverage_excluding_integrity_flagged": coverage_summary(G[~G["integrity_flagged"]], "excluding R0334, R0271"),
        "coverage_G01_in_P1b": coverage_summary(gap_pairs(R.assign(periods=R["periods"].where(R["record_id"] != "G01", "P1b")), L),
                                                "G01 assigned to P1b"),
        "coverage_uncertain_periods_each": G[(G["evidence_type"] != "export_evidence") & G["period_uncertain"]]
        .groupby(["period", "status"]).size().unstack(fill_value=0).to_dict("index"),
        "p0_pairs": G[G["period"] == "P0"][["record_id", "drug_inn", "food"]].drop_duplicates().to_dict("records"),
        "status_by_food": surv.groupby(["food", "status"]).size().unstack(fill_value=0).to_dict("index"),
        "status_by_period": surv.groupby(["period", "status"]).size().unstack(fill_value=0).to_dict("index"),
        "prohibited_pairs": surv.loc[surv["status"] == "prohibited", ["record_id", "drug_inn", "food", "period",
                                                                     "integrity_flagged"]].to_dict("records"),
        "who_category_of_detected_pairs": surv["who_category"].fillna("unclassified").value_counts().to_dict(),
        "not_listed_with_codex_or_eu_mrl": int(((surv["status"] == "not listed")
                                                & ((surv["codex_status"] == "MRL") | (surv["eu_status"] == "MRL"))).sum()),
        "not_listed_hpcia_cia": surv.loc[(surv["status"] == "not listed") & surv["who_category"].isin(["HPCIA", "CIA"])]
        .groupby(["drug_inn", "food"])["record_id"].apply(lambda s: sorted(set(s))).reset_index().to_dict("records"),
    }
    A = study_estimates(R)
    A.to_csv(os.path.join(OUT, "study_estimates.csv"), index=False)
    M = pd.DataFrame(meta_by_food(A, "all"))
    M.to_csv(os.path.join(OUT, "meta_by_food.csv"), index=False)

    # planned subgroups (positive): setting and period (certain periods only)
    st = S.set_index("record_id")
    A["setting3"] = A["record_id"].map(st["setting"]).fillna("").str.lower().map(setting3)
    A["period1"] = A["record_id"].map(st["periods"])
    A["period_certain"] = A["record_id"].map(st["period_certain"])
    sub = []
    for var in ("setting3", "period1"):
        base = A if var == "setting3" else A[A["period_certain"]]
        for (food, lev), g in base.groupby(["food", var]):
            p = pooled(g, "n_positive", "n_tested", MIN_K)
            if p:
                sub.append({"subgroup_var": var, "food": food, "level": lev, **p})
    pd.DataFrame(sub).to_csv(os.path.join(OUT, "subgroups.csv"), index=False)

    # sensitivity analyses
    sens = []
    flags = st
    q = S.set_index("record_id")
    low_rob = q.index[(q["Q5_rating"] == "yes") & (q["Q6_rating"] == "yes") & ((q["Q1_rating"] == "yes") | (q["Q2_rating"] == "yes"))]
    study_level = {
        "exclude_abstract_only": flags.index[flags["sens_abstract_only"].astype(str) == "True"],
        "exclude_location_inferred": flags.index[flags["sens_location_inferred"].astype(str) == "True"],
        "exclude_preprint": flags.index[flags["sens_preprint"].astype(str) == "True"],
        "related_group_keep_R0070_only": ["R0033", "R0037"],
        "exclude_integrity_flagged_R0334_R0271": INTEGRITY_FLAGGED,
        "exclude_C0366": ["C0366"],
        "exclude_treated_animals_C0412": ["C0412"],
        "exclude_n_lt_20": A.loc[A["n_tested"] < 20, "record_id"],
        "exclude_lower_bound_estimates": A.loc[A["basis_row"].str.contains("lower_bound"), "record_id"],
        "low_risk_of_bias_only": [r for r in A["record_id"] if r not in set(low_rob)],
        "database_arm_only": A.loc[~A["record_id"].str.startswith("R"), "record_id"],
        "exclude_grey_literature": A.loc[A["record_id"].str.startswith("G"), "record_id"],
    }
    for name, drop in study_level.items():
        for r in meta_by_food(A[~A["record_id"].isin(list(drop))], name):
            sens.append({"analysis": name, **r})
    for r in meta_by_food(A[A["method_type"] == "confirmatory"], "confirmatory_methods_only"):
        sens.append({"analysis": "confirmatory_methods_only", **r})
    for food in ("milk", "poultry_meat", "eggs", "honey"):
        g = glmm_sensitivity(A, food)
        if g:
            sens.append({"analysis": "binomial_GLMM", "food": food, "measure": "positive", **g})
    pd.DataFrame(sens).to_csv(os.path.join(OUT, "sensitivity.csv"), index=False)
    summ["meta_primary"] = M[["food", "measure", "k_studies", "n", "pooled", "lo", "hi", "i2", "pi_lo", "pi_hi"]].round(3).to_dict("records")
    summ["foods_not_pooled"] = {f: g[["record_id", "n_tested", "n_positive", "n_above_limit"]].to_dict("records")
                                for f, g in A.groupby("food") if g["n_positive"].notna().sum() < MIN_K}
    summ["export_evidence"] = G[G["evidence_type"] == "export_evidence"][["record_id", "drug_inn", "food", "status"]].to_dict("records")
    json.dump(summ, open(os.path.join(OUT, "gap_summary.json"), "w"), indent=1, default=str)
    print(json.dumps({k: summ[k] for k in ("coverage_primary", "coverage_excluding_integrity_flagged",
                                           "who_category_of_detected_pairs", "not_listed_with_codex_or_eu_mrl")}, indent=1, default=str))
    print(M[["food", "measure", "k_studies", "n", "pooled", "lo", "hi", "i2", "pi_lo", "pi_hi"]].round(3).to_string())


if __name__ == "__main__":
    main()
