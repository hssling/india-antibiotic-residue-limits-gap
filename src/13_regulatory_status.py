"""FSSAI regulatory status lookup: period x antibacterial (INN) x food category -> tolerance / prohibited / not listed.

Inputs: regulatory/fssai_tolerance_P2_2018-07-20.csv, regulatory/fssai_tolerance_P3_2025-04-01.csv,
        regulatory/fssai_lists.csv (clauses (1)-(3) by period and the 2026 changes).
Scope rules (deviation D7; the regulation's own words are applied literally):
  - "All edible animal tissues" covers meat, poultry meat, fish and shrimp/prawn, unless "except in fish" (which
    removes fish and shrimp/prawn); it does not cover milk, eggs or honey unless they are listed separately.
  - Species headings: cattle, buffalo/bovines, sheep, goat, pig, horse, rabbit -> meat (muscle/offal) and milk (if a
    Milk row is given); chicken, poultry, turkey, duck, quail -> poultry meat (muscle/offal) and eggs (if listed);
    finfish, trout, fish -> fish; giant prawn -> shrimp/prawn. "Species not specified" -> by tissue.
  - A drug in a prohibited list for that food in that period is "prohibited" even if a tolerance row also exists.
  - P1 clause (2) prohibited use only "in any unit processing sea foods": status "prohibited_processing_units".
  - Food categories follow docs/EXTRACTION_SCHEMA.md; milk_product follows milk; liver/kidney count with the species meat.
Output: regulatory/fssai_status_lookup.csv  (period, drug_inn, food_cat, status, limit_mg_kg (lowest applicable), basis)
        regulatory/fssai_status_lookup_narrow.csv  (same, "all edible animal tissues" read as terrestrial meat only;
        planned sensitivity analysis, D7/D15)

Usage:  python -X utf8 -I src/13_regulatory_status.py
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
REG = os.path.join(REPO, "regulatory")
FOODS = ["milk", "milk_product", "meat", "poultry_meat", "eggs", "fish", "shrimp_prawn", "honey"]
PERIODS = ["P1a", "P1b", "P2", "P3", "P4"]   # P0 (before 5 Aug 2011) predates these regulations (D10)

ALIASES = {
    "sulphadiazine": ["sulfadiazine"], "sulfadiazine": ["sulfadiazine"], "sulphathiazole sodium": ["sulfathiazole"],
    "sulfanilamide": ["sulfanilamide"], "sulfaguanidine": ["sulfaguanidine"], "sulphaquinoxaline": ["sulfaquinoxaline"],
    "sulfaquinoxaline": ["sulfaquinoxaline"], "sulfadimidine": ["sulfamethazine"], "sulfamethazine": ["sulfamethazine"],
    "sulfadimethoxine": ["sulfadimethoxine"], "sulfa chloropyrazine": ["sulfaclozine"], "sulfathiazole": ["sulfathiazole"], "sulfachloropyrazine": ["sulfaclozine"],
    "chlorpyridazine": ["sulfachlorpyridazine"], "dihydrostreptomycin streptomycin": ["dihydrostreptomycin", "streptomycin"],
    "chlortetracycline oxytetracycline tetracycline": ["chlortetracycline", "oxytetracycline", "tetracycline"],
    "pencillin g benzylpenicillin": ["benzylpenicillin"], "cephapirine": ["cefapirin"], "cephalexin": ["cefalexin"],
    "cefphacetrile": ["cefacetrile"], "cefphactril": ["cefacetrile"], "cefquinone": ["cefquinome"],
    "zinc bacitracin": ["bacitracin"], "tyvalosin tartrate": ["tylvalosin"], "salinomycicin": ["salinomycin"],
    "flavophospholipol flavomycin": ["bambermycin"], "tiamulin hydrogen fumarate": ["tiamulin"], "madramicin": ["maduramicin"],
}
CLASS_MEMBERS = {
    "nitrofurans": ["furazolidone", "nitrofurazone", "furaltadone", "nitrofurantoin", "nifursol"],
    "nitroimidazoles": ["metronidazole", "dimetridazole", "ronidazole", "ipronidazole"],
    "glycopeptides": ["vancomycin", "avoparcin", "teicoplanin"],
    "fluoroquinolones": ["enrofloxacin", "ciprofloxacin", "norfloxacin", "ofloxacin", "levofloxacin", "danofloxacin",
                         "difloxacin", "marbofloxacin", "sarafloxacin", "orbifloxacin", "enoxacin", "lomefloxacin", "pefloxacin"],
    "sulfonamides": ["sulfadiazine", "sulfamethazine", "sulfamethoxazole", "sulfathiazole", "sulfaquinoxaline", "sulfaclozine",
                     "sulfachlorpyridazine", "sulfadoxine", "sulfamerazine", "sulfamethizole", "sulfamethoxypyridazine",
                     "sulfapyridine", "sulfafurazole", "sulfamoxole", "sulfabenzamide", "sulfanilamide", "sulfaguanidine",
                     "sulfadimethoxine"],
    "tetracyclines": ["tetracycline", "oxytetracycline", "chlortetracycline", "doxycycline"],
}
MEAT_SP = r"cattle|bovine|buffalo|sheep|goat|pig|horse|rabbit|ruminant"
POUL_SP = r"chicken|poultry|turkey|duck|quail"


def inns(name):
    k = re.sub(r"[^a-z ]", " ", str(name).lower()).replace("sulph", "sulf")
    k = re.sub(r"\b(or|minimum|iu|mg|dried|substance|sodium|hydrochloride|and|its|metabolite)\b", " ", k)
    k = re.sub(r"\s+", " ", k).strip()
    kn = k.replace(" ", "")                                    # words split across lines, e.g. "Oxytetracy / cline"
    for a, v in ALIASES.items():
        if a.replace(" ", "") in kn:
            return v
    return [k.split(" ")[0]] if k else []


def foods_of(header, tissue, narrow=False):
    h, t = str(header or "").lower(), str(tissue or "").lower()
    out = set()
    if "all edible" in t:                                # narrow (D7/D15 sensitivity): terrestrial meat only
        out |= {"meat", "poultry_meat"} | (set() if ("except in fish" in t or narrow) else {"fish", "shrimp_prawn"})
        if "pig" in t:
            out = {"meat"}
    if "milk" in t and "infant" not in t:
        out |= {"milk", "milk_product"}
    if re.search(r"\begg", t):
        out.add("eggs")
    t = t.replace("except in fish", "")                 # D10: the exclusion phrase must not re-add fish below
    if re.search(r"prawn|shrimp", t):
        out.add("shrimp_prawn")
    elif re.search(r"fish|fillet|trout", t) or re.search(r"finfish|trout|fish", h):
        out.add("fish")
    if re.search(r"muscle|liver|kidney|fat|skin|edible tissues", t) and not re.search(r"prawn|fish|fillet|trout", t + h):
        if re.search(MEAT_SP, h):
            out.add("meat")
        elif re.search(POUL_SP, h) or "poultry" in t:
            out.add("poultry_meat")
        elif "not specified" in h or "no specified" in h or not h:
            out |= {"meat", "poultry_meat"}
    if "poultry and egg" in t:
        out |= {"poultry_meat", "eggs"}
    return out


def tolerance_rows(path, period_list, narrow=False):
    df = pd.read_csv(path, dtype=str).fillna("")
    rows = []
    for _, r in df.iterrows():
        drugs = inns(r["sub_drug"] or r["drug_as_printed"])
        for f in foods_of(r["header"], r["food_tissue"], narrow):
            for d in drugs:
                v = float(r["limit_value"])
                for p in period_list:
                    rows.append({"period": p, "drug_inn": d, "food_cat": f, "status": "tolerance", "limit_mg_kg": v,
                                 "basis": f"2.3.2(4) row {r['serial']} p.{r['page']}"})
    return rows


def list_rows():
    L = pd.read_csv(os.path.join(REG, "fssai_lists.csv"), dtype=str).fillna("")
    rows = []
    for _, r in L.iterrows():
        p0 = r["period"].split(" ")[0]
        plist = {"P1": ["P1a", "P1b"], "P1h": ["P1b"]}.get(p0, [p0])   # D10: honey limits from 3 Dec 2014 (P1b) only
        scope = r["food_scope"].lower()
        if "honey" in scope:
            fs = {"honey"}
        else:
            fs = set()
            if re.search(r"sea foods|aquaculture|fish", scope):
                fs |= {"fish", "shrimp_prawn"}
            if "meat" in scope:
                fs.add("meat")
            if "poultry" in scope:
                fs |= {"poultry_meat"}
            if "eggs" in scope:
                fs.add("eggs")
            if "milk and milk products" in scope:
                fs |= {"milk", "milk_product"}
        s = r["substance"].lower()
        members = []
        for cls, mem in CLASS_MEMBERS.items():
            if s.startswith(cls):                    # class names only (plural); 'tetracycline' is the single drug
                members = [m for m in mem if not ("except" in s and m in ("sulfadimethoxine",))]
        if not members:
            members = {"streptomycin and dihydrostreptomycin": ["streptomycin", "dihydrostreptomycin"],
                       "sulfonamides and metabolites": CLASS_MEMBERS["sulfonamides"],
                       "nitrofurans and metabolites": CLASS_MEMBERS["nitrofurans"]}.get(s, [s.split(" (")[0]])
        kind = "prohibited" if (r["kind"] in ("prohibited", "MRPL")) else "tolerance"
        if p0 == "P1" and r["clause"] == "2.3.2(2)":
            kind = "prohibited_processing_units"          # 2011 text: use prohibited 'in any unit processing sea foods'
        val = float(r["limit_value"]) if r["limit_value"] else None
        if val is not None and r["limit_unit"] == "ug/kg":
            val = val / 1000
        for p in plist:
            for f in fs:
                for m in members:
                    rows.append({"period": p, "drug_inn": m, "food_cat": f, "status": kind, "limit_mg_kg": val,
                                 "basis": f"{r['clause']} ({r['kind']})"})
    return rows


def main():
    build(False, "fssai_status_lookup.csv")
    build(True, "fssai_status_lookup_narrow.csv")             # D15: planned narrow-scope sensitivity lookup


def build(narrow, outname):
    rows = tolerance_rows(os.path.join(REG, "fssai_tolerance_P2_2018-07-20.csv"), ["P2"], narrow)
    rows += tolerance_rows(os.path.join(REG, "fssai_tolerance_P3_2025-04-01.csv"), ["P3", "P4"], narrow)
    rows += list_rows()
    # D10: 2024 text - "the use of any antibiotic is not permitted during the honey production": every antibacterial in
    # honey is prohibited in P3/P4 (the MRPL applies where listed; the MRPL rows sort first below)
    W = pd.read_csv(os.path.join(REG, "who_mia_map.csv"))
    for p in ("P3", "P4"):
        for d in W["drug_inn"]:
            rows.append({"period": p, "drug_inn": d, "food_cat": "honey", "status": "prohibited", "limit_mg_kg": None,
                         "basis": "2.3.2(3) (use not permitted in honey production)"})
    A = pd.DataFrame(rows)
    # P4 omits clause (1): drop clause-(1) tolerance rows from P4 (the 2026 table additions are in fssai_lists as P4 rows)
    A = A[~((A["period"] == "P4") & A["basis"].str.startswith("2.3.2(1)"))]
    rank = {"prohibited": 0, "prohibited_processing_units": 1, "tolerance": 2}
    A["r"] = A["status"].map(rank)
    out = (A.sort_values(["r", "limit_mg_kg"]).groupby(["period", "drug_inn", "food_cat"], as_index=False)
           .agg(status=("status", "first"), limit_mg_kg=("limit_mg_kg", "first"), basis=("basis", lambda x: "; ".join(sorted(set(x))))))
    out.to_csv(os.path.join(REG, outname), index=False)
    if narrow:
        return
    print(out.groupby(["period", "status"]).size().unstack(fill_value=0).to_string())
    chk = out[out["drug_inn"].isin(["enrofloxacin", "ciprofloxacin", "colistin", "streptomycin", "oxytetracycline", "chloramphenicol"])
              & out["food_cat"].isin(["milk", "poultry_meat", "shrimp_prawn"])]
    print(chk.pivot_table(index=["drug_inn", "food_cat"], columns="period", values="status", aggfunc="first").fillna("not listed").to_string())


if __name__ == "__main__":
    main()
