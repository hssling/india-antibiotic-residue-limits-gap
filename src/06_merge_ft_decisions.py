"""Merge the author's full-text decisions into search/screening_fulltext.csv and write PRISMA counts.

Input : data_local/FULLTEXT_VERIFICATION_for_author.xlsx, sheet 'decisions' (author_ft_decision, author_ft_code,
        author_note). Decisions were made by the author; on the author's instruction they were typed into the sheet with
        a spreadsheet tool.
Output: search/screening_fulltext.csv (author columns filled), search/prisma_counts.json, search/included_studies.csv

Usage:  python -X utf8 -I src/06_merge_ft_decisions.py
"""
import json
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ENTRY = "author decision; typed into the sheet with a spreadsheet tool on the author's instruction (29 Nov 2026)"


def main():
    d = pd.read_excel(os.path.join(REPO, "data_local", "FULLTEXT_VERIFICATION_for_author.xlsx"), sheet_name="decisions", dtype=str).fillna("")
    for c in ("author_ft_decision", "author_ft_code"):
        d[c] = d[c].str.strip()
    d["author_ft_decision"] = d["author_ft_decision"].str.lower()
    d["author_ft_code"] = d["author_ft_code"].str.upper()
    bad = d[~d["author_ft_decision"].isin(["include", "exclude", "export_evidence"])
            | ((d["author_ft_decision"] == "exclude") & ~d["author_ft_code"].str.match(r"^E[1-7]$"))]
    if len(bad):
        raise SystemExit(f"invalid author decisions: {bad['record_id'].tolist()}")

    log_p = os.path.join(REPO, "search", "screening_fulltext.csv")
    log = pd.read_csv(log_p, dtype=str).fillna("")
    a = d.set_index("record_id")
    log["author_ft_decision"] = log["record_id"].map(a["author_ft_decision"])
    log["author_ft_code"] = log["record_id"].map(a["author_ft_code"])
    log["author_note"] = log["record_id"].map(a["author_note"])
    log["decision_entry"] = ENTRY
    log.to_csv(log_p, index=False)

    agree = int((log["author_ft_decision"] == log["proposed_ft_decision"]).sum())
    ta = pd.read_csv(os.path.join(REPO, "search", "screening_title_abstract.csv"), dtype=str).fillna("")
    summ = json.load(open(os.path.join(REPO, "search", "search_summary.json")))
    st = pd.read_csv(os.path.join(REPO, "search", "fulltext_status.csv"), dtype=str).set_index("record_id")["status"]
    ft = log.assign(status=log["record_id"].map(st))
    prisma = {
        "records_identified": summ["raw_counts"], "records_identified_total": summ["raw_total"],
        "duplicates_removed": summ["raw_total"] - summ["deduplicated"], "records_screened": len(ta),
        "records_excluded_title_abstract": int((ta["final_ta_decision"] == "exclude").sum()),
        "reports_sought": len(log), "reports_not_retrieved_assessed_on_abstract": int((ft["status"] == "not_retrieved").sum()),
        "reports_assessed": len(log),
        "reports_excluded_by_reason": log[log["author_ft_decision"] == "exclude"]["author_ft_code"].value_counts().sort_index().to_dict(),
        "studies_included": int((log["author_ft_decision"] == "include").sum()),
        "export_evidence_included": int((log["author_ft_decision"] == "export_evidence").sum()),
        "included_on_abstract_only": int(((ft["status"] == "not_retrieved") & ft["author_ft_decision"].isin(["include", "export_evidence"])).sum()),
        "ft_agreement_ai_vs_author": f"{agree}/{len(log)}",
        "note": "Database searches only; grey literature, reference lists and citation searching to be added.",
    }
    json.dump(prisma, open(os.path.join(REPO, "search", "prisma_counts.json"), "w"), indent=1)
    inc = log[log["author_ft_decision"].isin(["include", "export_evidence"])][["record_id", "basis", "first_author", "year", "author_ft_decision", "author_note"]]
    inc.to_csv(os.path.join(REPO, "search", "included_studies.csv"), index=False)
    print(json.dumps(prisma, indent=1))


if __name__ == "__main__":
    main()
