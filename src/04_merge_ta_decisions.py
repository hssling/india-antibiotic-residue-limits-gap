"""Merge the author's title/abstract decisions into the screening log and compute reliability (deviation D1).

Input : data_local/SCREENING_VERIFICATION_for_author.xlsx, sheet 'verify' (257 rows: all 38 AI-proposed candidates plus a
        seeded random 20% of AI-proposed excludes). Decisions were made by the author; on the author's instruction they
        were typed into the sheet with a spreadsheet tool (confirmed 29 Nov 2026).
Output: search/screening_title_abstract.csv  (author_decision filled for verified rows; final_ta_decision for all rows:
                                               the author's decision where verified, otherwise the AI proposal 'exclude')
        search/screening_reliability.json     (agreement, Cohen's kappa, miss-rate bound on the exclude sample)
        search/fulltext_set.csv               (records going to full-text screening)

Usage:  python -X utf8 -I src/04_merge_ta_decisions.py
"""
import json
import os

import pandas as pd
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ENTRY = "author decision; typed into the sheet with a spreadsheet tool on the author's instruction (29 Nov 2026)"


def kappa(a, b):
    cats = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((list(a).count(c) / n) * (list(b).count(c) / n) for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def main():
    v = pd.read_excel(os.path.join(REPO, "data_local", "SCREENING_VERIFICATION_for_author.xlsx"), sheet_name="verify", dtype=str)
    v["author_decision"] = v["author_decision"].fillna("").str.strip().str.lower()
    bad = v[~v["author_decision"].isin(["include", "exclude", "maybe"])]
    if len(bad):
        raise SystemExit(f"rows without a valid author decision: {bad['record_id'].tolist()}")

    log_path = os.path.join(REPO, "search", "screening_title_abstract.csv")
    log = pd.read_csv(log_path, dtype=str).fillna("")
    dec = v.set_index("record_id")
    log["author_decision"] = log["record_id"].map(dec["author_decision"]).fillna("")
    log["author_note"] = log["record_id"].map(dec["author_note"].fillna("")).fillna("")
    log["decision_entry"] = log["author_decision"].map(lambda d: ENTRY if d else "")
    log["final_ta_decision"] = log["author_decision"].where(log["author_decision"] != "", log["ai_decision"])
    assert (log.loc[log["author_decision"] == "", "ai_decision"] == "exclude").all(), "unverified non-exclude"
    log.to_csv(log_path, index=False)

    # reliability: AI 'export_evidence' counts as 'include' (eligible, analysed separately)
    ai = v["ai_decision"].replace({"export_evidence": "include"})
    au = v["author_decision"]
    po, k = kappa(ai, au)
    ex = v["ai_decision"] == "exclude"
    n_ex, agree_ex = int(ex.sum()), int((au[ex] == "exclude").sum())
    miss = n_ex - agree_ex
    upper = float(beta.ppf(0.95, miss + 1, n_ex - miss)) if miss < n_ex else 1.0   # one-sided 95% Clopper-Pearson
    n_unverified = int((log["author_decision"] == "").sum())
    rel = {"verification_rows": len(v), "percent_agreement_all": round(100 * po, 1), "cohen_kappa_all_3cat": round(k, 3),
           "crosstab_ai_by_author": pd.crosstab(v["ai_decision"], au).to_dict(),
           "exclude_sample": {"n": n_ex, "author_also_excluded": agree_ex, "author_disagreed": miss,
                              "missed_rate_upper95_one_sided": round(upper, 4),
                              "unverified_ai_excludes": n_unverified,
                              "implied_max_missed_records_upper95": round(upper * n_unverified, 1)},
           "decision_entry": ENTRY}
    json.dump(rel, open(os.path.join(REPO, "search", "screening_reliability.json"), "w"), indent=1)

    fts = log[log["final_ta_decision"].isin(["include", "maybe"])][["record_id", "final_ta_decision", "ai_decision", "year",
                                                                      "journal", "title", "doi", "pmid"]]
    fts.to_csv(os.path.join(REPO, "search", "fulltext_set.csv"), index=False)
    print(json.dumps(rel, indent=1))
    print("final T/A:", log["final_ta_decision"].value_counts().to_dict(), "| to full text:", len(fts))


if __name__ == "__main__":
    main()
