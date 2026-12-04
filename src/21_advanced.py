"""Exploratory policy analyses A1-A6 (deviation D8; rules fixed before running).

Reuses load(), gap_pairs(), study_estimates() and pooled() from src/14_analysis.py.
Outputs (local until publication): data_local/outputs/advanced/*.csv and advanced_summary.json

Usage:  python -X utf8 -I src/21_advanced.py
"""
import importlib.util
import json
import os
import re

import numpy as np
import pandas as pd
from scipy import optimize, stats
from statsmodels.stats.proportion import proportion_confint

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "data_local", "outputs", "advanced")
_s = importlib.util.spec_from_file_location("an", os.path.join(HERE, "14_analysis.py"))
an = importlib.util.module_from_spec(_s)
_s.loader.exec_module(an)


def to_ugkg(v, unit):
    """Convert a concentration to ug/kg (D8 A2 rules); None if the unit is unknown or flagged implausible."""
    if v is None or pd.isna(v):
        return None
    u = str(unit or "").lower().replace(" ", "")
    if "implausib" in u or not u or u == "nan":
        return None
    if re.match(r"^(ng/g|ppb|µg/kg|ug/kg|ng/ml|µg/l|ug/l)", u):
        return float(v)
    if re.match(r"^(µg/g|ug/g|ppm|mg/kg|µg/ml|ug/ml|mg/l)", u):
        return float(v) * 1000
    return None


def a1_responsiveness(G, L):
    """Pairs detected in samples taken before the 2024 amendment (certain or uncertain P0-P2): status in each period."""
    PER = ("P1a", "P1b", "P2", "P3", "P4")
    pre = G[(G["evidence_type"] != "export_evidence") & G["period"].isin(["P0", "P1a", "P1b", "P2"])]
    look = L.set_index(["period", "drug_inn", "food_cat"])["status"].to_dict()
    lim = L.set_index(["period", "drug_inn", "food_cat"])["limit_mg_kg"].to_dict()
    rows = []
    for (d, f), g in pre.groupby(["drug_inn", "food"]):
        ld = g["lookup_drug"].iloc[0]                                   # D10: class pairs via a member drug
        cls = d.replace(" (class)", "") if d.endswith("(class)") else None
        if cls and cls in an.CLASS_MEMBERS:                              # D11.5: class uniform in each period, else mixed
            st = {}
            for p in PER:
                vals = {look.get((p, m, f), "not listed") for m in an.CLASS_MEMBERS[cls]}
                st[p] = vals.pop() if len(vals) == 1 else "mixed"
        else:
            st = {p: look.get((p, ld, f), "not listed") for p in PER}
        at = sorted(set(g["status"]))
        now = st["P4"]
        had_limit = "tolerance" in at or st["P2"] == "tolerance"
        if f == "honey" and now == "prohibited" and had_limit:
            l2, l3 = lim.get(("P2", ld, f)), lim.get(("P3", ld, f))
            chg = (f"limit {l2 * 1000:g} -> MRPL {l3 * 1000:g} ug/kg" if l2 and l3 and abs(l2 - l3) > 1e-12  # D15
                   else "limit unchanged" if l2 and l3 else "no numeric limit")
            traj = f"honey: use prohibited from 2025 ({chg})"
        elif "prohibited_processing_units" in at and now == "tolerance":
            traj = "processing-unit ban -> tolerance limit"
        elif had_limit and now == "not listed":
            traj = "coverage lost"
        elif set(at) <= {"pre-regulation (P0)"}:
            traj = "pre-regulation (P0) -> now " + now
        elif "not listed" in at and now in ("tolerance", "prohibited"):
            traj = "closed by " + ("prohibition" if now == "prohibited" else "tolerance limit")
        elif "not listed" in at and now == "not listed":
            traj = "still not listed"
        elif set(at) <= {"prohibited_processing_units", "pre-regulation (P0)"} and now == "not listed":
            traj = "processing-unit ban lapsed, now not listed"
        elif now == "prohibited" and "tolerance" in at:
            traj = "tolerance replaced by prohibition"
        else:
            traj = "unchanged (" + now + ")"
        rows.append({"drug_inn": d, "food": f, "studies_detecting": g["record_id"].nunique(),
                     "studies": ";".join(sorted(set(g["record_id"]))),
                     "any_period_uncertain": bool(g["period_uncertain"].any()),
                     "integrity_flagged_only": bool(g["integrity_flagged"].all()),
                     "status_at_sampling": "/".join(at), **{"status_" + p: st[p] for p in PER}, "trajectory": traj,
                     "who_category": g["who_category"].iloc[0]})
    T = pd.DataFrame(rows).sort_values(["trajectory", "studies_detecting"], ascending=[True, False])
    T.to_csv(os.path.join(OUT, "A1_responsiveness.csv"), index=False)
    return T


def a2_benchmarks(R, G, L):
    C = pd.read_csv(os.path.join(REPO, "regulatory", "comparator_lookup.csv"))
    look = L.set_index(["period", "drug_inn", "food_cat"])[["status", "limit_mg_kg"]].to_dict("index")
    cmp_ = C.set_index(["drug_inn", "food_cat"])[["codex_mrl", "eu_mrl", "eu_status"]].to_dict("index")
    d = R[an.truthy(R["use_detection_pair"]) & (R["level"] == "drug") & R["drug_inn"].notna()
          & (R["evidence_type"] != "export_evidence")].copy()
    d["max_ugkg"] = [to_ugkg(v, u) for v, u in zip(d["conc_max"], d["conc_unit"])]
    d = d[d["max_ugkg"].notna() & (d["max_ugkg"] > 0)]
    # D10: one pair per study x drug x food (maximum over subgroups/tissues), evaluated in each possible period
    d = d.sort_values("max_ugkg", ascending=False).drop_duplicates(["record_id", "drug_inn", "food"])
    rows = []
    for _, r in d.iterrows():
        for p in an.periods(r["periods"]):
            fs = look.get((p, r["drug_inn"], r["food"])) if p != "P0" else None
            f3 = look.get(("P3", r["drug_inn"], r["food"]))
            cc = cmp_.get((r["drug_inn"], r["food"]), {})
            b = {"fssai_at_sampling": fs["limit_mg_kg"] * 1000 if fs and pd.notna(fs["limit_mg_kg"]) else None,
                 "fssai_P3": f3["limit_mg_kg"] * 1000 if f3 and pd.notna(f3["limit_mg_kg"]) else None,
                 "codex": cc.get("codex_mrl") if pd.notna(cc.get("codex_mrl", np.nan)) else None,
                 "eu": cc.get("eu_mrl") if pd.notna(cc.get("eu_mrl", np.nan)) else None}
            ex = {k: (None if v is None else bool(r["max_ugkg"] > v)) for k, v in b.items()}
            verdicts = {v for v in ex.values() if v is not None}
            rows.append({"record_id": r["record_id"], "drug_inn": r["drug_inn"], "food": r["food"], "period": p,
                         "period_uncertain": not bool(r["period_certain"]), "max_ugkg": r["max_ugkg"],
                         **{"limit_" + k: v for k, v in b.items()}, **{"exceeds_" + k: v for k, v in ex.items()},
                         "benchmark_dependent": len(verdicts) > 1})
    A = pd.DataFrame(rows)
    A.to_csv(os.path.join(OUT, "A2_benchmarks.csv"), index=False)
    prim = A[~A["period_uncertain"]]
    summ = {"pairs_certain_period": len(prim), "rows_all_periods": len(A),
            "benchmark_dependent_certain": int(prim["benchmark_dependent"].sum()),
            "note": "EU enrofloxacin MRL is the sum of enrofloxacin and ciprofloxacin; lowest tissue limit within a food"}
    for k in ("fssai_at_sampling", "fssai_P3", "codex", "eu"):
        has = prim["limit_" + k].notna()
        summ[k] = {"pairs_with_benchmark": int(has.sum()), "max_exceeds": int(prim.loc[has, "exceeds_" + k].sum())}
    return A, summ


def pm_tau2(y, v, X):
    k, p = X.shape

    def q(t2):
        w = 1 / (v + t2)
        W = np.diag(w)
        b = np.linalg.solve(X.T @ W @ X, X.T @ W @ y)
        r = y - X @ b
        return float(r @ W @ r) - (k - p)
    if q(0) <= 0:
        return 0.0
    return optimize.brentq(q, 0, 100)


def metareg(df, cols):
    """Mixed-effects meta-regression on logit proportions, Paule-Mandel tau2, Knapp-Hartung SEs."""
    x, n = df["n_positive"].to_numpy(float), df["n_tested"].to_numpy(float)
    cc = ((x == 0) | (x == n)) * 0.5
    xa, na = x + cc, n + 2 * cc
    y = np.log(xa / (na - xa))
    v = 1 / xa + 1 / (na - xa)
    X = np.column_stack([np.ones(len(df))] + [df[c].to_numpy(float) for c in cols])
    k, p = X.shape
    t2 = pm_tau2(y, v, X)
    w = 1 / (v + t2)
    W = np.diag(w)
    XtWX = X.T @ W @ X
    b = np.linalg.solve(XtWX, X.T @ W @ y)
    r = y - X @ b
    s2 = max(1.0, float(r @ W @ r) / (k - p))           # Knapp-Hartung (truncated at 1)
    se = np.sqrt(np.diag(np.linalg.inv(XtWX)) * s2)
    tcrit = stats.t.ppf(0.975, k - p)
    out = []
    for i, name in enumerate(["intercept"] + cols):
        out.append({"term": name, "OR": float(np.exp(b[i])), "lo": float(np.exp(b[i] - tcrit * se[i])),
                    "hi": float(np.exp(b[i] + tcrit * se[i])), "p": float(2 * stats.t.sf(abs(b[i] / se[i]), k - p)),
                    "k": k, "tau2": t2})
    return out


def a3_metaregression(S, A):
    q = S.set_index("record_id").copy()
    qcols = [c for c in S.columns if re.match(r"Q[0-9]_rating", c)]
    q["quality_score"] = (q[qcols] == "yes").sum(axis=1)
    d = A.dropna(subset=["n_positive"]).copy()
    d = d[d["n_tested"] > 0]
    d["confirmatory"] = (d["method_type"] == "confirmatory").astype(int)
    d["milk"] = (d["food"] == "milk").astype(int)
    setting = d["record_id"].map(q["setting"]).fillna("").str.lower()
    farm = setting.str.contains(r"farm|collection|producer|individual|apiar") & ~setting.str.contains(r"retail|market|shop|vendor|outlet")
    retail = setting.str.contains(r"retail|market|shop|vendor|outlet|supermarket|booth")
    d["setting_retail_vs_farm"] = np.where(retail & ~farm, 1, np.where(farm, 0, np.nan))
    d["setting_mixed_vs_farm"] = np.where(~retail & ~farm, 1, np.where(farm, 0, np.nan))
    per = d["record_id"].map(q["periods"])
    cert = d["record_id"].map(q["period_certain"]).astype(bool)
    d["period_early"] = np.where(cert & per.isin(["P0", "P1a", "P1b"]), 1, np.where(cert, 0, np.nan))
    d["arm_db"] = d["record_id"].str.startswith("R").astype(int)
    d["quality_score"] = d["record_id"].map(q["quality_score"]).astype(float)
    res = []
    for c in ["confirmatory", "milk", "period_early", "setting_retail_vs_farm", "setting_mixed_vs_farm", "arm_db", "quality_score"]:
        dd = d.dropna(subset=[c])
        if dd[c].nunique() > 1 and len(dd) >= 10:
            for r in metareg(dd, [c]):
                if r["term"] != "intercept":
                    res.append({"model": "univariable", **r})
    mv = ["confirmatory", "milk", "period_early"]
    dd = d.dropna(subset=mv)
    if len(dd) >= 10 * (len(mv) + 1):
        for r in metareg(dd, mv):
            if r["term"] != "intercept":
                res.append({"model": "multivariable", **r})
    M = pd.DataFrame(res)
    M.to_csv(os.path.join(OUT, "A3_metaregression.csv"), index=False)
    return M, len(d)


def a4_panels(R):
    dom = R[(R["evidence_type"] != "export_evidence") & (((R["level"] == "drug") & R["drug_inn"].notna())
                                                       | ((R["level"] == "class") & R["drug_class"].notna()))].copy()
    dom["drug_inn"] = dom["drug_inn"].where(dom["level"] == "drug", dom["drug_class"] + " (class)")
    tested = dom[dom["n_tested"].notna() | dom["n_positive"].notna() | dom["conc_max"].notna()]
    det = tested[(tested["n_positive"] > 0) | (tested["n_above_limit"] > 0) | (tested["conc_max"] > 0)]
    W = pd.read_csv(os.path.join(REPO, "regulatory", "who_mia_map.csv")).set_index("drug_inn")["who_category"]
    P = pd.DataFrame({"studies_testing": tested.groupby("drug_inn")["record_id"].nunique(),
                      "studies_detecting": det.groupby("drug_inn")["record_id"].nunique()}).fillna(0).astype(int)
    by_class = {"tetracyclines (class)": "HIA", "sulfonamides (class)": "HIA", "fluoroquinolones (class)": "HPCIA",
                "quinolones (class)": "HPCIA", "aminoglycosides (class)": "CIA", "macrolides (class)": "CIA",
                "nitrofurans (class)": "IA", "nitroimidazoles (class)": "HIA", "amphenicols (class)": "HIA",
                "beta-lactams (class)": "mixed (HIA/HPCIA)", "any_antibiotic (class)": None}
    cls_of = dom.drop_duplicates("drug_inn").set_index("drug_inn")["drug_class"]   # D13.3: unmapped drug -> its class
    P["who_category"] = P.index.map(lambda d: W.get(d, by_class.get(d, an.WHO_BY_CLASS.get(cls_of.get(d)))))
    P["detection_yield"] = (P["studies_detecting"] / P["studies_testing"]).round(2)
    P = P.sort_values(["studies_testing"], ascending=False)
    P.to_csv(os.path.join(OUT, "A4_panel_yield.csv"))
    nitro = [d for d in P.index if re.search(r"furazolidone|nitrofur|furaltadone|aoz|amoz|sem\b|ahd", d)]
    nitro_studies = int(dom[dom["drug_inn"].isin(nitro)]["record_id"].nunique())
    rp = os.path.join(REPO, "data_local", "outputs", "rasff_summary.json")
    if not os.path.exists(rp):                      # public release: the processed RASFF result in outputs/
        rp = os.path.join(REPO, "outputs", "rasff_summary.json")
    rasff = json.load(open(rp))
    return P, {"domestic_studies_testing_nitrofurans": nitro_studies,
               "domestic_studies_testing_chloramphenicol": int(P.loc["chloramphenicol", "studies_testing"]) if "chloramphenicol" in P.index else 0,
               "rasff_by_substance_group": rasff["by_substance_group"], "rasff_notifications": rasff["notifications"]}


RELATED = [{"R0033", "R0037", "R0070"}, {"C0487", "C0530"}, {"R0047", "R0051"}, {"R0036", "C0988"}]


def evidence_sources(ids):
    """Count related records (same group, possibly overlapping samples) as one evidence source."""
    ids, n = set(ids), 0
    for grp in RELATED:
        if ids & grp:
            n += 1
            ids -= grp
    return n + len(ids)


def a5_priority(G, R, L):
    look = L.set_index(["period", "drug_inn", "food_cat"])["status"].to_dict()
    dom = G[(G["evidence_type"] != "export_evidence") & (G["period"] != "P0")]
    pr = R[an.truthy(R["use_prevalence"]) & (R["level"] == "drug") & R["drug_inn"].notna() & R["n_tested"].notna()
           & R["n_positive"].notna() & (R["evidence_type"] != "export_evidence")]
    rel = {}
    for x in R.drop_duplicates("record_id").itertuples():
        grp = frozenset(str(getattr(x, "related_records", "") or "").replace(" ", "").split("|")) - {"", "nan"}
        if len(grp) > 1:
            rel[x.record_id] = grp
    rows = []
    for (drug, food), g in dom.groupby(["drug_inn", "food"]):
        ids = sorted(set(g["record_id"]))
        ids_clean = [i for i in ids if i not in an.INTEGRITY_FLAGGED]
        sub = pr[(pr["drug_inn"] == drug) & (pr["food"] == food)]
        est = an.study_estimates(sub.assign(level="drug")) if len(sub) else pd.DataFrame()   # D11.2: same selection rules
        if len(est):                                                      # related records: keep the largest study
            est["grp"] = est["record_id"].map(lambda r: min(rel.get(r, {r})))
            est = est.sort_values("n_tested", ascending=False).drop_duplicates("grp")
        p = an.pooled(est, "n_positive", "n_tested", an.MIN_K) if len(est) else None
        cat = g["who_category"].iloc[0]
        cls = drug.replace(" (class)", "") if drug.endswith("(class)") else None
        if cls and cls in an.CLASS_MEMBERS:                              # D13.6: class rule as in A1 (uniform, else mixed)
            vals = {look.get(("P4", m, food), "not listed") for m in an.CLASS_MEMBERS[cls]}
            now = vals.pop() if len(vals) == 1 else "mixed"
        else:
            now = look.get(("P4", g["lookup_drug"].iloc[0], food), "not listed")
        src, src_clean = evidence_sources(ids), evidence_sources(ids_clean)
        rows.append({"drug_inn": drug, "food": food, "who_category": cat, "fssai_status_now": now,
                     "studies_detecting": len(ids), "evidence_sources": src,
                     "evidence_sources_excl_integrity_flagged": src_clean, "studies": ";".join(ids),
                     "pooled_detection": round(p["pooled"], 3) if p else None,
                     "pooled_lo": round(p["lo"], 3) if p else None, "pooled_hi": round(p["hi"], 3) if p else None,
                     "pooled_k": p["k_studies"] if p else None,
                     "priority_flag": bool(cat in ("HPCIA", "CIA") and src_clean >= 2 and now in ("not listed", "prohibited"))})
    T = pd.DataFrame(rows).sort_values(["priority_flag", "evidence_sources"], ascending=False)
    T.to_csv(os.path.join(OUT, "A5_priority_matrix.csv"), index=False)
    return T


def a6_sample_size(R):
    g = R[(R["record_id"] == "G01") & R["subgroup"].fillna("").str.contains("state", case=False)].copy()
    if g.empty:
        g = R[(R["record_id"] == "G01") & ~R["subgroup"].fillna("all").isin(["all", "processed", "raw"])].copy()
    g = g[g["n_tested"].notna()]
    g["p_detect_if_1pct"] = 1 - 0.99 ** g["n_tested"]
    ci = [proportion_confint(int(a if pd.notna(a) else 0), int(n), method="beta") for a, n in zip(g["n_above_limit"], g["n_tested"])]
    g["ci_halfwidth"] = [(hi - lo) / 2 for lo, hi in ci]
    g = g[["subgroup", "n_tested", "n_above_limit", "p_detect_if_1pct", "ci_halfwidth"]].sort_values("n_tested")
    g.to_csv(os.path.join(OUT, "A6_sample_size_G01.csv"), index=False)
    return g


def main():
    os.makedirs(OUT, exist_ok=True)
    S, R = an.load()
    L = pd.read_csv(os.path.join(REPO, "regulatory", "fssai_status_lookup.csv"))
    G = an.gap_pairs(R, L)
    A1 = a1_responsiveness(G, L)
    A2, s2 = a2_benchmarks(R, G, L)
    A = an.study_estimates(R)
    M, k3 = a3_metaregression(S, A)
    P, s4 = a4_panels(R)
    T5 = a5_priority(G, R, L)
    T6 = a6_sample_size(R)
    summ = {"A1_trajectories": A1["trajectory"].value_counts().to_dict(),
            "A1_coverage_lost": A1.loc[A1["trajectory"] == "coverage lost", ["drug_inn", "food", "studies_detecting"]].to_dict("records"),
            "A1_still_not_listed": A1.loc[A1["trajectory"] == "still not listed", ["drug_inn", "food", "studies_detecting"]].to_dict("records"),
            "A2": s2, "A3_k": k3, "A3": M.round(3).to_dict("records"),
            "A4_top": P.head(15).reset_index().to_dict("records"), "A4_export_vs_domestic": s4,
            "A5_priority": T5[T5["priority_flag"]].to_dict("records"),
            "A6": {"states": len(T6), "states_below_299": int((T6["n_tested"] < 299).sum()),
                   "median_n": float(T6["n_tested"].median()) if len(T6) else None}}
    json.dump(summ, open(os.path.join(OUT, "advanced_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str)[:9000])


if __name__ == "__main__":
    main()
