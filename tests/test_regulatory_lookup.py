"""Known facts from the official texts (regulatory/sources.csv) that the FSSAI status lookup must reproduce.

Run:  python -X utf8 -I -m pytest tests -q      (or: python -X utf8 -I tests/test_regulatory_lookup.py)
Each fact cites where it is printed, so a failing test points to the source to re-read.
"""
import os

import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = pd.read_csv(os.path.join(REPO, "regulatory", "fssai_status_lookup.csv"))
LOOK = {(r.period, r.drug_inn, r.food_cat): (r.status, r.limit_mg_kg) for r in L.itertuples()}


def status(p, d, f):
    return LOOK.get((p, d, f), ("not listed", None))


def test_2011_seafood_clause_1():  # 2.3.2(1): tetracycline 0.1, oxytetracycline 0.1, trimethoprim 0.05, oxolinic acid 0.3
    assert status("P1a", "tetracycline", "shrimp_prawn") == ("tolerance", 0.1)
    assert status("P1b", "tetracycline", "shrimp_prawn") == ("tolerance", 0.1)
    assert status("P1a", "oxolinic acid", "fish") == ("tolerance", 0.3)
    assert status("P1a", "doxycycline", "fish")[0] == "not listed"          # clause names tetracycline, not the class


def test_p1_processing_unit_ban():  # 2011 2.3.2(2): use prohibited in units processing sea foods (incl. fluoroquinolones)
    assert status("P1b", "enrofloxacin", "shrimp_prawn")[0] == "prohibited_processing_units"
    assert status("P1a", "chloramphenicol", "milk")[0] == "not listed"


def test_2018_prohibited_list_excludes_milk():  # compendium vV 2.3.2(2): meat, poultry and eggs, sea foods
    assert status("P2", "chloramphenicol", "poultry_meat") == ("prohibited", 0.0003)
    assert status("P2", "chloramphenicol", "milk")[0] == "not listed"


def test_2018_colistin_and_fluoroquinolone_limits():  # 2018 table: colistin, (dihydro)streptomycin, enrofloxacin listed
    assert status("P2", "colistin", "milk")[0] == "tolerance"
    assert status("P2", "streptomycin", "milk")[0] == "tolerance"
    assert status("P2", "enrofloxacin", "poultry_meat")[0] == "tolerance"


def test_2024_amendment():  # 2024 gazette: 14 prohibited groups incl. colistin, streptomycin; milk now covered
    assert status("P3", "colistin", "poultry_meat") == ("prohibited", 0.001)
    assert status("P3", "streptomycin", "milk")[0] == "prohibited"
    assert status("P3", "chloramphenicol", "milk") == ("prohibited", 0.0003)
    assert status("P3", "enrofloxacin", "poultry_meat")[0] == "not listed"   # dropped from the 49-row table
    assert status("P3", "oxytetracycline", "milk") == ("tolerance", 0.1)      # table row 7, cattle milk 0.1


def test_honey():  # honey table from 3 Dec 2014 (LOQ 5 ug/kg); 2024: no antibiotic use, MRPL 10 ug/kg
    assert status("P2", "enrofloxacin", "honey") == ("tolerance", 0.005)
    assert status("P3", "enrofloxacin", "honey") == ("prohibited", 0.01)
    assert status("P3", "chloramphenicol", "honey") == ("prohibited", 0.0003)
    assert status("P3", "doxycycline", "honey")[0] == "prohibited"           # 2024: no antibiotic use in honey production
    assert status("P1a", "enrofloxacin", "honey")[0] == "not listed"         # honey limits only from 3 Dec 2014 (P1b)
    assert status("P1b", "enrofloxacin", "honey") == ("tolerance", 0.005)


def test_2026_amendment():  # 2026 gazette: 2.3.2(1) omitted; trimethoprim seafood 0.05 (row 45); oxolinic acid 0.3 (row 50)
    assert status("P4", "trimethoprim", "shrimp_prawn") == ("tolerance", 0.05)
    assert status("P4", "oxolinic acid", "fish") == ("tolerance", 0.3)
    assert status("P4", "tetracycline", "fish")[0] == "not listed"          # only clause (1) listed it for fish
    assert status("P4", "oxytetracycline", "fish") == ("tolerance", 0.2)    # table row 7 sub-row 'Oxytetracycline - Fish'


def test_except_in_fish_scope():  # 'All edible animal tissues except in fish' must not cover fish (audit I6)
    assert status("P3", "apramycin", "fish")[0] == "not listed"
    assert status("P3", "sulfaquinoxaline", "fish")[0] == "not listed"
    assert status("P3", "trimethoprim", "fish") == ("tolerance", 0.05)       # clause (1) seafood, not the 0.01 tissue row
    assert status("P3", "apramycin", "meat")[0] == "tolerance"


def test_cefquinome_recognised():  # 2018 table prints 'Cefquinone Sulphate' (audit minor 4)
    assert any(d == "cefquinome" for (p, d, f) in LOOK if p == "P2")


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            n += 1
    print(f"{n} test groups passed")
