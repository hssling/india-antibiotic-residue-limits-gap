"""Comparator limits (Codex CXM 2-2024, EU 37/2010 consolidated 16.08.2026, EU 2019/1871 RPAs) and WHO MIA 2024 class
for each antibacterial x food category; regulatory map comparison with FSSAI (aim 1).

Sources and provenance: data_raw/comparators/sources.json (parsing scripts in src/comparators/).
Status vocabularies:
  Codex: MRL / RMR (residues should not occur) / no Codex MRL
  EU:    MRL / prohibited (Table 2) / not authorised (absent from Table 1: under the EU positive list a substance
         without an entry may not be used in food-producing animals)
Food mapping follows the same rules as src/13 (D7); the lowest MRL over the species and tissues within a food category
is used (muscle for meat, poultry meat and fish; milk; eggs). Units are ug/kg.
A drug named in another substance's EU sum marker residue (ciprofloxacin in 'sum of enrofloxacin and ciprofloxacin')
takes that MRL (column eu_via_marker; deviation D13.1).
Outputs: regulatory/who_mia_map.csv, regulatory/comparator_lookup.csv, regulatory/regmap_comparison.csv (committed:
derived from public regulatory texts)

Usage:  python -X utf8 -I src/16_comparators.py
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CMP = os.path.join(REPO, "data_raw", "comparators")
REG = os.path.join(REPO, "regulatory")
FOODS = ["milk", "meat", "poultry_meat", "eggs", "fish", "shrimp_prawn", "honey"]
SULFAS = ["sulfadiazine", "sulfamethazine", "sulfamethoxazole", "sulfathiazole", "sulfaquinoxaline", "sulfaclozine",
          "sulfachlorpyridazine", "sulfadoxine", "sulfamerazine", "sulfamethizole", "sulfamethoxypyridazine", "sulfapyridine",
          "sulfafurazole", "sulfamoxole", "sulfabenzamide", "sulfanilamide", "sulfaguanidine", "sulfadimethoxine"]
CLASS_WHO = {"tetracyclines": "HIA", "sulfonamides": "HIA", "diaminopyrimidines": "HIA", "fluoroquinolones": "HPCIA",
             "quinolones": "HPCIA", "aminoglycosides": "CIA", "amphenicols": "HIA", "nitrofurans": "IA",
             "nitroimidazoles": "HIA", "macrolides": "CIA", "polymyxins": "HPCIA"}
CAT = {"Authorized for use in humans only (HUO)": "HUO", "Highest Priority Critically Important (HPCIA)": "HPCIA",
       "Critically Important (CIA)": "CIA", "Highly Important (HIA)": "HIA", "Important (IA)": "IA"}


def who_map():
    w = pd.read_csv(os.path.join(CMP, "who_mia_2024_classes.csv"))
    rows = []
    for _, r in w.iterrows():
        m_ = re.search(r"\((HUO|HPCIA|CIA|HIA|IA)\)", str(r["category"]))
        cat = m_.group(1) if m_ else "not medically important"
        for a in str(r["example_agents"]).split(";"):
            a = re.sub(r"\(.*?\)", "", a).strip().lower()
            if a and "-" not in a:                    # skip fixed combinations such as amoxicillin-clavulanic acid
                rows.append({"drug_inn": a, "who_class": r["class"], "who_category": cat})
    m = pd.DataFrame(rows).drop_duplicates("drug_inn")
    extra = [("benzylpenicillin", "Penicillins (narrow spectrum)", "HIA"), ("dimetridazole", "Nitroimidazoles", "HIA"),
             ("ipronidazole", "Nitroimidazoles", "HIA"), ("nitrofurazone", "Nitrofuran derivatives", "IA"),
             ("sulfamethazine", "Sulfonamides, dihydrofolate reductase inhibitors and combinations", "HIA"),
             ("trimethoprim", "Sulfonamides, dihydrofolate reductase inhibitors and combinations", "HIA"),
             ("oxolinic acid", "Quinolones", "HPCIA"), ("nalidixic acid", "Quinolones", "HPCIA")]
    for d, c, cat in extra:
        if d not in set(m["drug_inn"]):
            m.loc[len(m)] = [d, c, cat]
    return m


def codex_foods(species, tissue):
    s, t = str(species).lower(), str(tissue).lower()
    if "prawn" in s or "shrimp" in s:
        return {"shrimp_prawn"} if "muscle" in t or t else set()
    if re.search(r"fish|trout|salmon", s):
        return {"fish"} if re.search(r"muscle|fillet", t) else set()
    if "milk" in t:
        return {"milk"}
    if "egg" in t:
        return {"eggs"}
    if "muscle" in t:
        if re.search(r"chicken|poultry|turkey|duck|quail", s):
            return {"poultry_meat"}
        if re.search(r"cattle|sheep|goat|pig|swine|rabbit|ruminant", s):
            return {"meat"}
        if "not specified" in s:
            return {"meat", "poultry_meat"}
    return set()


def eu_foods(species, tissue):
    s, t = str(species).lower(), str(tissue).lower()
    allsp = "all food" in s or "all other food" in s
    fish_ok = (allsp and "except fin fish" not in s) or "fin fish" in s or "salmonidae" in s
    out = set()
    if "milk" in t and (allsp or re.search(r"mammal|ruminant|bovine|ovine|caprine", s)):
        out.add("milk")
    if "egg" in t and (allsp or re.search(r"poultry|chicken|turkey", s)):
        out.add("eggs")
    if "muscle" in t:
        if allsp or re.search(r"mammal|ruminant|bovine|ovine|caprine|porcine|equidae|rabbit", s):
            out.add("meat")
        if allsp or re.search(r"poultry|chicken|turkey", s):
            out.add("poultry_meat")
        if fish_ok:
            out.add("fish")
        if allsp and "except fin fish" not in s:
            out.add("shrimp_prawn")                   # all food-producing species include crustaceans
    return out


def inns_of(name):
    n = str(name).lower()
    if n.startswith("sulfonamides"):
        return SULFAS
    if "chlortetracycline/oxytetracycline/tetracycline" in n or n == "tetracyclines":
        return ["chlortetracycline", "oxytetracycline", "tetracycline"]
    if "dihydrostreptomycin/streptomycin" in n:
        return ["dihydrostreptomycin", "streptomycin"]
    if "benzylpenicillin" in n:
        return ["benzylpenicillin"]
    if "sulfadimidine" in n:
        return ["sulfamethazine"]
    if n.startswith("neomycin"):
        return ["neomycin"]
    return [n.strip()]


def main():
    W = who_map()
    W.to_csv(os.path.join(REG, "who_mia_map.csv"), index=False)
    c = pd.read_csv(os.path.join(CMP, "codex_cxmrl2.csv"))
    c = c[c["antimicrobial_flag"] == "yes"]
    rows = []
    for _, r in c.iterrows():
        v = pd.to_numeric(r["mrl_ug_per_kg"], errors="coerce")
        for f in codex_foods(r["species"], r["tissue"]):
            for d in inns_of(r["drug"]):
                rows.append({"drug_inn": d, "food_cat": f, "codex_mrl": v})
    C = pd.DataFrame(rows).groupby(["drug_inn", "food_cat"], as_index=False)["codex_mrl"].min()
    e = pd.read_csv(os.path.join(CMP, "eu_37_2010_antimicrobials.csv"))
    L0 = pd.read_csv(os.path.join(REG, "fssai_status_lookup.csv"))
    known = set(L0["drug_inn"]) | set(W["drug_inn"])
    rows = []
    for _, r in e.iterrows():
        v = pd.to_numeric(r["mrl_ug_per_kg"], errors="coerce")
        own = inns_of(r["substance"])
        # D13.1: a separate drug named in a sum marker residue ("Sum of enrofloxacin and ciprofloxacin") is covered by
        # that MRL for the same species and tissue; whole-word match, so metabolites such as 3-O-acetyltylosin do not count
        marker = str(r["marker_residue"]).lower()
        also = [k for k in known if k not in own and marker.startswith("sum of")
                and re.search(r"(?<![\w-])" + re.escape(k) + r"(?![\w-])", marker)]
        for f in eu_foods(r["species"], r["tissue"]):
            for d in own:
                rows.append({"drug_inn": d, "food_cat": f, "eu_mrl": v, "eu_via_marker": ""})
            for d in also:
                rows.append({"drug_inn": d, "food_cat": f, "eu_mrl": v, "eu_via_marker": r["substance"].lower()})
    E = (pd.DataFrame(rows).sort_values("eu_mrl").groupby(["drug_inn", "food_cat"], as_index=False)
         .agg(eu_mrl=("eu_mrl", "min"), eu_via_marker=("eu_via_marker", "first")))
    rmr = {x.lower() for x in pd.read_csv(os.path.join(CMP, "codex_rmr.csv"))["drug"]}
    t2 = " ".join(pd.read_csv(os.path.join(CMP, "eu_37_2010_table2.csv"))["pharmacologically_active_substance"].str.lower())
    eu_proh = {"chloramphenicol", "dimetridazole", "metronidazole", "ronidazole", "dapsone", "chlorpromazine"} | \
              ({"furazolidone", "nitrofurazone", "furaltadone", "nitrofurantoin"} if "nitrofurans" in t2 else set())
    codex_rmr = set()
    for x in rmr:
        if "nitrofur" in x or "furazolidone" in x:
            codex_rmr |= {"furazolidone", "nitrofurazone", "furaltadone", "nitrofurantoin"}
        codex_rmr.add(x.split(" (")[0])

    L = pd.read_csv(os.path.join(REG, "fssai_status_lookup.csv"))
    drugs = sorted(set(L["drug_inn"]) | set(C["drug_inn"]) | set(E["drug_inn"]) | eu_proh)
    grid = pd.MultiIndex.from_product([drugs, FOODS], names=["drug_inn", "food_cat"]).to_frame(index=False)
    G = grid.merge(C, how="left").merge(E, how="left").merge(W, how="left")
    G["codex_status"] = G.apply(lambda r: "MRL" if pd.notna(r["codex_mrl"]) else ("RMR" if r["drug_inn"] in codex_rmr else "no Codex MRL"), axis=1)
    G["eu_status"] = G.apply(lambda r: "prohibited" if r["drug_inn"] in eu_proh else ("MRL" if pd.notna(r["eu_mrl"]) else "not authorised"), axis=1)
    G.to_csv(os.path.join(REG, "comparator_lookup.csv"), index=False)

    # Regulatory map comparison (antimicrobials with a WHO category or a comparator entry), FSSAI P2 and P3
    am = G[G["who_category"].notna() & (G["who_category"] != "not medically important")]
    out = []
    for p in ("P2", "P3"):
        Lp = L[L["period"] == p][["drug_inn", "food_cat", "status", "limit_mg_kg"]]
        M = am.merge(Lp, how="left", on=["drug_inn", "food_cat"])
        M["fssai_status"] = M["status"].fillna("not listed")
        M["fssai_ug_kg"] = M["limit_mg_kg"] * 1000
        M["period"] = p
        for ref in ("codex", "eu"):
            both = M["fssai_status"].eq("tolerance") & M[f"{ref}_status"].eq("MRL")
            M.loc[both, f"ratio_fssai_{ref}"] = M.loc[both, "fssai_ug_kg"] / M.loc[both, f"{ref}_mrl"]
        out.append(M.drop(columns=["status", "limit_mg_kg"]))
    R = pd.concat(out)
    R.to_csv(os.path.join(REG, "regmap_comparison.csv"), index=False)
    lim = R[R["food_cat"].isin(["milk", "meat", "poultry_meat", "eggs", "fish", "shrimp_prawn"])]
    print("pairs with a limit, by framework (medically important antimicrobials x 6 foods):")
    for p in ("P2", "P3"):
        x = lim[lim["period"] == p]
        print(p, "FSSAI tolerance", int((x["fssai_status"] == "tolerance").sum()), "| FSSAI prohibited", int((x["fssai_status"] == "prohibited").sum()),
              "| Codex MRL", int((x["codex_status"] == "MRL").sum()), "| EU MRL", int((x["eu_status"] == "MRL").sum()))
        for ref in ("codex", "eu"):
            rr = x[f"ratio_fssai_{ref}"].dropna()
            print(f"   vs {ref}: n={len(rr)} stricter={int((rr < 0.999).sum())} equal={int(((rr >= 0.999) & (rr <= 1.001)).sum())} more permissive={int((rr > 1.001).sum())}")


if __name__ == "__main__":
    main()
