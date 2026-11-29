"""Parse Annex Table 1/2 of consolidated Commission Regulation (EU) No 37/2010 (Cellar XHTML)."""
import sys, re, csv, json
from bs4 import BeautifulSoup

src, out_dir = sys.argv[1], sys.argv[2]
import warnings
from bs4 import XMLParsedAsHTMLWarning
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
soup = BeautifulSoup(open(src, encoding="utf-8").read(), "lxml")
MARK = re.compile(r"^[▼►◄]\s*[A-Z]\d*\s*$|^[▼►◄]\s*(M|C|A)\d+.*$|^—+$")

def cell_paras(td):
    ps = td.find_all("p")
    vals = []
    if ps:
        for p in ps:
            t = re.sub(r"\s+", " ", p.get_text(" ")).strip()
            t = re.sub(r"\s*([▼►◄])\s*(M|C|A|B)\d*\b", "", t).strip()
            if t and not MARK.match(t):
                vals.append(t)
    else:
        t = re.sub(r"\s+", " ", td.get_text(" ")).strip()
        if t:
            vals.append(t)
    return vals

def table_grid(tbl):
    grid, pending = [], {}
    for tr in tbl.find_all("tr", recursive=False) or tbl.find("tbody").find_all("tr", recursive=False):
        row, col = [], 0
        cells = tr.find_all(["td", "th"], recursive=False)
        if len(cells) == 1 and cells[0].find("p", class_="modref") is not None and not cells[0].find("p", class_="tbl-norm"):
            # amendment-marker row (e.g. "▼M9"); the converter counts it inside open rowspans
            for k in list(pending):
                v, left = pending[k]
                if left - 1 > 0:
                    pending[k] = (v, left - 1)
                else:
                    del pending[k]
            continue
        ci = 0
        while ci < len(cells) or col in pending:
            if col in pending:
                val, left = pending[col]
                row.append(val)
                if left - 1 > 0:
                    pending[col] = (val, left - 1)
                else:
                    del pending[col]
                col += 1
                continue
            td = cells[ci]; ci += 1
            val = cell_paras(td)
            rs = int(td.get("rowspan", 1)); cs = int(td.get("colspan", 1))
            for k in range(cs):
                row.append(val)
                if rs > 1:
                    pending[col] = (val, rs - 1)
                col += 1
        grid.append(row)
    return grid

tables = soup.find_all("table")
t1 = t2 = None
for t in tables:
    txt = t.get_text(" ")
    if "Marker residue" in txt and "Therapeutic" in txt:
        t1 = t
    elif "Prohibited" in (t.find_previous(string=re.compile("Table 2")) or "") or ("MRL cannot be established" in txt and t1 is not None and t is not t1):
        t2 = t
g1 = table_grid(t1)
print("Table1 rows", len(g1), "cols", {len(r) for r in g1})
json.dump(g1, open(out_dir + "/eu_t1_grid.json", "w", encoding="utf-8"), ensure_ascii=False)
g2 = table_grid(t2)
print("Table2 rows", len(g2), {len(r) for r in g2})
json.dump(g2, open(out_dir + "/eu_t2_grid.json", "w", encoding="utf-8"), ensure_ascii=False)
import collections
c = collections.Counter(" / ".join(r[6]) for r in g1 if len(r) == 7)
for k, v in c.most_common(): print(v, k)
