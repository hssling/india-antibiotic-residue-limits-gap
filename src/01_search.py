"""Run the frozen search strategy (docs/SEARCH_STRATEGY.md): PubMed, Europe PMC and Crossref.

Raw responses are saved under search/raw/<source>_<date>.json with the exact query; a de-duplicated record pool is
written to search/pool.csv (bibliographic metadata only). Grey literature and reference-list searching are recorded
separately (search/grey_sources.csv, filled by hand with the URL and date of each source).

Usage:  python -I src/01_search.py
"""
import datetime as dt
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RAW = os.path.join(REPO, "search", "raw")
UA = {"User-Agent": "nexus-studies-search/1.0"}
TODAY = dt.date.today().isoformat()

STATES = ["Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana",
          "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
          "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
          "Uttar Pradesh", "Uttarakhand", "West Bengal", "Andaman and Nicobar", "Chandigarh", "Dadra and Nagar Haveli",
          "Daman and Diu", "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry"]
CITIES = ["Mumbai", "Kolkata", "Chennai", "Hyderabad", "Bengaluru", "Bangalore", "Ahmedabad", "Pune", "Ludhiana", "Kochi",
          "Guwahati"]
DRUGS = ["antibiotic*", "antimicrobial*", '"veterinary drug*"', '"drug residue*"', "tetracycline*", "oxytetracycline",
         "chlortetracycline", "doxycycline", "sulfonamide*", "sulphonamide*", "sulfa*", "quinolone*", "fluoroquinolone*",
         "enrofloxacin", "ciprofloxacin", "chloramphenicol", "nitrofuran*", '"beta-lactam*"', "penicillin*", "amoxicillin",
         "ampicillin", "aminoglycoside*", "gentamicin", "streptomycin", "colistin", "macrolide*", "tylosin", "erythromycin"]
RES = ["residue*", "MRL", '"maximum residue limit*"', '"tolerance limit*"']
FOODS = ["milk", "dairy", "meat", "chicken", "poultry", "broiler*", "egg", "eggs", "fish", "shrimp*", "prawn*",
         "aquaculture", "seafood", "honey", "pork", "mutton", "chevon"]
PLACES = ["India", "Indian"] + STATES + CITIES
CROSSREF = ["antibiotic residues milk India", "antibiotic residues dairy India", "antibiotic residues chicken meat India",
            "antibiotic residues poultry India", "antibiotic residues broiler India", "antibiotic residues eggs India",
            "antibiotic residues fish India", "antibiotic residues shrimp India", "antibiotic residues honey India",
            "tetracycline residues India", "sulfonamide residues India", "fluoroquinolone residues India",
            "chloramphenicol residues India", "nitrofuran residues India", "veterinary drug residues India"]


def get(url):
    for k in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read().decode("utf-8")
        except Exception:
            time.sleep(3 + 3 * k)
    raise SystemExit("could not fetch " + url)


def tiab(terms):
    return "(" + " OR ".join(f"{t}[tiab]" for t in terms) + ")"


def pubmed_query():
    q = "(" + " OR ".join([f"{t}[tiab]" for t in DRUGS] + ['"Anti-Bacterial Agents"[mh]', '"Drug Residues"[mh]']) + ")"
    q += " AND (" + " OR ".join([f"{t}[tiab]" for t in RES] + ['"Drug Residues"[mh]']) + ")"
    q += " AND (" + " OR ".join([f"{t}[tiab]" for t in FOODS] + ['"Food Contamination"[mh]', '"Food Analysis"[mh]']) + ")"
    q += " AND (" + " OR ".join([f'"{p}"[tiab]' if " " in p else f"{p}[tiab]" for p in PLACES] + ["India[mh]"]) + ")"
    return q


def epmc_query():
    blk = lambda terms: "TITLE_ABS:(" + " OR ".join(terms) + ")"  # noqa: E731
    places = [f'"{p}"' if " " in p else p for p in PLACES]
    return " AND ".join([blk(DRUGS), blk(RES), blk(FOODS), blk(places)])


def norm(t):
    t = unicodedata.normalize("NFKD", str(t or "")).lower()
    return re.sub(r"[^a-z0-9]", "", t)[:120]


def run_pubmed():
    q = pubmed_query()
    E = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    ids = json.loads(get(E + "esearch.fcgi?db=pubmed&retmode=json&retmax=10000&term=" + urllib.parse.quote(q)))["esearchresult"]["idlist"]
    recs = []
    for i in range(0, len(ids), 200):
        s = json.loads(get(E + "esummary.fcgi?db=pubmed&retmode=json&id=" + ",".join(ids[i:i + 200])))["result"]
        for k in ids[i:i + 200]:
            r = s[k]
            doi = next((a["value"] for a in r.get("articleids", []) if a["idtype"] == "doi"), "")
            recs.append({"source": "pubmed", "pmid": k, "doi": doi.lower(), "year": r.get("pubdate", "")[:4],
                         "journal": r.get("fulljournalname", ""), "authors": "; ".join(a["name"] for a in r.get("authors", [])),
                         "title": r.get("title", "")})
        time.sleep(0.4)
    json.dump({"query": q, "date": TODAY, "ids": ids, "records": recs}, open(os.path.join(RAW, f"pubmed_{TODAY}.json"), "w", encoding="utf-8"), indent=1)
    return recs


def run_epmc():
    q = epmc_query()
    base = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=1000&resultType=core&query="
    cur, recs = "*", []
    while True:
        r = json.loads(get(base + urllib.parse.quote(q) + "&cursorMark=" + urllib.parse.quote(cur)))
        for x in r["resultList"]["result"]:
            recs.append({"source": "europepmc", "pmid": x.get("pmid", ""), "doi": (x.get("doi") or "").lower(),
                         "year": str(x.get("pubYear", "")), "journal": (x.get("journalInfo") or {}).get("journal", {}).get("title", "") or x.get("bookOrReportDetails", {}).get("publisher", ""),
                         "authors": x.get("authorString", ""), "title": x.get("title", ""), "epmc_id": f"{x.get('source')}:{x.get('id')}",
                         "abstract": x.get("abstractText", "")})
        nxt = r.get("nextCursorMark")
        if not nxt or nxt == cur or not r["resultList"]["result"]:
            break
        cur = nxt
        time.sleep(0.4)
    json.dump({"query": q, "date": TODAY, "hitCount": len(recs), "records": recs}, open(os.path.join(RAW, f"europepmc_{TODAY}.json"), "w", encoding="utf-8"), indent=1)
    return recs


def run_crossref():
    recs, raw = [], {}
    for q in CROSSREF:
        url = ("https://api.crossref.org/works?rows=100&select=DOI,title,container-title,issued,author,type&query.bibliographic="
               + urllib.parse.quote(q))
        items = json.loads(get(url))["message"]["items"]
        raw[q] = items
        for x in items:
            recs.append({"source": "crossref", "pmid": "", "doi": x["DOI"].lower(), "year": str((x.get("issued", {}).get("date-parts") or [[""]])[0][0] or ""),
                         "journal": (x.get("container-title") or [""])[0], "type": x.get("type", ""),
                         "authors": "; ".join(f"{a.get('family', '')} {a.get('given', '')}".strip() for a in x.get("author", [])),
                         "title": (x.get("title") or [""])[0], "crossref_query": q})
        time.sleep(1)
    json.dump({"queries": CROSSREF, "date": TODAY, "results": raw}, open(os.path.join(RAW, f"crossref_{TODAY}.json"), "w", encoding="utf-8"), indent=1)
    return recs


def main():
    os.makedirs(RAW, exist_ok=True)
    allr = run_pubmed() + run_epmc() + run_crossref()
    df = pd.DataFrame(allr)
    df["key"] = df.apply(lambda r: r["doi"] if r["doi"] else ("pmid:" + str(r["pmid"]) if r["pmid"] else "t:" + norm(r["title"])), axis=1)
    df["tkey"] = df["title"].map(norm)
    # de-duplicate on DOI, then PMID, then normalised title
    groups, seen = {}, {}
    for i, r in df.iterrows():
        ks = [k for k in (r["doi"], f"pmid:{r['pmid']}" if r["pmid"] else "", "t:" + r["tkey"] if len(r["tkey"]) > 25 else "") if k]
        gid = next((seen[k] for k in ks if k in seen), None)
        if gid is None:
            gid = len(groups)
            groups[gid] = []
        groups[gid].append(i)
        for k in ks:
            seen[k] = gid
    rows = []
    for gid, idx in groups.items():
        g = df.loc[idx]
        first = lambda c: next((v for v in g[c] if isinstance(v, str) and v), "") if c in g else ""  # noqa: E731
        rows.append({"record_id": f"R{gid + 1:04d}", "found_in": ";".join(sorted(set(g["source"]))), "pmid": first("pmid"),
                     "doi": first("doi"), "year": first("year"), "journal": first("journal"), "authors": first("authors"),
                     "title": first("title"), "abstract": first("abstract"), "crossref_queries": ";".join(sorted(set(x for x in g.get("crossref_query", []) if isinstance(x, str))))})
    pool = pd.DataFrame(rows)
    pool.to_csv(os.path.join(REPO, "search", "pool.csv"), index=False)
    counts = df.groupby("source").size().to_dict()
    summ = {"date": TODAY, "raw_counts": counts, "raw_total": int(len(df)), "deduplicated": int(len(pool))}
    json.dump(summ, open(os.path.join(REPO, "search", "search_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
