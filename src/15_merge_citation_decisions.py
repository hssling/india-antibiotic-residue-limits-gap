"""Merge the author's citation-search title/abstract decisions; agreement statistics; full-text list.

Input : data_local/CITATION_SCREENING_for_author.xlsx (sheet verify; decisions typed with a spreadsheet tool on the
        author's instruction, as before)
Output: search/citation_screening.csv (author_decision, final decision), search/citation_reliability.json,
        search/fulltext_needed_citation.csv (record ids C####, same columns as search/fulltext_needed.csv)

Usage:  python -X utf8 -I src/15_merge_citation_decisions.py
"""
import json
import os

import pandas as pd
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def kappa(a, b):
    a, b = list(a), list(b)
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return po, (po - pe) / (1 - pe)


def main():
    v = pd.read_excel(os.path.join(REPO, "data_local", "CITATION_SCREENING_for_author.xlsx"), sheet_name="verify", dtype=str).fillna("")
    v["author_decision"] = v["author_decision"].str.strip().str.lower()
    if not v["author_decision"].isin(["include", "exclude", "maybe"]).all():
        raise SystemExit("invalid or missing author decisions")
    c = pd.read_csv(os.path.join(REPO, "search", "citation_screening.csv"), dtype=str).fillna("")
    m = v.set_index("cand_id")["author_decision"]
    c["author_decision"] = c["cand_id"].map(m).fillna("")
    c["final_ta_decision"] = c["author_decision"].where(c["author_decision"] != "", c["ai_decision"])
    assert (c.loc[c["author_decision"] == "", "ai_decision"] == "exclude").all()
    c.to_csv(os.path.join(REPO, "search", "citation_screening.csv"), index=False)

    po, k = kappa(v["ai_decision"], v["author_decision"])
    smp = v[v["author_check"].str.startswith("verify (random")]
    miss = int((smp["author_decision"] != "exclude").sum())
    n = len(smp)
    rel = {"verified": len(v), "percent_agreement": round(100 * po, 1), "cohen_kappa_3cat": round(k, 3),
           "crosstab": pd.crosstab(v["ai_decision"], v["author_decision"]).to_dict(),
           "no_india_signal_sample": {"n": n, "author_disagreed": miss,
                                      "miss_rate_upper95": round(float(beta.ppf(0.95, miss + 1, n - miss)), 4) if n else None},
           "to_full_text": int(c["final_ta_decision"].isin(["include", "maybe"]).sum())}
    json.dump(rel, open(os.path.join(REPO, "search", "citation_reliability.json"), "w"), indent=1)

    ab = pd.read_csv(os.path.join(REPO, "data_local", "citation_candidates_with_abstracts.csv"), dtype=str).fillna("").set_index("cand_id")
    ft = c[c["final_ta_decision"].isin(["include", "maybe"])].copy()
    out = pd.DataFrame({"record_id": ft["cand_id"], "ai_decision": ft["final_ta_decision"], "year": ft["year"],
                        "journal": ft["journal"], "title": ft["title"], "doi": ft["doi"], "pmid": "", "is_oa": "", "oa_url": ""})
    out.to_csv(os.path.join(REPO, "search", "fulltext_needed_citation.csv"), index=False)
    print(json.dumps(rel, indent=1))


if __name__ == "__main__":
    main()
