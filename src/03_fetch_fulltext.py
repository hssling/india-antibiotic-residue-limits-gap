"""Retrieve full texts for the title/abstract candidates (search/fulltext_needed.csv).

Open-access copies are downloaded to data_local/fulltext/<record_id>_oa.pdf (or .xml for Europe PMC full text when no
PDF is served). Copies supplied by the author are recognised by the record_id prefix of files already in that folder.
The retrieval status of every candidate is written to search/fulltext_status.csv (committed; no copyrighted text):
    supplied_by_author | downloaded_oa | not_retrieved (assessed on abstract, deviation D3)

Usage:  python -X utf8 -I src/03_fetch_fulltext.py [citation]
"""
import glob
import sys
import json
import os
import time
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FT = os.path.join(REPO, "data_local", "fulltext")
UA = {"User-Agent": "Mozilla/5.0 (research literature retrieval; nexus-studies)", "Accept": "application/pdf,*/*"}


def fetch(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get("Content-Type", ""), r.geturl()


def openalex_pdf_urls(doi):
    """All PDF URLs OpenAlex knows for a DOI (best OA location first)."""
    if not doi:
        return []
    try:
        w = json.loads(fetch("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi))[0])
    except Exception:
        return []
    locs = [w.get("best_oa_location") or {}] + (w.get("locations") or [])
    return [l["pdf_url"] for l in locs if l and l.get("pdf_url")]


def pmc_xml(pmid):
    """Europe PMC full-text XML (open-access subset) via the PMID's PMCID."""
    if not pmid:
        return None
    try:
        r = json.loads(fetch("https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&query=EXT_ID:"
                             f"{pmid}%20AND%20SRC:MED")[0])["resultList"]["result"]
        pmcid = r[0].get("pmcid") if r else None
        if pmcid:
            return fetch(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML")[0]
    except Exception:
        return None
    return None


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else ""          # e.g. "citation" -> fulltext_needed_citation.csv
    suffix = f"_{tag}" if tag else ""
    need = pd.read_csv(os.path.join(REPO, "search", f"fulltext_needed{suffix}.csv"), dtype=str).fillna("")
    os.makedirs(FT, exist_ok=True)
    rows = []
    for _, r in need.iterrows():
        rid = r["record_id"]
        have = [f for f in glob.glob(os.path.join(FT, rid + "_*")) if not f.endswith("_oa.pdf") and not f.endswith("_oa.xml")]
        if have:
            rows.append({"record_id": rid, "status": "supplied_by_author", "file": os.path.basename(have[0]), "source_url": ""})
            continue
        done = [f for f in glob.glob(os.path.join(FT, rid + "_oa.*"))]
        if done:
            rows.append({"record_id": rid, "status": "downloaded_oa", "file": os.path.basename(done[0]), "source_url": "(earlier run)"})
            continue
        urls = [u for u in [r["oa_url"]] if u] + openalex_pdf_urls(r["doi"])
        got = None
        for u in dict.fromkeys(urls):
            try:
                body, ctype, final = fetch(u)
            except Exception:
                continue
            if body[:5] == b"%PDF-":
                got = (body, "pdf", final)
                break
            time.sleep(1)
        if not got:
            x = pmc_xml(r["pmid"])
            if x and b"<body" in x:
                got = (x, "xml", "europepmc fullTextXML")
        if got:
            fn = f"{rid}_oa.{got[1]}"
            open(os.path.join(FT, fn), "wb").write(got[0])
            rows.append({"record_id": rid, "status": "downloaded_oa", "file": fn, "source_url": got[2]})
        else:
            rows.append({"record_id": rid, "status": "not_retrieved", "file": "", "source_url": ";".join(urls)})
        print(rid, rows[-1]["status"], flush=True)
        time.sleep(1)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(REPO, "search", f"fulltext_status{suffix}.csv"), index=False)
    print(out["status"].value_counts().to_string())


if __name__ == "__main__":
    main()
