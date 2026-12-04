"""Post hoc sensitivity analyses of the regulatory-coverage measure (deviation D14; specified after all results were seen).

1. Confirmatory detections only: the coverage measure recomputed from result rows with method_type = confirmatory.
2. Treated-animal study excluded: C0412 removed.
3. Uncertain periods by boundary: studies whose sampling straddles a regulatory boundary, each detection classified in
   both candidate periods (5 Aug 2011: P0/P1a; 20 Jul 2018: P1b/P2; 1 Apr 2025: P2/P3).
None of these replaces the primary estimate (src/14_analysis.py, coverage_primary).

Output: data_local/outputs/gap_sensitivity.json
Usage:  python -X utf8 -I src/25_gap_sensitivity.py
"""
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
_s = importlib.util.spec_from_file_location("an", os.path.join(HERE, "14_analysis.py"))
an = importlib.util.module_from_spec(_s)
_s.loader.exec_module(an)
OUT = os.path.join(REPO, "data_local", "outputs")
BOUNDARY = {"P0;P1a": "5 Aug 2011 (P0/P1a)", "P1b;P2": "20 Jul 2018 (P1b/P2)", "P2;P3": "1 Apr 2025 (P2/P3)"}


def boundary_groups(G, S):
    U = G[(G["evidence_type"] != "export_evidence") & G["period_uncertain"]]
    per = S.set_index("record_id")["periods"]
    out = {}
    for key, g in U.groupby(U["record_id"].map(per)):
        p1, p2 = key.split(";")
        wide = g.pivot_table(index=["record_id", "drug_inn", "food"], columns="period", values="status", aggfunc="first")
        out[BOUNDARY.get(key, key)] = {
            "studies": sorted(g["record_id"].unique()),
            "detections": int(len(wide)),
            "status_earlier_period": {p1: wide[p1].value_counts().to_dict()},
            "status_later_period": {p2: wide[p2].value_counts().to_dict()},
            "not_listed_in_both": int(((wide[p1] == "not listed") & (wide[p2] == "not listed")).sum()),
            "not_listed_in_either": int(((wide[p1] == "not listed") | (wide[p2] == "not listed")).sum()),
        }
    return out


def main():
    S, R = an.load()
    L = an.pd.read_csv(os.path.join(REPO, "regulatory", "fssai_status_lookup.csv"))
    G = an.gap_pairs(R, L)
    res = {
        "note": "post hoc (D14); the primary estimate is coverage_primary in gap_summary.json",
        "primary": an.coverage_summary(G, "primary (certain periods, P1a-P4)"),
        "confirmatory_only": an.coverage_summary(an.gap_pairs(R[R["method_type"] == "confirmatory"], L),
                                                 "detections from confirmatory result rows only"),
        "excluding_treated_animals_C0412": an.coverage_summary(G[G["record_id"] != "C0412"], "excluding C0412"),
        "uncertain_periods_by_boundary": boundary_groups(G, S),
    }
    with open(os.path.join(OUT, "gap_sensitivity.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    for k in ("primary", "confirmatory_only", "excluding_treated_animals_C0412"):
        c = res[k]
        print(f"{k:34s} not listed {c['status_study_pairs'].get('not listed', 0)}/{c['study_pairs']} study-pairs; "
              f"{c['studies_with_not_listed_detection']}/{c['studies']} studies")
    print(json.dumps(res["uncertain_periods_by_boundary"], indent=1))


if __name__ == "__main__":
    main()
