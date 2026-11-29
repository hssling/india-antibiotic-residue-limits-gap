"""Digitise FSSAI veterinary-drug tolerance tables (regulation 2.3.2) into long format, by period in force.

Sources (regulatory/sources.csv; PDFs in data_raw/regulations/, not redistributed):
  P2 (1 Aug 2018 - 31 Mar 2025): compendium Version V, 2.3.2(1) seafood table + 2.3.2(4) tolerance table
  P3 (1 Apr 2025 - 30 Nov 2026): 2024 First Amendment gazette, substituted 2.3.2(4) table (49 rows); 2.3.2(1) unchanged
  P4 (from 1 Dec 2026):          P3 with the 2026 Amendment applied (2.3.2(1) omitted; trimethoprim seafood 0.05 added
                                 to row 45; new row 50 oxolinic acid seafood 0.3)
  P1 (before 1 Aug 2018):        2.3.2(1) seafood table only (compendium Version II)

Table rows are read with PyMuPDF find_tables(). A row with a serial number starts a drug; a row with a name and no value
is a species or food header; a row with a name and a value is a food/tissue limit under the current header.
Output: regulatory/fssai_tolerance_<period>.csv  (serial, drug_as_printed, header, food_tissue, limit_mg_kg, page)

Usage:  python -X utf8 -I src/08_regmap_fssai.py
"""
import os
import re

import fitz
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RAW = os.path.join(REPO, "data_raw", "regulations")
OUT = os.path.join(REPO, "regulatory")
VAL = re.compile(r"^(\d+(\.\d+)?)\s*(mg/l|mg/kg)?$")


def rows_from(pdf, pages):
    d = fitz.open(os.path.join(RAW, pdf))
    for i in pages:
        for tb in d[i].find_tables().tables:
            for r in tb.extract():
                cells = [re.sub(r"\s+", " ", (c or "").replace("\n", " / ")).strip() for c in r]
                cells = [c for c in cells if c]
                if cells:
                    yield i + 1, cells


def parse_tolerance(pdf, pages, start_marker="Ampicillin"):
    out, drug, serial, header, started = [], None, None, None, False
    for page, c in rows_from(pdf, pages):
        if not started:
            if len(c) >= 3 and re.match(r"^1\.?$", c[0]) and c[1].startswith(start_marker):
                started = True
            else:
                continue
        if re.match(r"^\d+\.?$", c[0]) and len(c) >= 2:          # new drug
            serial, drug = int(c[0].rstrip(".")), c[1]
            rest = c[2:]
            header = None
        else:
            rest = c
        if not rest:
            continue
        m = VAL.match(rest[-1])
        if not m and len(rest) >= 1:                                # value fused into the name cell, e.g. "Fat 2.0"
            f = re.match(r"^(.*?)\s+(\d+(?:\.\d+)?\s*(?:mg/l|mg/kg)?)$", rest[-1])
            if f and f.group(1):
                rest = rest[:-1] + [f.group(1), f.group(2)]
                m = VAL.match(rest[-1])
        val, unit = (m.group(1), (m.group(3) or "mg/kg")) if m else (None, None)
        names = rest[:-1] if m else rest
        sub_drug = None
        if m and len(names) == 2:                                   # drug-specific sub-row, e.g. "Oxytetracycline | Fish"
            sub_drug, names = names[0], names[1:]
        name = " ".join(dict.fromkeys(names))                       # drop duplicated cell text ("Fat Fat")
        name = re.sub(r"\s+\d+(\.\d+)?$", "", name)                  # value echoed into the name cell
        if not m:
            header = name                                          # species / food header
        else:
            out.append({"serial": serial, "drug_as_printed": drug, "sub_drug": sub_drug,
                        "header": None if sub_drug else header, "food_tissue": name,
                        "limit_value": float(val), "limit_unit": unit, "page": page})
    df = pd.DataFrame(out)
    # Rows printed without their own species heading in the gazette (kept as printed, flagged for the author)
    df["check"] = ""
    df.loc[df["food_tissue"].str.contains("prawn|fish|Finfish", case=False) & df["header"].isin(["Cattle", "Sheep", "Pig", "Poultry"]),
           "check"] = "aquatic food listed under a terrestrial species heading as printed"
    dup = df.duplicated(["serial", "sub_drug", "header", "food_tissue"], keep="first")
    df.loc[dup, "check"] = (df.loc[dup, "check"] + "; " if False else "") + "repeated species x tissue entry as printed"
    df["verified_by_author"] = ""
    return df


def main():
    p3 = parse_tolerance("FSSAI_CTR_First_Amendment_2024_gazette_2024-10-18.pdf", range(17, 27))
    p3.to_csv(os.path.join(OUT, "fssai_tolerance_P3_2025-04-01.csv"), index=False)
    print("P3 rows:", len(p3), "| drugs:", p3["serial"].nunique(), "| serials:", sorted(p3["serial"].unique()))
    missing = sorted(set(range(1, 50)) - set(p3["serial"]))
    print("serials with no limit row:", missing)
    p2 = parse_tolerance("FSSAI_CTR_compendium_vV_2020-08-19.pdf", range(41, 60))
    p2.to_csv(os.path.join(OUT, "fssai_tolerance_P2_2018-07-20.csv"), index=False)
    print("P2 rows:", len(p2), "| drugs:", p2["serial"].nunique(), "| missing serials:", sorted(set(range(1, 104)) - set(p2["serial"])))
    # Clauses (1)-(3) and the 2026 changes are short lists, entered by hand from the same sources: regulatory/fssai_lists.csv


if __name__ == "__main__":
    main()
