"""Merge the author's round-2 full-text decisions (citation search + grey literature).

Input : data_local/ROUND2_FULLTEXT_for_author.xlsx (decisions typed with a spreadsheet tool on the author's instruction)
Output: search/screening_fulltext_round2.csv (author columns), search/included_studies_round2.csv,
        search/round2_decisions_needed.csv (judgement calls and the author's answers; committed)
C0946 is excluded with code E6 by the author and noted as a PRISMA 'report not retrieved' (title only); the PRISMA
script counts it under reports not retrieved.

Usage:  python -X utf8 -I src/20_merge_round2_decisions.py
"""
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ENTRY = "author decision; typed into the sheet with a spreadsheet tool on the author's instruction (29 Nov 2026)"
NOT_RETRIEVED = {"C0946"}


def main():
    x = pd.read_excel(os.path.join(REPO, "data_local", "ROUND2_FULLTEXT_for_author.xlsx"), sheet_name=None, dtype=str)
    d = x["decisions"].fillna("")
    d["author_ft_decision"] = d["author_ft_decision"].str.strip().str.lower()
    d["author_ft_code"] = d["author_ft_code"].str.strip().str.upper()
    bad = d[~d["author_ft_decision"].isin(["include", "exclude", "export_evidence"])
            | ((d["author_ft_decision"] == "exclude") & ~d["author_ft_code"].str.match(r"^E[1-7]$"))]
    if len(bad):
        raise SystemExit(f"invalid: {bad['record_id'].tolist()}")
    log_p = os.path.join(REPO, "search", "screening_fulltext_round2.csv")
    log = pd.read_csv(log_p, dtype=str).fillna("")
    a = d.set_index("record_id")
    for c in ("author_ft_decision", "author_ft_code", "author_note"):
        log[c] = log["record_id"].map(a[c])
    log["report_not_retrieved"] = log["record_id"].isin(NOT_RETRIEVED)
    log["decision_entry"] = ENTRY
    log.to_csv(log_p, index=False)
    inc = log[log["author_ft_decision"].isin(["include", "export_evidence"])]
    inc[["record_id", "basis", "first_author", "year", "author_ft_decision", "author_note"]].to_csv(
        os.path.join(REPO, "search", "included_studies_round2.csv"), index=False)
    x["decisions_needed"].to_csv(os.path.join(REPO, "search", "round2_decisions_needed.csv"), index=False)
    agree = int((log["author_ft_decision"] == log["proposed_ft_decision"]).sum())
    print("decisions:", log["author_ft_decision"].value_counts().to_dict(), "| codes:",
          log.loc[log["author_ft_decision"] == "exclude", "author_ft_code"].value_counts().to_dict(),
          f"| agreement with proposals {agree}/{len(log)} | included: {len(inc)}")


if __name__ == "__main__":
    main()
