"""Merge the adjudicated extraction (data_local/extraction_final/adj_J*.json), validate it, and build the author's
check workbook.

Outputs (local until publication, like the other extracted data):
  data_local/final/studies_final.csv, data_local/final/results_final.csv (with quotes)
  data_local/EXTRACTION_CHECK_for_author.xlsx  READ_ME, decisions_needed, studies, results, adjudication_log
Committed: search/extraction_final_summary.json (counts only)

Usage:  python -X utf8 -I src/09_merge_final.py
"""
import glob
import sys
import json
import os

import pandas as pd

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsafe import guard_author_file, safe_frame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LOCAL = os.path.join(REPO, "data_local")
FOODS = {"milk", "milk_product", "meat", "poultry_meat", "eggs", "fish", "shrimp_prawn", "honey"}
CLASSES = {"tetracyclines", "fluoroquinolones", "quinolones", "sulfonamides", "diaminopyrimidines", "beta-lactams",
           "aminoglycosides", "amphenicols", "nitrofurans", "nitroimidazoles", "macrolides", "polymyxins", "any_antibiotic"}

DECISIONS_R2 = []   # filled after round-2 adjudication: (record, question, adjudicated value, recommendation)
DECISIONS = [  # (record, question, adjudicator's value, recommendation)
    ("R0006", "Sampling period: no dates; received-date rule gives P3 (received Jan 2026), but ethics approval 2020 and 'same time period' as EU 2021-22 data", "P3", "P2, period_basis = text_evidence"),
    ("R0006", "Method: LC-MS/MS described by the authors as a semi-quantitative screen without confirmation", "confirmatory", "screening (the authors' own description; conservative)"),
    ("R0036", "Oxytetracycline maximum: text 366.45; Table 4 has a sample at 374.57, which reproduces the reported mean", "374.57", "accept 374.57 (table), flag the text"),
    ("R0037", "Sampling period: publication year minus 1 = 2018, which straddles the 20 Jul 2018 boundary", "P1", "unknown_P1_P2, with a sensitivity analysis in each period"),
    ("R0037", "Sulfamethoxazole range printed '0-39.6' for a single positive", "min null, max 39.6", "accept"),
    ("R0062", "Fluorimetry counted as a screening method (Q5 = no)", "screening", "accept"),
    ("R0070", "Table 6 oxytetracycline printed min 77, max 0 for one positive (mean 77 +/- 0)", "77 / 77", "accept 77 as misprint correction, flagged"),
    ("R0071", "Kit cut-offs labelled 'Codex MRL' in the preprint", "n_above_limit null", "accept null"),
    ("R0202", "Class counts derived from percentages (sulfonamides 2% of 380 = 7.6) and do not add up to 79", "class rows in prevalence", "class rows: use_detection_pair only; prevalence from the stated counts (any 79/380, chloramphenicol 16/380)"),
    ("R0321", "Sampling period: received 25 Apr 2025, so the rule gives P3, but sampling and analysis cannot fit in 24 days after 1 Apr 2025", "P3", "P2, period_basis = received_date_minus_processing"),
    ("R0483", "Sampling location not stated; India inferred only from the authors' affiliations (eligibility criterion 2)", "included", "keep, flag, and drop it in a sensitivity analysis"),
    ("R0116", "Prevalence set: all-sample rows (not the raw/pasteurised strata)", "all-sample", "accept"),
    ("R0334", "Neomycin: not in the paper's HPLC list but Table 3 shows 0.0", "0, no detection pair", "accept"),
    ("R0032", "Eggs above the 150 ug/kg limit: nothing detected at LOQ 5 ug/kg", "0", "accept"),
    ("R0038", "Per-drug split from the 'S1 and S2 respectively' sentence (azithromycin 1, tetracycline 1 of 2 HPLC samples)", "1 and 1, not in prevalence", "accept"),
    ("R0047|R0051", "Same first author, 2013, prawns from the same states: possible sample overlap", "linked", "sensitivity analysis dropping R0051 (it has no positive counts anyway)"),
    ("R0033|R0037|R0070", "Same Ludhiana group, same districts, different sample sets and methods", "linked", "sensitivity analysis keeping only the largest (R0070)"),
]


def main():
    global DECISIONS
    rnd = sys.argv[1] if len(sys.argv) > 1 else ""            # "round2" -> citation + grey records
    sfx = f"_{rnd}" if rnd else ""
    pat = "adj_R2_*.json" if rnd else "adj_J*.json"
    if rnd:
        DECISIONS = DECISIONS_R2
    studies, rows, logs = [], [], []
    for p in sorted(glob.glob(os.path.join(LOCAL, "extraction_final", pat))):
        for s in json.load(open(p, encoding="utf-8")):
            q = s.get("quality") or {}
            st = {k: v for k, v in s.items() if k not in ("results", "adjudication_log", "quality")}
            for k in sorted(q):
                st[f"{k}_rating"] = (q[k] or {}).get("rating")
                st[f"{k}_quote"] = (q[k] or {}).get("quote") or (q[k] or {}).get("note")
            for k in ("state", "related_records", "data_quality_flags"):
                if isinstance(st.get(k), list):
                    st[k] = " | ".join(map(str, st[k]))
            studies.append(st)
            for r in s["results"]:
                rows.append({"record_id": s["record_id"], **r})
            for l in s.get("adjudication_log") or []:
                logs.append({"record_id": s["record_id"], **{k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in l.items()}})
    S, R, L = pd.DataFrame(studies), pd.DataFrame(rows), pd.DataFrame(logs)

    inc = set(pd.read_csv(os.path.join(REPO, "search", f"included_studies{sfx}.csv"), dtype=str)["record_id"])
    errors = []
    if set(S["record_id"]) != inc:
        errors.append(f"record set differs: missing {sorted(inc - set(S['record_id']))}, extra {sorted(set(S['record_id']) - inc)}")
    errors += [f"{r.row_id}: food_cat {r.food_cat}" for r in R.itertuples() if r.food_cat not in FOODS]
    errors += [f"{r.row_id}: drug_class {r.drug_class}" for r in R.itertuples() if r.drug_class not in CLASSES]
    nt, npos, nab = (pd.to_numeric(R[c], errors="coerce") for c in ("n_tested", "n_positive", "n_above_limit"))
    errors += [f"{rid}: n_positive > n_tested" for rid in R.loc[npos > nt, "row_id"]]
    errors += [f"{rid}: n_above_limit > n_tested" for rid in R.loc[nab > nt, "row_id"]]
    prev = R["use_prevalence"].astype(str).str.lower() == "true"
    errors += [f"{rid}: use_prevalence without counts" for rid in R.loc[prev & (nt.isna() | npos.isna()), "row_id"]]
    errors += [f"{rid}: duplicate row_id" for rid in R.loc[R["row_id"].duplicated(), "row_id"]]
    if errors:
        print("VALIDATION ERRORS:\n" + "\n".join(errors))

    out = os.path.join(LOCAL, "final")
    os.makedirs(out, exist_ok=True)
    S.to_csv(os.path.join(out, f"studies_final{sfx}.csv"), index=False)
    R.to_csv(os.path.join(out, f"results_final{sfx}.csv"), index=False)
    D = pd.DataFrame(DECISIONS, columns=["record", "question", "adjudicated_value", "recommendation"])
    D["author_decision"] = ""
    R2 = R.copy()
    R2["author_check"] = ""
    readme = ["Study 05 final extraction - author check (deviation D4, step 4).",
              f"1. Sheet decisions_needed: {len(D)} judgement calls the adjudicators could not settle from the source. Type 'accept' "
              "to take the recommendation, or write your decision.",
              "2. Sheet results: every number has the verbatim quote and location. Check each row against the source in "
              "data_local/fulltext/ and type ok or the corrected value in author_check. Rows with use_prevalence = true feed "
              "the pooled estimates; check those first.",
              "3. Sheet adjudication_log: how each disagreement between the two extractions was resolved.",
              "The AI never fills author_decision or author_check."]
    guard_author_file(os.path.join(LOCAL, f"EXTRACTION_CHECK{sfx}_for_author.xlsx"), "results", ["author_check"])
    with pd.ExcelWriter(os.path.join(LOCAL, f"EXTRACTION_CHECK{sfx}_for_author.xlsx"), engine="openpyxl") as w:
        safe_frame(pd.DataFrame({"Instructions": readme})).to_excel(w, sheet_name="READ_ME", index=False)
        safe_frame(D).to_excel(w, sheet_name="decisions_needed", index=False)
        safe_frame(S).to_excel(w, sheet_name="studies", index=False)
        safe_frame(R2).to_excel(w, sheet_name="results", index=False)
        safe_frame(L).to_excel(w, sheet_name="adjudication_log", index=False)
    summ = {"studies": len(S), "result_rows": len(R), "rows_use_prevalence": int(prev.sum()),
            "rows_detection_pair": int((R["use_detection_pair"].astype(str).str.lower() == "true").sum()),
            "adjudicated_discrepancies": len(L), "validation_errors": len(errors),
            "rows_by_food": R["food_cat"].value_counts().to_dict(),
            "studies_by_period": S["sampling_period_assigned"].value_counts().to_dict(),
            "decisions_needed": len(D)}
    json.dump(summ, open(os.path.join(REPO, "search", f"extraction_final_summary{sfx}.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
