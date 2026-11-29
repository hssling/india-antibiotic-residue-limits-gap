"""Round 2 (citation-search and grey-literature records): collect the AI-assisted full-text first pass
(data_local/ft_screen/round2_*.json) into the author's decision workbook, with the judgement calls listed.

Outputs: data_local/ROUND2_FULLTEXT_for_author.xlsx (READ_ME, decisions, decisions_needed, extraction_pass1),
         search/screening_fulltext_round2.csv (committed, no quotes), data_local/extraction_round2_pass1.csv

Usage:  python -X utf8 -I src/19_round2_workbook.py
"""
import glob
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsafe import guard_author_file, safe_frame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LOCAL = os.path.join(REPO, "data_local")
EXPECTED = {"C0218", "C0362", "C0366", "C0381", "C0388", "C0412", "C0442", "C0452", "C0475", "C0487", "C0526", "C0529",
            "C0530", "C0533", "C0544", "C0689", "C0847", "C0946", "C0973", "C0980", "C0988", "G01", "G02", "G05", "G06"}

DECISIONS_NEEDED = [
    ("C0366", "Shrimp Charm II data with internal inconsistencies (abstract says tetracycline/beta-lactams never detected; Table 1 reports them)", "include; data-quality flag; table values used"),
    ("C0412", "Thesis records treatment history; some MRL violations attributed to milk from animals under treatment", "include; check whether treated-animal samples can be separated, otherwise keep and flag"),
    ("C0388", "Same samples and numbers as R0070 (PhD thesis); adds LOD/LOQ and farm counts, no sampling dates", "exclude E7; link as supplementary to R0070"),
    ("C0533", "Same 100 Hisar samples as C0452; reports only dietary intake (strict order would give E6)", "exclude E7 (duplicate of C0452), noting E6 also applies"),
    ("C0526", "South Gujarat milk, same group, dates and kits as R0639; percentages only", "exclude E7 (duplicate of R0639)"),
    ("C0544", "US imported shrimp: India-origin 12 samples screened (nitrofuran 8/12, fluoroquinolone 1/12); no India positive confirmed", "export_evidence, screening results only"),
    ("C0689", "Andaman milk: Methods say tetracyclines and sulfonamides, Results say tetracycline and aminoglycoside", "follow Results (aminoglycosides) and flag; 0/300 positive either way"),
    ("C0529", "Broiler liver and kidney rows: offal coded as poultry meat (same rule as R0321 in round 1)", "keep, coded poultry_meat for consistency with R0321; sensitivity drops offal"),
    ("C0487|C0530", "Same Ludhiana group, identical validation table; commercial 2016-17 vs raw apiary honey", "both include; link as related records"),
    ("C0946", "Title only (Springer login; no abstract anywhere); co-authors overlap the C0412 thesis committee", "record as 'report not retrieved' (PRISMA), not included; note possible duplicate of C0412"),
    ("G01", "FSSAI milk survey sampled 7 May-31 Oct 2018, straddling the 20 Jul 2018 boundary (P1/P2); limits used were the 2018 amendment's", "assign P2 (the survey tested against the 2018 limits); sensitivity in P1"),
    ("C0988", "Palakkad milk: received Aug 2019, sampling dates not stated; not a duplicate of R0036 (different societies and n)", "include; period P2 by rule; related record to R0036"),
    ("G05|G06", "CSE reports: detections only (no Indian limits then; honey compared with EIC export action levels)", "include; detections used for detection pairs and positivity, not exceedance (G06 EIC exceedance reported descriptively)"),
    ("C0980", "Abstract only; per-source group sizes derived from percentages", "include on abstract (D3)"),
]


def main():
    recs = []
    for p in sorted(glob.glob(os.path.join(LOCAL, "ft_screen", "round2_*.json"))):
        recs += json.load(open(p, encoding="utf-8"))
    got = {r["record_id"] for r in recs}
    if got != EXPECTED:
        raise SystemExit(f"missing {sorted(EXPECTED - got)}; unexpected {sorted(got - EXPECTED)}")
    keys = ["record_id", "basis", "first_author", "year", "title_short", "proposed_ft_decision", "exclusion_code",
            "duplicate_of", "supplementary_to", "reason", "reason_quote", "state", "district_city", "setting", "sampling_years"]
    dec = pd.DataFrame([{k: r.get(k) for k in keys} | {"n_result_rows": len(r.get("results") or []),
                                                       "flags": " || ".join(map(str, r.get("flags") or [])),
                                                       "author_ft_decision": "", "author_ft_code": "", "author_note": ""} for r in recs])
    dec = dec.sort_values("record_id")
    rows = []
    for r in recs:
        for i, x in enumerate(r.get("results") or [], 1):
            q = x.get("quotes")
            rows.append({"record_id": r["record_id"], "row": i,
                         **{k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in x.items() if k != "quotes"},
                         "quotes": q if isinstance(q, str) else json.dumps(q, ensure_ascii=False)})
    ext = pd.DataFrame(rows)
    D = pd.DataFrame(DECISIONS_NEEDED, columns=["record", "question", "recommendation"])
    D["author_decision"] = ""
    out = os.path.join(LOCAL, "ROUND2_FULLTEXT_for_author.xlsx")
    guard_author_file(out, "decisions", ["author_ft_decision", "author_ft_code"])
    readme = ["Study 05, round 2 (citation search and grey literature) - full-text decisions (D3, D4, D6).",
              "Sheet decisions: type include, exclude or export_evidence in author_ft_decision (and E1-E7 in author_ft_code if excluding).",
              "Sheet decisions_needed: judgement calls; type 'accept' or your decision.",
              "Sheet extraction_pass1: draft extraction with quotes; a blind second extraction and adjudication follow before you check values.",
              "The AI never fills author_ft_decision or author_decision."]
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        safe_frame(pd.DataFrame({"Instructions": readme})).to_excel(w, sheet_name="READ_ME", index=False)
        safe_frame(dec).to_excel(w, sheet_name="decisions", index=False)
        safe_frame(D).to_excel(w, sheet_name="decisions_needed", index=False)
        safe_frame(ext).to_excel(w, sheet_name="extraction_pass1", index=False)
    ext.to_csv(os.path.join(LOCAL, "extraction_round2_pass1.csv"), index=False)
    dec[["record_id", "basis", "first_author", "year", "proposed_ft_decision", "exclusion_code", "duplicate_of",
         "n_result_rows", "author_ft_decision", "author_ft_code"]].to_csv(os.path.join(REPO, "search", "screening_fulltext_round2.csv"), index=False)
    print(dec.groupby(["proposed_ft_decision", dec["exclusion_code"].fillna("")]).size().to_string())
    print("result rows:", len(ext))


if __name__ == "__main__":
    main()
