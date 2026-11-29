"""Compare the two independent extractions (deviation D4) field by field.

Pass 1: data_local/ft_screen/batch_*.json (records the author included). Pass 2: data_local/extraction_pass2/batch_*.json.
Rows are paired within a record by canonical food x drug (keyword normalisation), then by n_tested, using greedy
best-score matching; unpaired rows are listed for reconciliation.

Outputs:
  data_local/EXTRACTION_RECONCILIATION.xlsx  pairs (both values and quotes, mismatch marks), unpaired rows
  search/extraction_agreement.json           agreement statistics (no copyrighted text; committed)

Usage:  python -X utf8 -I src/07_compare_extractions.py [round2]
"""
import glob
import sys
import json
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LOCAL = os.path.join(REPO, "data_local")
NUM = ["n_tested", "n_positive", "n_above_limit", "limit_value", "conc_mean", "conc_median", "conc_min", "conc_max"]

FOODS = [("honey", "honey"), ("shrimp|prawn|vannamei|monodon", "shrimp/prawn"), ("fish", "fish"), ("egg", "eggs"),
         ("pork|pig", "pork"), ("chicken|broiler|poultry", "poultry meat"), ("meat|muscle", "meat"),
         ("milk|dairy", "milk")]
DRUGS = ["oxytetracycline", "chlortetracycline", "doxycycline", "tetracycline", "enrofloxacin", "ciprofloxacin",
         "norfloxacin", "ofloxacin", "levofloxacin", "amoxicillin", "ampicillin", "penicillin", "cloxacillin",
         "ceftiofur", "cef", "gentamicin", "streptomycin", "neomycin", "kanamycin", "sulfamethoxazole",
         "sulfamethazine", "sulfadiazine", "sulfadimidine", "sulfamethoxypyridazine", "sulfa", "sulpha", "trimethoprim",
         "chloramphenicol", "florfenicol", "nitrofur", "furazolidone", "aoz", "amoz", "sem", "ahd", "colistin",
         "erythromycin", "tylosin", "azithromycin", "macrolide", "beta-lactam", "quinolone", "aminoglycoside",
         "any antibiotic", "multiclass", "panel"]


def canon_food(s):
    s = str(s or "").lower()
    base = next((v for k, v in FOODS if re.search(k, s)), s[:20])
    if base == "milk":
        base += "|" + ("pasteur" if "pasteur" in s else "individual" if "individual" in s else "")
    return base


def canon_drug(s):
    s = str(s or "").lower()
    s = s.replace("sulph", "sulf").replace("sulfadimidine", "sulfamethazine").replace("sulfamethiazole", "sulfamethizole")
    hits = [d for d in DRUGS if d in s]
    return hits[0] if hits else s[:25]


def num(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    m = re.search(r"-?\d+(\.\d+)?", str(v).replace(",", ""))
    return float(m.group()) if m else None


def load(pattern, include):
    rows = []
    for p in sorted(glob.glob(pattern)):
        for r in json.load(open(p, encoding="utf-8")):
            if r["record_id"] not in include:
                continue
            for i, x in enumerate(r.get("results") or [], 1):
                rows.append({"record_id": r["record_id"], "row": i, **x,
                             "food_c": canon_food(f"{x.get('food')} {x.get('species')}"),
                             "drug_c": canon_drug(f"{x.get('drug')} {x.get('drug_class') or ''}" if not x.get("drug") else x.get("drug"))})
    return pd.DataFrame(rows)


def score(a, b):
    s = 3 * (a["food_c"] == b["food_c"]) + 3 * (a["drug_c"] == b["drug_c"])
    s += 2 * (num(a.get("n_tested")) is not None and num(a.get("n_tested")) == num(b.get("n_tested")))
    s += 1 * (num(a.get("n_positive")) is not None and num(a.get("n_positive")) == num(b.get("n_positive")))
    return s


def main():
    rnd = sys.argv[1] if len(sys.argv) > 1 else ""            # "round2" -> citation + grey records
    sfx, pat = (f"_{rnd}", f"{rnd}_*.json") if rnd else ("", "batch_*.json")
    inc = set(pd.read_csv(os.path.join(REPO, "search", f"included_studies{sfx}.csv"), dtype=str)["record_id"])
    p1 = load(os.path.join(LOCAL, "ft_screen", pat), inc)
    p2 = load(os.path.join(LOCAL, "extraction_pass2", pat), inc)
    missing2 = sorted(inc - set(p2["record_id"])) if len(p2) else sorted(inc)
    pairs, un1, un2 = [], [], []
    for rid in sorted(inc):
        a = p1[p1["record_id"] == rid].to_dict("records")
        b = p2[p2["record_id"] == rid].to_dict("records") if len(p2) else []
        cand = sorted(((score(x, y), i, j) for i, x in enumerate(a) for j, y in enumerate(b)), reverse=True)
        ua, ub = set(range(len(a))), set(range(len(b)))
        for s, i, j in cand:
            if s >= 6 and i in ua and j in ub:          # same food and same drug at least
                ua.discard(i); ub.discard(j)
                x, y = a[i], b[j]
                rec = {"record_id": rid, "food": x["food_c"], "drug": x["drug_c"], "p1_row": x["row"], "p2_row": y["row"]}
                for f in NUM:
                    v1, v2 = num(x.get(f)), num(y.get(f))
                    rec[f + "_p1"], rec[f + "_p2"] = v1, v2
                    rec[f + "_match"] = "" if v1 == v2 else "MISMATCH"
                rec["p1_quotes"], rec["p2_quotes"] = json.dumps(x.get("quotes"), ensure_ascii=False), json.dumps(y.get("quotes"), ensure_ascii=False)
                rec["p1_location"], rec["p2_location"] = x.get("location"), y.get("location")
                pairs.append(rec)
        un1 += [{"record_id": rid, "pass": 1, "row": a[i]["row"], "food": a[i].get("food"), "species": a[i].get("species"),
                 "drug": a[i].get("drug"), "n_tested": a[i].get("n_tested"), "n_positive": a[i].get("n_positive"),
                 "location": a[i].get("location")} for i in sorted(ua)]
        un2 += [{"record_id": rid, "pass": 2, "row": b[j]["row"], "food": b[j].get("food"), "species": b[j].get("species"),
                 "drug": b[j].get("drug"), "n_tested": b[j].get("n_tested"), "n_positive": b[j].get("n_positive"),
                 "location": b[j].get("location")} for j in sorted(ub)]
    P = pd.DataFrame(pairs)
    stats = {"records": len(inc), "records_missing_pass2": missing2, "rows_pass1": len(p1), "rows_pass2": len(p2),
             "paired_rows": len(P), "unpaired_pass1": len(un1), "unpaired_pass2": len(un2), "fields": {}}
    tot_n = tot_agree = 0
    for f in NUM:
        if not len(P):
            break
        both = P[P[f + "_p1"].notna() | P[f + "_p2"].notna()]
        agree = int((both[f + "_match"] == "").sum())
        stats["fields"][f] = {"compared": len(both), "exact_agreement": agree}
        tot_n += len(both); tot_agree += agree
    stats["overall_exact_agreement"] = f"{tot_agree}/{tot_n}" + (f" ({100 * tot_agree / tot_n:.1f}%)" if tot_n else "")
    stats["records_with_any_mismatch_or_unpaired"] = sorted(set(P.loc[(P.filter(like="_match") == "MISMATCH").any(axis=1), "record_id"]) if len(P) else set()
                                                           | {u["record_id"] for u in un1 + un2})
    with pd.ExcelWriter(os.path.join(LOCAL, f"EXTRACTION_RECONCILIATION{sfx}.xlsx"), engine="openpyxl") as w:
        P.to_excel(w, sheet_name="pairs", index=False)
        pd.DataFrame(un1 + un2).to_excel(w, sheet_name="unpaired", index=False)
    json.dump(stats, open(os.path.join(REPO, "search", f"extraction_agreement{sfx}.json"), "w"), indent=1)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
