"""A7 (post hoc, D12): analytical methods used by the domestic residue surveys.

Each extracted result row is assigned one or more technique families from its `method_detail` text; a survey uses a
family if any of its rows does. Confirmatory status comes from the extraction field `method_type`; method validation
(LOD and LOQ stated) and handling of results below the LOQ from quality ratings Q6 and Q7.

Outputs (data_local/outputs/): methods_by_study.csv, methods_summary.csv, methods_summary.json
Usage:  python -X utf8 -I src/24_methods.py
"""
import json
import os
import re

import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(REPO, "data", "extracted")
OUT = os.path.join(REPO, "data_local", "outputs")

# order = display order; patterns are tested on every row, so a row can belong to several families
FAMILIES = [
    ("lcms", "LC-MS/MS", r"MS/MS|tandem MS|LC-MS|UHPLC-MS"),
    ("hplc", "HPLC with UV, DAD, PDA or FLD detection", r"(?<![A-Za-z])(?:RP-|U)?HPLC(?!-MS)|UFLC|HPLC system"),
    ("rapid", "Rapid kits and immunoassays (ELISA, receptor or lateral-flow)",
     r"ELISA|immunogold|Charm|Unisensor|TriTest|BIOEASY|lateral-flow|receptor"),
    ("mi", "Microbial inhibition tests", r"[Mm]icrobial inhibition|[Mm]icrobiological assay|Bacillus|spore|Premi Test|"
                                         r"agar well|agar diffusion|paper-disc"),
    ("other", "Other chemical tests (TLC, fluorimetry)", r"\bTLC\b|fluorimetric"),
    ("nd", "Technique not described (some or all results)", r"test method not described|technique, LOD and LOQ not stated"),
]
# rows naming an HPLC-MS/MS instrument must not also count as HPLC-UV; checked explicitly below
MS_ONLY = re.compile(r"UHPLC-MS/MS|LC-MS/MS")


def families(text):
    fam = {k for k, _, pat in FAMILIES if re.search(pat, text)}
    if MS_ONLY.search(text) and not re.search(r"HPLC-(UV|DAD|PDA|FLD)|HPLC \(", text):
        fam.discard("hplc")
    return fam


def read(name):
    a = pd.read_csv(os.path.join(EXT, f"{name}.csv"), keep_default_na=False)
    b = pd.read_csv(os.path.join(EXT, f"{name}_round2.csv"), keep_default_na=False)
    return pd.concat([a, b], ignore_index=True)


def main():
    S = read("studies_checked")
    R = read("results_checked")
    surveys = S[S["evidence_type"] == "survey"].drop_duplicates("record_id").set_index("record_id")
    R = R[R["record_id"].isin(surveys.index)].copy()
    R["fam"] = R["method_detail"].map(families)
    empty = R[R["fam"].map(len) == 0]
    if len(empty):
        raise SystemExit(f"rows without a technique family: {empty[['record_id', 'method_detail']].values.tolist()}")
    rows = []
    for rid, g in R.groupby("record_id"):
        fam = set().union(*g["fam"])
        rows.append({"record_id": rid, **{k: int(k in fam) for k, _, _ in FAMILIES},
                     "n_families": len(fam - {"nd"}),
                     "confirmatory": int((g["method_type"] == "confirmatory").any()),
                     "status": ("confirmatory" if (g["method_type"] == "confirmatory").any() else
                                "not described" if fam == {"nd"} else "screening only"),
                     "tlc": int(any(re.search(r"\bTLC\b", t) for t in g["method_detail"])),
                     "foods": ";".join(sorted(set(g["food_cat"]) - {""})),
                     "Q6_validated_lod_loq": surveys.at[rid, "Q6_rating"],
                     "Q7_below_loq_handling": surveys.at[rid, "Q7_rating"]})
    B = pd.DataFrame(rows).sort_values("record_id")
    missing = sorted(set(surveys.index) - set(B["record_id"]))
    if missing:
        raise SystemExit(f"surveys without result rows: {missing}")
    c = B[B["confirmatory"] == 1]
    if ((c["lcms"] == 0) & (c["hplc"] == 0)).any():          # 'confirmed by chromatography' must hold for every survey
        raise SystemExit("a confirmatory survey has no chromatographic technique")
    B.to_csv(os.path.join(OUT, "methods_by_study.csv"), index=False)

    summ = []
    for k, label, _ in FAMILIES:
        u = B[B[k] == 1]
        only = u[(u["n_families"] == 1)] if k != "nd" else u.iloc[0:0]
        summ.append({"family": k, "label": label, "surveys": len(u), "only_family": len(only),
                     "foods": ", ".join(sorted({f for s in u["foods"] for f in s.split(";") if f})),
                     "q6_yes": int((u["Q6_validated_lod_loq"] == "yes").sum())})
    T = pd.DataFrame(summ)
    T.to_csv(os.path.join(OUT, "methods_summary.csv"), index=False)
    conf = B[B["confirmatory"] == 1]
    J = {"n_surveys": len(B),
         "confirmatory_surveys": len(conf),
         "screening_only_surveys": int((B["status"] == "screening only").sum()),
         "not_described_surveys": int((B["status"] == "not described").sum()),
         "lcms_surveys": int(B["lcms"].sum()),
         "hplc_surveys": int(B["hplc"].sum()),
         "screening_family_surveys": int(((B["rapid"] == 1) | (B["mi"] == 1)).sum()),
         # surveys with no chromatographic method at all (no LC-MS/MS, HPLC or TLC), excluding 'not described'
         "non_chromatographic_only": int(((B["lcms"] == 0) & (B["hplc"] == 0) & (B["tlc"] == 0) & (B["status"] != "not described")).sum()),
         "q6_yes": int((B["Q6_validated_lod_loq"] == "yes").sum()),
         "q6_yes_confirmatory": int((conf["Q6_validated_lod_loq"] == "yes").sum()),
         "q7_yes": int((B["Q7_below_loq_handling"] == "yes").sum()),
         "by_family": {r["family"]: {"surveys": r["surveys"], "only": r["only_family"], "q6_yes": r["q6_yes"]} for r in summ}}
    json.dump(J, open(os.path.join(OUT, "methods_summary.json"), "w"), indent=1)
    print(T.to_string(index=False))
    print(json.dumps({k: v for k, v in J.items() if k != "by_family"}, indent=1))


if __name__ == "__main__":
    main()
