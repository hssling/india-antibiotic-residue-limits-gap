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
    pre = G[(G["evidence_type"] != "export_evidence") & G["period"].isin(["P1", "P2"])]
    look = L.set_index(["period", "drug_inn", "food_cat"])["status"].to_dict()
    rows = []
    for (d, f), g in pre.groupby(["drug_inn", "food"]):
        st = {p: look.get((p, d, f), "not listed") for p in ("P1", "P2", "P3", "P4")}
        at = sorted(set(g["status"]))
        had_limit = "tolerance" in at or st["P2"] == "tolerance"
        now = st["P4"]
        if had_limit and now == "not listed":
            traj = "coverage lost"
        elif "not listed" in at and now in ("tolerance", "prohibited"):
            traj = "closed by " + ("prohibition" if now == "prohibited" else "tolerance limit")
        elif "not listed" in at and now == "not listed":
            traj = "still not listed"
        elif at == ["prohibited_processing_units"] and now == "not listed":
            traj = "processing-unit ban lapsed, now not listed"
        elif now == "prohibited" and "tolerance" in at:
            traj = "tightened to prohibition"
        else:
            traj = "unchanged (" + now + ")"
        rows.append({"drug_inn": d, "food": f, "studies_detecting": g["record_id"].nunique(),
                     "status_at_sampling": "/".join(at), **{f"status_{p}": st[p] for p in st}, "trajectory": traj,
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
    rows = []
    for _, r in d.iterrows():
        for p in an.periods(r["sampling_period_assigned"]):
            fs = look.get((p, r["drug_inn"], r["food"]))
            f3 = look.get(("P3", r["drug_inn"], r["food"]))
            cc = cmp_.get((r["drug_inn"], r["food"]), {})
            b = {"fssai_at_sampling": fs["limit_mg_kg"] * 1000 if fs and pd.notna(fs["limit_mg_kg"]) else None,
                 "fssai_P3": f3["limit_mg_kg"] * 1000 if f3 and pd.notna(f3["limit_mg_kg"]) else None,
                 "codex": cc.get("codex_mrl") if pd.notna(cc.get("codex_mrl", np.nan)) else None,
                 "eu": cc.get("eu_mrl") if pd.notna(cc.get("eu_mrl", np.nan)) else None}
            ex = {k: (None if v is None else bool(r["max_ugkg"] > v)) for k, v in b.items()}
            verdicts = {v for v in ex.values() if v is not None}
            rows.append({"record_id": r["record_id"], "row_id": r["row_id"], "drug_inn": r["drug_inn"], "food": r["food"],
                         "period": p, "max_ugkg": r["max_ugkg"], **{f"limit_{k}": v for k, v in b.items()},
                         **{f"exceeds_{k}": v for k, v in ex.items()},
                         "benchmark_dependent": len(verdicts) > 1})
    A = pd.DataFrame(rows).drop_duplicates(["record_id", "drug_inn", "food", "period", "max_ugkg"])
    A.to_csv(os.path.join(OUT, "A2_benchmarks.csv"), index=False)
    summ = {"pairs": len(A), "benchmark_dependent": int(A["benchmark_dependent"].sum())}
    for k in ("fssai_at_sampling", "fssai_P3", "codex", "eu"):
        has = A[f"limit_{k}"].notna()
        summ[k] = {"pairs_with_benchmark": int(has.sum()), "max_exceeds": int(A.loc[has, f"exceeds_{k}"].sum())}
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
    q = S.set_index("record_id")
    qcols = [c for c in S.columns if re.match(r"Q\d_rating", c)]
    score = (S[qcols] == "yes").sum(axis=1)
    q["quality_score"] = score.to_numpy()
    d = A.dropna(subset=["n_positive"]).copy()
    d = d[d["n_tested"] > 0]
    d["confirmatory"] = (d["method_type"] == "confirmatory").astype(int)
    d["milk"] = (d["food"] == "milk").astype(int)
    d["period_P1"] = (d["period"] == "P1").astype(int)
    setting = d["record_id"].map(q["setting"]).fillna("").str.lower()
    d["setting_retail"] = setting.str.contains("retail|market|shop|vendor").astype(int)
    d["arm_db"] = d["record_id"].str.startswith("R").astype(int)
    d["quality_score"] = d["record_id"].map(q["quality_score"]).astype(float)
    res = []
    for c in ["confirmatory", "milk", "period_P1", "setting_retail", "arm_db", "quality_score"]:
        if d[c].nunique() > 1:
            for r in metareg(d, [c]):
                if r["term"] != "intercept":
                    res.append({"model": "univariable", **r})
    if len(d) >= 30:
        for r in metareg(d, ["confirmatory", "milk", "period_P1"]):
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
    P["who_category"] = P.index.map(lambda d: W.get(d, by_class.get(d)))
    P["detection_yield"] = (P["studies_detecting"] / P["studies_testing"]).round(2)
    P = P.sort_values(["studies_testing"], ascending=False)
    P.to_csv(os.path.join(OUT, "A4_panel_yield.csv"))
    nitro = [d for d in P.index if re.search(r"furazolidone|nitrofur|furaltadone|aoz|amoz|sem\b|ahd", d)]
    nitro_studies = int(dom[dom["drug_inn"].isin(nitro)]["record_id"].nunique())
    rasff = json.load(open(os.path.join(REPO, "data_local", "outputs", "rasff_summary.json")))
    return P, {"domestic_studies_testing_nitrofurans": nitro_studies,
               "domestic_studies_testing_chloramphenicol": int(P.loc["chloramphenicol", "studies_testing"]) if "chloramphenicol" in P.index else 0,
               "rasff_by_substance_group": rasff["by_substance_group"], "rasff_notifications": rasff["notifications"]}


def a5_priority(G, R, L):
    look = L.set_index(["period", "drug_inn", "food_cat"])["status"].to_dict()
    dom = G[G["evidence_type"] != "export_evidence"]
    rows = []
    d = R[(R["level"] == "drug") & R["drug_inn"].notna() & R["n_tested"].notna() & R["n_positive"].notna()
          & (R["evidence_type"] != "export_evidence")]
    for (drug, food), g in dom.groupby(["drug_inn", "food"]):
        k = g["record_id"].nunique()
        gg = d[(d["drug_inn"] == drug) & (d["food"] == food)].groupby("record_id", as_index=False)[["n_positive", "n_tested"]].max()
        p = an.pooled(gg, "n_positive", "n_tested") if len(gg) >= 2 else None
        cat = g["who_category"].iloc[0]
        now = look.get(("P4", drug, food), "not listed")
        rows.append({"drug_inn": drug, "food": food, "who_category": cat, "fssai_status_now": now,
                     "studies_detecting": k, "pooled_detection": round(p["pooled"], 3) if p else None,
                     "pooled_lo": round(p["lo"], 3) if p else None, "pooled_hi": round(p["hi"], 3) if p else None,
                     "priority_flag": bool(cat in ("HPCIA", "CIA") and k >= 2 and now in ("not listed", "prohibited"))})
    T = pd.DataFrame(rows).sort_values(["priority_flag", "studies_detecting"], ascending=False)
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
    E, A = an.study_estimates(R)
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
