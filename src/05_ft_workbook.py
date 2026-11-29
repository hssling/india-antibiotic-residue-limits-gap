"""Collect the AI-assisted full-text first pass (data_local/ft_screen/batch_*.json) into the author's verification
workbook and a committed screening log without copyrighted text.

Outputs:
  data_local/FULLTEXT_VERIFICATION_for_author.xlsx   sheets READ_ME, decisions (one row per record; author fills
                                                     author_ft_decision / author_ft_code), extraction_pass1 (one row per
                                                     result with quotes), quality
  search/screening_fulltext.csv                      record_id, basis, proposed decision/code, reason (no quotes),
                                                     author_ft_decision (blank until returned)
  data_local/extraction_pass1.csv                    flat extraction (with quotes; local only)

Usage:  python -X utf8 -I src/05_ft_workbook.py
"""
import glob
import json
import os

import pandas as pd

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsafe import guard_author_file, safe_frame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LOCAL = os.path.join(REPO, "data_local")

READ_ME = [
    "Study 05 full-text screening - author verification (deviations D3, D4).",
    "Sheet 'decisions': one row per record. Read the proposed decision, reason and quote, open the source in "
    "data_local/fulltext/ (record id prefix), and type include, exclude or export_evidence in author_ft_decision; if "
    "excluding, the code (E1-E7, first that applies) in author_ft_code. Rules: docs/FULLTEXT_SCREENING_GUIDE.md.",
    "Sheet 'extraction_pass1': draft extraction with the verbatim quote and location for every number. You do not need "
    "to verify it yet: a second independent extraction will be compared first, and only the reconciled values come to "
    "you for checking.",
    "basis = abstract means the full text could not be obtained (D3).",
    "The AI never fills author_ft_decision.",
]


def main():
    recs = []
    for p in sorted(glob.glob(os.path.join(LOCAL, "ft_screen", "batch_*.json"))):
        recs += json.load(open(p, encoding="utf-8"))
    want = set(pd.read_csv(os.path.join(REPO, "search", "fulltext_set.csv"), dtype=str)["record_id"])
    got = {r["record_id"] for r in recs}
    if got != want:
        raise SystemExit(f"missing {sorted(want - got)}; unexpected {sorted(got - want)}")

    dec = pd.DataFrame([{k: r.get(k) for k in ("record_id", "basis", "first_author", "year", "title_short",
                                                 "proposed_ft_decision", "exclusion_code", "reason", "reason_quote",
                                                 "state", "district_city", "setting", "sampling_years")}
                        | {"n_result_rows": len(r.get("results") or []), "flags": " || ".join(r.get("flags") or []),
                           "author_ft_decision": "", "author_ft_code": "", "author_note": ""} for r in recs])
    dec = dec.sort_values("record_id")
    rows = []
    for r in recs:
        for i, x in enumerate(r.get("results") or [], 1):
            q = x.get("quotes")
            rows.append({"record_id": r["record_id"], "row": i, **{k: v for k, v in x.items() if k != "quotes"},
                         "quotes": json.dumps(q, ensure_ascii=False) if not isinstance(q, str) else q})
    ext = pd.DataFrame(rows)
    qual = pd.DataFrame([{"record_id": r["record_id"], **{f"{k}_rating": (v or {}).get("rating") for k, v in (r.get("quality") or {}).items()},
                          **{f"{k}_quote": (v or {}).get("quote") for k, v in (r.get("quality") or {}).items()}} for r in recs])

    out = os.path.join(LOCAL, "FULLTEXT_VERIFICATION_for_author.xlsx")
    guard_author_file(out, "decisions", ["author_ft_decision", "author_ft_code"])
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        safe_frame(pd.DataFrame({"Instructions": READ_ME})).to_excel(w, sheet_name="READ_ME", index=False)
        safe_frame(dec).to_excel(w, sheet_name="decisions", index=False)
        safe_frame(ext).to_excel(w, sheet_name="extraction_pass1", index=False)
        safe_frame(qual).to_excel(w, sheet_name="quality", index=False)
    ext.to_csv(os.path.join(LOCAL, "extraction_pass1.csv"), index=False)
    dec[["record_id", "basis", "first_author", "year", "proposed_ft_decision", "exclusion_code", "reason",
         "n_result_rows", "author_ft_decision", "author_ft_code"]].to_csv(os.path.join(REPO, "search", "screening_fulltext.csv"), index=False)
    print(dec["proposed_ft_decision"].value_counts().to_string())
    print(dec.groupby(["proposed_ft_decision", "exclusion_code"], dropna=False).size().to_string())
    print("result rows:", len(ext))


if __name__ == "__main__":
    main()
