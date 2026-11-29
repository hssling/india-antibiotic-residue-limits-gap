"""Backward (reference lists) and forward (citing works) citation searching for the included studies, via OpenAlex.

This replaces hand-searching of reference lists with a complete, reproducible listing (plan section 3: "reference lists
of included studies are hand-searched"; SEARCH_STRATEGY: "citations of included studies"). Candidates already in the
database pool are removed. The rest go through the same transparent keyword gates as the main search (antibiotic or
veterinary drug term AND residue term AND food term), then to title/abstract screening.
Outputs: search/raw/openalex_citations_<date>.json (local), search/citation_candidates.csv (committed, no abstracts),
         data_local/citation_candidates_with_abstracts.csv

Usage:  python -X utf8 -I src/11_citation_chasing.py
"""
import datetime as dt
import json
import os
import re
import time
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
UA = {"User-Agent": "nexus-studies-search/1.0"}
TODAY = dt.date.today().isoformat()
DRUG = r"antibiotic|antimicrobial|veterinary drug|drug residue|tetracycline|sulfonamide|sulphonamide|quinolone|chloramphenicol|nitrofuran|beta-lactam|penicillin|amoxicillin|ampicillin|aminoglycoside|streptomycin|gentamicin|colistin|macrolide|tylosin|erythromycin|enrofloxacin|ciprofloxacin"
RES = r"residu|mrl|maximum residue|tolerance limit"
FOOD = r"milk|dairy|meat|chicken|poultry|broiler|egg|fish|shrimp|prawn|aquaculture|seafood|honey|pork|mutton|chevon"


def get(url):
    for k in range(5):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read())
        except Exception:
            time.sleep(3 + 3 * k)
    raise SystemExit("could not fetch " + url)


def abstract(w):
    inv = w.get("abstract_inverted_index") or {}
    pos = sorted((p, t) for t, ps in inv.items() for p in ps)
    return " ".join(t for _, t in pos)


def work_rows(works, relation, seed):
    out = []
    for w in works:
        out.append({"openalex": w["id"].rsplit("/", 1)[-1], "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
                    "title": w.get("title") or "", "year": w.get("publication_year"),
                    "journal": ((w.get("primary_location") or {}).get("source") or {}).get("display_name", ""),
                    "type": w.get("type"), "relation": relation, "seed": seed,
                    "countries": ";".join(sorted({c for a in w.get("authorships") or [] for c in a.get("countries") or []})),
                    "abstract": abstract(w)})
    return out


def main():
    inc = pd.read_csv(os.path.join(REPO, "search", "included_studies.csv"), dtype=str)
    ta = pd.read_csv(os.path.join(REPO, "search", "screening_title_abstract.csv"), dtype=str).fillna("")
    seeds = ta[ta["record_id"].isin(inc["record_id"])][["record_id", "doi", "title"]]
    rows, raw = [], {}
    for _, s in seeds.iterrows():
        if s["doi"]:
            w = get("https://api.openalex.org/works/doi:" + urllib.parse.quote(s["doi"]))
        else:
            r = get("https://api.openalex.org/works?per-page=1&search=" + urllib.parse.quote(s["title"][:200]))["results"]
            w = r[0] if r else None
        if not w:
            continue
        raw[s["record_id"]] = {"id": w["id"], "referenced_works": w.get("referenced_works", [])}
        refs = [x.rsplit("/", 1)[-1] for x in w.get("referenced_works", [])]
        for i in range(0, len(refs), 50):
            rows += work_rows(get("https://api.openalex.org/works?per-page=50&filter=openalex:" + "|".join(refs[i:i + 50]))["results"],
                              "backward", s["record_id"])
        cur = "*"
        while cur:
            r = get(f"https://api.openalex.org/works?per-page=200&cursor={cur}&filter=cites:{w['id'].rsplit('/', 1)[-1]}")
            rows += work_rows(r["results"], "forward", s["record_id"])
            cur = r["meta"].get("next_cursor") if r["results"] else None
        time.sleep(0.3)
    json.dump({"date": TODAY, "seeds": raw}, open(os.path.join(REPO, "search", "raw", f"openalex_citations_{TODAY}.json"), "w"), indent=1)
    df = pd.DataFrame(rows)
    df = df.groupby("openalex", as_index=False).agg({**{c: "first" for c in df.columns if c not in ("openalex", "relation", "seed")},
                                                     "relation": lambda x: ";".join(sorted(set(x))), "seed": lambda x: ";".join(sorted(set(x)))})
    pool_dois = set(ta["doi"].str.lower()) - {""}
    pool_titles = {re.sub(r"[^a-z0-9]", "", t.lower())[:80] for t in ta["title"]}
    df["in_pool"] = df["doi"].isin(pool_dois) | df["title"].map(lambda t: re.sub(r"[^a-z0-9]", "", str(t).lower())[:80] in pool_titles)
    txt = (df["title"].fillna("") + " " + df["abstract"].fillna("")).str.lower()
    df["gate"] = "off_topic"
    on = txt.str.contains(DRUG) & txt.str.contains(RES) & txt.str.contains(FOOD)
    df.loc[on, "gate"] = "candidate"
    df.loc[df["in_pool"], "gate"] = "already_in_pool"
    df["india_signal"] = df["countries"].str.contains("IN") | txt.str.contains(r"\bindia|indian\b")
    df.insert(0, "cand_id", [f"C{i + 1:04d}" for i in range(len(df))])
    df["ai_decision"], df["ai_reason"], df["author_decision"] = "", "", ""
    df.to_csv(os.path.join(REPO, "data_local", "citation_candidates_with_abstracts.csv"), index=False)
    df.drop(columns=["abstract"]).to_csv(os.path.join(REPO, "search", "citation_candidates.csv"), index=False)
    print("unique works:", len(df), "| gates:", df["gate"].value_counts().to_dict(),
          "| candidates with India signal:", int(((df["gate"] == "candidate") & df["india_signal"]).sum()))


if __name__ == "__main__":
    main()
