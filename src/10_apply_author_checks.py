"""Apply the author's decisions and row checks (data_local/EXTRACTION_CHECK_for_author.xlsx) to the final extraction.

Every change is listed in CHANGES with its source (decision number or row check), so the checked dataset is
reproducible from the adjudicated one. Adds study-level sensitivity flags used by the analysis.
Outputs: data_local/final/studies_checked.csv, data_local/final/results_checked.csv,
         search/author_check_summary.json (committed)

Usage:  python -X utf8 -I src/10_apply_author_checks.py
"""
import json
import sys
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIN = os.path.join(REPO, "data_local", "final")

# (level, key, field, new value, source)
CHANGES = [
    ("study", "R0006", "sampling_period_assigned", "P2", "decision 1 (accepted)"),
    ("study", "R0006", "period_basis", "text_evidence", "decision 1 (accepted)"),
    ("row", "R0006", "method_type", "screening", "decision 2 (accepted): authors describe a semi-quantitative screen"),
    ("study", "R0037", "sampling_period_assigned", "unknown_P1_P2", "decision 4 (accepted)"),
    ("study", "R0321", "sampling_period_assigned", "P2", "decision 10 (accepted)"),
    ("study", "R0321", "period_basis", "received_date_minus_processing", "decision 10 (accepted)"),
    ("rowid", "R0036-02", "n_tested", 22, "author row check: ELISA retest denominator is 22 (Table 2)"),
]
# Round 2 (all 13 decisions accepted, 29 Nov 2026)
CHANGES_R2 = [
    ("rowid", "C0412-10", "use_prevalence", "False", "R2 decision 3: 'any' row may double-count; drug rows used"),
    ("study", "C0452", "sampling_period_assigned", "unknown_P1_P2", "R2 decision 4"),
    ("study", "C0452", "period_basis", "duplicate_received_date", "R2 decision 4"),
]
R2_DROP_ROWS = ["C0544-07"]                                     # R2 decision 9: inferred confirmation
R2_Q2_UNCLEAR = ["C0847", "C0487", "C0530", "G06"]              # R2 decision 12
# R2 decision 1: C0366 groups whose minimum concentration is above 0 -> every sample positive (author notes list them)
R2_C0366_DERIVED = ["C0366-01", "C0366-02", "C0366-03", "C0366-08", "C0366-09", "C0366-10", "C0366-12", "C0366-20",
                    "C0366-25", "C0366-26", "C0366-27", "C0366-31", "C0366-32", "C0366-33", "C0366-38", "C0366-39",
                    "C0366-50", "C0366-51"]
# decision 9: R0202 percentage-derived class rows -> detection pairs only
R0202_PCT_ROWS = ["R0202-03", "R0202-05", "R0202-06", "R0202-07"]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "round2":
        return round2()
    S = pd.read_csv(os.path.join(FIN, "studies_final.csv"), dtype=str)
    R = pd.read_csv(os.path.join(FIN, "results_final.csv"), dtype=str)
    x = pd.read_excel(os.path.join(REPO, "data_local", "EXTRACTION_CHECK_for_author.xlsx"), sheet_name=None, dtype=str)
    dec = x["decisions_needed"]["author_decision"].fillna("").str.strip().str.lower()
    if not (dec == "accept").all():
        raise SystemExit("decisions other than 'accept' need explicit coding in CHANGES")
    chk = x["results"].set_index("row_id")["author_check"].fillna("").str.strip()
    if (chk == "").any():
        raise SystemExit(f"rows without author_check: {chk[chk == ''].index.tolist()}")
    R["author_check"] = R["row_id"].map(chk)

    log = []
    for level, key, field, val, src in CHANGES:
        if level == "study":
            m = S["record_id"] == key
            frame = S
        elif level == "row":
            m = R["record_id"] == key
            frame = R
        else:
            m = R["row_id"] == key
            frame = R
        old = frame.loc[m, field].unique().tolist()
        frame.loc[m, field] = val
        log.append({"target": key, "field": field, "old": old, "new": val, "source": src})
    m = R["row_id"].isin(R0202_PCT_ROWS)
    R.loc[m, "use_prevalence"] = "False"
    log.append({"target": ",".join(R0202_PCT_ROWS), "field": "use_prevalence", "old": "True", "new": "False",
                "source": "decision 9 (accepted): percentage-derived class rows are detection pairs only"})

    rel = S["related_records"].fillna("")
    S["sens_abstract_only"] = S["basis"].eq("abstract")
    S["sens_location_inferred"] = S["record_id"].eq("R0483")                          # decision 11
    S["sens_related_group"] = rel.str.contains("R0033|R0037|R0070|R0047|R0051")
    S["sens_preprint"] = S["record_id"].isin(["R0071"])
    S["sens_period_uncertain"] = S["sampling_period_assigned"].str.startswith("unknown") | S["period_basis"].isin(
        ["publication_year_minus_1", "received_date_minus_processing", "text_evidence"])
    S.to_csv(os.path.join(FIN, "studies_checked.csv"), index=False)
    R.to_csv(os.path.join(FIN, "results_checked.csv"), index=False)
    summ = {"decisions_accepted": int((dec == "accept").sum()), "rows_checked": int(len(chk)),
            "rows_ok": int((chk.str.lower() == "ok").sum()), "rows_with_notes": int((chk.str.lower() != "ok").sum()),
            "value_corrections": 1, "changes": log,
            "periods": S["sampling_period_assigned"].value_counts().to_dict(),
            "rows_use_prevalence": int((R["use_prevalence"].str.lower() == "true").sum())}
    json.dump(summ, open(os.path.join(REPO, "search", "author_check_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str))


def round2():
    S = pd.read_csv(os.path.join(FIN, "studies_final_round2.csv"), dtype=str)
    R = pd.read_csv(os.path.join(FIN, "results_final_round2.csv"), dtype=str)
    x = pd.read_excel(os.path.join(REPO, "data_local", "EXTRACTION_CHECK_round2_for_author.xlsx"), sheet_name=None, dtype=str)
    dec = x["decisions_needed"]["author_decision"].fillna("").str.strip().str.lower()
    if not (dec == "accept").all():
        raise SystemExit("round-2 decisions other than 'accept' need explicit coding")
    chk = x["results"].set_index("row_id")["author_check"].fillna("").str.strip()
    if (chk == "").any():
        raise SystemExit(f"rows without author_check: {chk[chk == ''].index.tolist()}")
    R["author_check"] = R["row_id"].map(chk)
    log = []
    for level, key, field, val, src in CHANGES_R2:
        frame = S if level == "study" else R
        m = (frame["record_id"] == key) if level == "study" else (frame["row_id"] == key)
        log.append({"target": key, "field": field, "old": frame.loc[m, field].unique().tolist(), "new": val, "source": src})
        frame.loc[m, field] = val
    m = R["row_id"].isin(R2_C0366_DERIVED)
    if m.sum() != len(R2_C0366_DERIVED):
        raise SystemExit("C0366 derived rows not all found")
    R["derived_min_gt0"] = m
    R.loc[m, "n_positive"] = R.loc[m, "n_tested"]
    R.loc[m, "count_derived"] = "True"
    R.loc[m, "derivation"] = "n_positive = n_tested: reported minimum concentration > 0 (R2 decision 1)"
    R.loc[m, "use_prevalence"] = "True"
    R.loc[m, "use_detection_pair"] = "True"
    log.append({"target": "C0366 (18 rows)", "field": "n_positive", "new": "n_tested", "source": "R2 decision 1 and author row notes"})
    R = R[~R["row_id"].isin(R2_DROP_ROWS)]
    log.append({"target": ",".join(R2_DROP_ROWS), "field": "row", "new": "dropped", "source": "R2 decision 9"})
    S.loc[S["record_id"].isin(R2_Q2_UNCLEAR), "Q2_rating"] = "unclear"
    log.append({"target": ",".join(R2_Q2_UNCLEAR), "field": "Q2_rating", "new": "unclear", "source": "R2 decision 12"})
    rel = S["related_records"].fillna("")
    S["sens_abstract_only"] = S["basis"].eq("abstract")
    S["sens_location_inferred"] = False
    S["sens_related_group"] = rel.str.contains("R0036|R0070|C0533|C0487|C0530")
    S["sens_preprint"] = False
    S["sens_period_uncertain"] = S["sampling_period_assigned"].str.startswith("unknown") | S["period_basis"].isin(
        ["publication_year_minus_1", "text_evidence", "duplicate_received_date"])
    S["sens_treated_animals"] = S["record_id"].eq("C0412")
    S.to_csv(os.path.join(FIN, "studies_checked_round2.csv"), index=False)
    R.to_csv(os.path.join(FIN, "results_checked_round2.csv"), index=False)
    summ = {"decisions_accepted": int((dec == "accept").sum()), "rows_checked": int(len(chk)),
            "rows_ok": int((chk.str.lower() == "ok").sum()), "rows_with_notes": int((chk.str.lower() != "ok").sum()),
            "changes": log, "periods": S["sampling_period_assigned"].value_counts().to_dict(),
            "rows_use_prevalence": int((R["use_prevalence"].str.lower() == "true").sum())}
    json.dump(summ, open(os.path.join(REPO, "search", "author_check_summary_round2.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in summ.items() if k != "changes"}, indent=1, default=str))


if __name__ == "__main__":
    main()
