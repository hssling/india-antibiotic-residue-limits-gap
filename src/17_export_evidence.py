"""Export evidence (analysed separately from domestic surveys, plan section 3): EU RASFF notifications on Indian
consignments for residues of veterinary medicinal products (public RASFF Window export, 2020 onwards).

Each notification is classified by product group and substance group (antibacterial classes; dyes such as malachite
green and crystal violet, and other non-antibacterial residues, are counted separately). EU audit and EIC residue-plan
figures are tabulated from the extraction (they are aggregate reports, not notification-level data).
Input : data_raw/grey/RASFF_India_origin_vet_drug_residues_2020-2026.csv
Output: data_local/outputs/rasff_notifications.csv, data_local/outputs/rasff_summary.json

Usage:  python -X utf8 -I src/17_export_evidence.py
"""
import json
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "data_local", "outputs")
GROUPS = [("nitrofurans", r"nitrofur|\baoz\b|\bamoz\b|\bsem\b|\bahd\b|furazolidone|nitrofurazone|semicarbazide|furaltadone"),
          ("amphenicols", r"chloramphenicol|florfenicol"), ("nitroimidazoles", r"nidazole"),
          ("fluoroquinolones", r"floxacin|quinolone"), ("tetracyclines", r"tetracycline"),
          ("sulfonamides", r"sulfa|sulpha|trimethoprim"),
          ("dyes (non-antibacterial)", r"malachite|crystal violet|gentian|leucomalachite|leucocrystal|brilliant green")]


def product_group(cat, prod):
    s = f"{cat} {prod}".lower()
    if re.search(r"crustacean|shrimp|prawn", s):
        return "shrimp/prawn"
    if re.search(r"fish", s):
        return "fish"
    if "honey" in s:
        return "honey"
    if re.search(r"meat|casing", s):
        return "meat products"
    if "feed" in s:
        return "feed"
    return "other"


def main():
    os.makedirs(OUT, exist_ok=True)
    r = pd.read_csv(os.path.join(REPO, "data_raw", "grey", "RASFF_India_origin_vet_drug_residues_2020-2026.csv"), dtype=str).fillna("")
    r["product_group"] = [product_group(c, p) for c, p in zip(r["productCategory"], r["product"])]
    txt = (r["subject"] + " " + r["vmp_substances"] + " " + r["vmp_results"]).str.lower()
    for g, pat in GROUPS:
        r[g] = txt.str.contains(pat)
    r["any_antibacterial"] = r[[g for g, _ in GROUPS if "dyes" not in g]].any(axis=1)
    r.to_csv(os.path.join(OUT, "rasff_notifications.csv"), index=False)
    summ = {"notifications": len(r), "years": f"{r['year'].min()}-{r['year'].max()}",
            "by_year": r.groupby("year").size().to_dict(),
            "by_product": r["product_group"].value_counts().to_dict(),
            "by_substance_group": {g: int(r[g].sum()) for g, _ in GROUPS},
            "antibacterial_notifications": int(r["any_antibacterial"].sum()),
            "antibacterial_by_year": r[r["any_antibacterial"]].groupby("year").size().to_dict(),
            "classification": r["classification"].value_counts().to_dict(),
            "note": "RASFF Window public data start in 2020; earlier border findings come from EU audit reports (G09, G10)."}
    json.dump(summ, open(os.path.join(OUT, "rasff_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
