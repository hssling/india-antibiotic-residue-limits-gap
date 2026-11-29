"""AI-assisted first pass on the citation-search candidates (deviation D1 applies) and the author verification sheet.

Gate: on-topic candidates (src/11) with an India signal (author country IN, 'India/Indian', or an Indian State/city in
title, abstract or journal) get a proposed decision below; on-topic candidates without an India signal are proposed
'exclude: not India'. The author verifies all India-signal candidates plus a seeded random 20% of the no-signal ones.
Outputs: search/citation_screening.csv (committed, no abstracts), data_local/CITATION_SCREENING_for_author.xlsx

Usage:  python -X utf8 -I src/12_citation_screen.py
"""
import os
import re

import pandas as pd

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsafe import guard_author_file, safe_frame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SEED = 20261129

INCLUDE = {  # field surveys of Indian foods of animal origin with residue testing (pending full text)
    "C0366": "farmed shrimps from Kerala, Tamil Nadu, Karnataka, Andhra Pradesh; Charm II",
    "C0218": "133 cattle milk samples, five districts of Punjab; ELISA tetracyclines",
    "C0381": "milk, organised and unorganised dairy sectors, North Bihar; enrofloxacin",
    "C0533": "milk consumed in Hisar city; tetracyclines; dietary exposure",
    "C0487": "150 commercial honey samples from India; oxytetracycline, erythromycin, chloramphenicol",
    "C0475": "cattle milk, Jaipur, Rajasthan; oxytetracycline screening",
    "C0526": "marketed bovine raw milk; antibiotic residues and dietary risk (location to confirm in full text)",
    "C0529": "chicken meat from farms and retail; enrofloxacin and ciprofloxacin by HPLC (location to confirm)",
    "C0530": "100 raw honey samples from apiaries in Northern India; oxytetracycline, erythromycin, chloramphenicol",
    "C0988": "120 pooled raw milk samples, Palakkad; MIA then Charm (possible overlap with R0036, same district)",
    "C0847": "pork marketed in Guwahati; oxytetracycline and tetracycline, UFLC confirmation",
    "C0946": "bovine milk, Indian consumers; tetracyclines (full text needed)",
    "C0973": "milk and dahi from Hisar, Haryana; oxytetracycline by HPLC",
}
MAYBE = {  # method papers or theses that may include field samples; full text needed
    "C0412": "thesis: tetracycline residues in cow and buffalo milk in Chhattisgarh (no abstract)",
    "C0452": "HPLC method for tetracyclines in milk, 'validated and applied' - field samples?",
    "C0980": "LC-MS/MS method for chicken eggs - field samples?",
    "C0109": "HPLC validation, tetracyclines in poultry meat - field samples?",
    "C0442": "HPLC multi-residue validation in bovine milk - field samples?",
    "C0362": "lateral flow assay for oxytetracycline in milk - field samples?",
    "C0388": "multi-residue antibiotics in milk and dairy farm practices (no abstract; probably Indian thesis)",
    "C0225": "biosensor for tetracyclines in milk and water - field milk samples?",
    "C0689": "milk safety in Andaman and Nicobar Islands - antibiotic residue testing?",
}
NOT_INDIA = {"C0284": "Hyderabad, Sindh (Pakistan): Latifabad and Qasimabad", "C0336": "Nigeria", "C0172": "Brazil",
             "C0544": "imported shrimp tested in USA, India not separated in abstract", "C0614": "Greece",
             "C0697": "Ecuador/Spain", "C0721": "Oman", "C0835": "Kazakhstan/Russia", "C0842": "Nigeria",
             "C0957": "Brazil", "C1001": "Iraq", "C1010": "AMR in Campylobacter, no residues"}


def main():
    d = pd.read_csv(os.path.join(REPO, "data_local", "citation_candidates_with_abstracts.csv"), dtype=str).fillna("")
    src = open(os.path.join(HERE, "01_search.py"), encoding="utf-8").read()
    ns = {}
    exec(src.split("CROSSREF =")[0].split("TODAY =")[1].split("\n", 1)[1], ns)
    places = "|".join(re.escape(p.lower()) for p in ns["STATES"] + ns["CITIES"] + ["tamilnadu", "orissa", "calcutta", "bombay",
                                                                                    "madras", "hisar", "ludhiana", "izatnagar", "karnal", "anand",
                                                                                    "bareilly", "mathura", "nagpur", "jabalpur", "jammu", "srinagar"])
    c = d[d["gate"] == "candidate"].copy()
    txt = (c["title"] + " " + c["abstract"] + " " + c["journal"]).str.lower()
    c["india_gate"] = (c["india_signal"] == "True") | txt.str.contains(places) | c["cand_id"].isin(["C0388", "C0412"])

    def propose(r):
        cid = r["cand_id"]
        if cid in INCLUDE:
            return "include", INCLUDE[cid]
        if cid in MAYBE:
            return "maybe", MAYBE[cid]
        if cid in NOT_INDIA:
            return "exclude", "not India: " + NOT_INDIA[cid]
        if not r["india_gate"]:
            return "exclude", "no India signal (author country, India/Indian, State or city)"
        t = (r["title"] + " " + r["type"]).lower()
        if r["type"] in ("review", "book-chapter") or "review" in t:
            return "exclude", "not a primary study (review or chapter)"
        if re.search(r"zebra ?fish|danio|catla|pharmacokinetic|efficacy", t):
            return "exclude", "experimental animals or toxicity study, not food survey"
        if re.search(r"resistance|campylobacter|ethno|knowledge, attitude|antimicrobial peptide|sers|sensor|metal.organic|framework|innovation", t):
            return "exclude", "no residue survey of food (resistance, practices, or method without field samples)"
        return "exclude", "not a residue survey of Indian food of animal origin (title/abstract)"

    c[["ai_decision", "ai_reason"]] = c.apply(lambda r: pd.Series(propose(r)), axis=1)
    rest = c[~c["india_gate"] & ~c["cand_id"].isin(list(INCLUDE) + list(MAYBE))]
    sample = rest.sample(frac=0.2, random_state=SEED)["cand_id"]
    c["author_check"] = ""
    c.loc[c["india_gate"] | c["cand_id"].isin(list(INCLUDE) + list(MAYBE)), "author_check"] = "verify (India signal or proposed include/maybe)"
    c.loc[c["cand_id"].isin(sample), "author_check"] = f"verify (random 20% of no-India-signal excludes, seed {SEED})"
    keep = ["cand_id", "relation", "seed", "year", "type", "journal", "countries", "title", "doi", "india_gate", "ai_decision",
            "ai_reason", "author_decision", "author_check"]
    c[keep].to_csv(os.path.join(REPO, "search", "citation_screening.csv"), index=False)
    v = c[c["author_check"] != ""].sort_values(["author_check", "ai_decision", "cand_id"])
    readme = ["Study 05 citation search (backward and forward, OpenAlex) - title/abstract verification.",
              "Type include, exclude or maybe in author_decision for every row (same eligibility as before).",
              "Rows marked 'India signal' are all candidates that could be Indian; the rest are a random 20% of proposed "
              "'no India signal' excludes (agreement gives the reliability figure).", "The AI never fills author_decision."]
    guard_author_file(os.path.join(REPO, "data_local", "CITATION_SCREENING_for_author.xlsx"), "verify", ["author_decision"])
    with pd.ExcelWriter(os.path.join(REPO, "data_local", "CITATION_SCREENING_for_author.xlsx"), engine="openpyxl") as w:
        safe_frame(pd.DataFrame({"Instructions": readme})).to_excel(w, sheet_name="READ_ME", index=False)
        safe_frame(v[keep[:9] + ["abstract"] + keep[9:]]).to_excel(w, sheet_name="verify", index=False)
    print("on-topic candidates:", len(c), "| proposals:", c["ai_decision"].value_counts().to_dict(), "| to verify:", len(v))


if __name__ == "__main__":
    main()
