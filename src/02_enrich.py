"""Enrich the search pool with OpenAlex metadata for screening (deviation D1): abstract and author institution
countries, by DOI. OpenAlex is used as a screening aid only, not as an additional search source.

Usage:  python -I src/02_enrich.py      writes search/pool_enriched.csv and search/raw/openalex_<date>.json
"""
import datetime as dt
import json
import os
import time
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
UA = {"User-Agent": "nexus-studies-search/1.0"}


def get(url):
    for k in range(5):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read().decode("utf-8"))
        except Exception:
            time.sleep(3 + 3 * k)
    return None


def abstract(inv):
    if not inv:
        return ""
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


def main():
    p = pd.read_csv(os.path.join(REPO, "search", "pool.csv"), dtype=str).fillna("")
    dois = [d for d in p["doi"].unique() if d]
    found = {}
    for i in range(0, len(dois), 50):
        chunk = dois[i:i + 50]
        url = ("https://api.openalex.org/works?per-page=50&select=doi,abstract_inverted_index,authorships,primary_location,type,publication_year&filter=doi:"
               + "|".join(urllib.parse.quote(d, safe="/.:") for d in chunk))
        r = get(url)
        for w in (r or {}).get("results", []):
            d = (w.get("doi") or "").replace("https://doi.org/", "").lower()
            countries = sorted({c for a in w.get("authorships", []) for c in (a.get("countries") or [])})
            src = ((w.get("primary_location") or {}).get("source") or {})
            found[d] = {"oa_abstract": abstract(w.get("abstract_inverted_index")), "oa_countries": ";".join(countries),
                        "oa_source": src.get("display_name") or "", "oa_type": w.get("type") or ""}
        time.sleep(0.3)
    json.dump({"date": dt.date.today().isoformat(), "n_dois": len(dois), "found": found},
              open(os.path.join(REPO, "search", "raw", f"openalex_{dt.date.today().isoformat()}.json"), "w", encoding="utf-8"), indent=1)
    for c in ("oa_abstract", "oa_countries", "oa_source", "oa_type"):
        p[c] = p["doi"].map(lambda d: found.get(d, {}).get(c, ""))
    p.to_csv(os.path.join(REPO, "search", "pool_enriched.csv"), index=False)
    print(f"{len(dois)} DOIs; OpenAlex matched {len(found)}; with abstract {sum(1 for v in found.values() if v['oa_abstract'])}; "
          f"with India affiliation {sum(1 for v in found.values() if 'IN' in v['oa_countries'].split(';'))}")


if __name__ == "__main__":
    main()
