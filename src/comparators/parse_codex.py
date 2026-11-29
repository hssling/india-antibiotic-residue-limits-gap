"""Parse Codex CXM 2-2024 MRL tables (Parts I and II) and RMRs (Part III)."""
import fitz, sys, csv, re

pdf, out_mrl, out_rmr = sys.argv[1], sys.argv[2], sys.argv[3]
d = fitz.open(pdf)
ANTIMICROBIAL_HINTS = ("antimicrobial", "antibacterial")

def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()

def nice(name):
    n = name.strip()
    if sum(c.isupper() for c in n) >= sum(c.islower() for c in n):
        n = n.title()
    n = n.replace(" And ", " and ").replace("17Beta", "17beta").replace("Trichlorfon (Metrifonate)", "Trichlorfon (metrifonate)")
    n = n.replace("TRICHLORFON (Metrifonate)", "Trichlorfon (metrifonate)")
    return re.sub(r"\s*/\s*", "/", n)

def printed_page(page):
    for line in page.get_text().splitlines()[:3]:
        if re.fullmatch(r"\s*\d+\s*", line):
            return int(line)
    return None

mrl_rows = []
for pn in range(7, d.page_count):
    page = d[pn]
    ppage = printed_page(page)
    text = page.get_text()
    if "PART III" in text:
        break
    tabs = page.find_tables().tables
    for t in tabs:
        rows = t.extract()
        hdr_i = next((i for i, r in enumerate(rows) if clean(r[0]) == "Species"), None)
        if hdr_i is None:
            continue
        meta = {}
        drug = func = None
        for r in rows[:hdr_i]:
            k = clean(r[0])
            v = clean(next((c for c in r[1:] if c), ""))
            if not k:
                continue
            if drug is None and k.isupper() and (v == "" or (v.startswith("(") and v.endswith(")"))):
                if v:
                    drug, func = k, v[1:-1]
                    continue
            if v == "" and drug is None:
                m = re.match(r"^(.*?)\s*\(([^()]*(?:\([^()]*\))?[^()]*)\)\s*$", k)
                # name may itself contain parentheses, e.g. TRICHLORFON (Metrifonate) (insecticide)
                m2 = re.match(r"^(.*)\(([^()]+)\)\s*$", k)
                if m2:
                    drug, func = clean(m2.group(1)), clean(m2.group(2))
                else:
                    drug, func = k, ""
                continue
            meta[k] = v
        part = "Part I"
        if drug is None:
            # Part II: drug name is the text line just above the table
            part = "Part II (extrapolated)"
            above = page.get_text("text", clip=fitz.Rect(t.bbox[0], t.bbox[1] - 18, t.bbox[2], t.bbox[1])).strip()
            drug, func = clean(above.splitlines()[-1]) if above else "", ""
        adi_keys = [k for k in meta if "acceptable daily intake" in k.lower()]
        adi = " | ".join(f"{k}: {meta[k]}" for k in adi_keys)
        resdef = meta.get("Residue definition", "")
        species_prev = None
        for r in rows[hdr_i + 1:]:
            r = [c if c is not None else None for c in r]
            if clean(r[0]) == "Species":
                continue
            tissue, mrl, notes, cac = clean(r[1]), clean(r[2]), clean(r[3]), clean(r[4])
            if (not tissue and not mrl) or mrl == "(µg/kg)":
                continue
            if r[0] is None and not mrl and mrl_rows and mrl_rows[-1]["drug_as_printed"] == drug:
                prev = mrl_rows[-1]  # wrapped tissue text continuing the previous row
                prev["tissue"] = clean(prev["tissue"] + " " + tissue)
                if notes:
                    prev["notes"] = clean(prev["notes"] + " " + notes)
                if cac and not prev["cac_session"]:
                    prev["cac_session"] = cac
                    m = re.search(r"\((\d{4})\)", cac)
                    prev["cac_adoption_year"] = m.group(1) if m else ""
                continue
            sp = clean(r[0]) if r[0] not in (None, "") else (species_prev if r[0] is None else "")
            species_prev = sp
            m = re.search(r"\((\d{4})\)", cac)
            mrl_num = mrl.replace(" ", "").replace(" ", "")
            mrl_rows.append({
                "part": part, "drug": nice(drug), "drug_as_printed": drug,
                "functional_class": func,
                "antimicrobial_flag": "yes" if any(h in func.lower() for h in ANTIMICROBIAL_HINTS) else "",
                "jecfa_evaluation": meta.get("JECFA evaluation", ""),
                "adi": adi, "residue_definition": resdef,
                "species": sp, "tissue": tissue, "mrl_ug_per_kg": mrl_num, "mrl_as_printed": mrl,
                "notes": notes, "cac_session": cac, "cac_adoption_year": m.group(1) if m else "",
                "page": ppage, "pdf_page": pn + 1,
            })

# Part II functional class / antimicrobial flag: inherit from Part I entry
fc = {}
for r in mrl_rows:
    if r["part"] == "Part I":
        for name in re.split(r"\s*/\s*|\s+and\s+", r["drug"].lower()):
            fc.setdefault(name.strip(), (r["functional_class"], r["antimicrobial_flag"]))
        fc.setdefault(r["drug"].lower(), (r["functional_class"], r["antimicrobial_flag"]))
for r in mrl_rows:
    if r["part"].startswith("Part II"):
        key = r["drug"].lower()
        alt = {"tetracyclines": "chlortetracycline/oxytetracycline/tetracycline", "benzylpenicillin": "benzylpenicillin/procaine benzylpenicillin"}.get(key, key)
        if alt in fc:
            r["functional_class"], r["antimicrobial_flag"] = fc[alt]

cols = ["part", "drug", "drug_as_printed", "functional_class", "antimicrobial_flag", "jecfa_evaluation", "adi", "residue_definition",
        "species", "tissue", "mrl_ug_per_kg", "mrl_as_printed", "notes", "cac_session", "cac_adoption_year",
        "page", "pdf_page"]
with open(out_mrl, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(mrl_rows)

# ---- Part III RMRs from text
rmr = []
start = next(i for i in range(d.page_count) if "PART III" in d[i].get_text())
txt = ""
pages_map = []
for i in range(start, d.page_count):
    t = d[i].get_text()
    pp = printed_page(d[i])
    for line in t.splitlines():
        pages_map.append((line, pp, i + 1))
cur = None
for line, pp, pdfp in pages_map:
    s = line.strip()
    if not s or s.startswith("CXM 2-") or re.fullmatch(r"\d+", s) or s.startswith(("PART III", "RISK MANAGEMENT RECOMMENDATIONS")):
        continue
    m = re.match(r"^([A-Z][A-Z \-]+?)\s*\((.+)\)$", s)
    if m and m.group(1).isupper():
        cur = {"drug": m.group(1).strip().title(), "functional_class": m.group(2).strip(), "jecfa_evaluation": "",
               "iarc_evaluation": "", "cac_session": "", "cac_adoption_year": "", "recommendation": "", "footnote": "",
               "page": pp, "pdf_page": pdfp}
        rmr.append(cur)
        continue
    if cur is None:
        continue
    if s.startswith("JECFA evaluation:"):
        cur["jecfa_evaluation"] = s.split(":", 1)[1].strip()
    elif s.startswith("IARC evaluation:"):
        cur["iarc_evaluation"] = s.split(":", 1)[1].strip()
    elif s.startswith("CAC adoption:"):
        cur["cac_session"] = s.split(":", 1)[1].strip()
        y = re.search(r"\((\d{4})\)", s)
        cur["cac_adoption_year"] = y.group(1) if y else ""
    elif s.startswith("Recommended risk management measures"):
        continue
    elif s.startswith("*"):
        cur["footnote"] = s
    elif cur["footnote"]:
        cur["footnote"] += " " + s
    else:
        cur["recommendation"] += " " + s
for r in rmr:
    r["recommendation"] = clean(r["recommendation"]).replace("food- producing", "food-producing")
    r["footnote"] = clean(r["footnote"])
    r["antimicrobial_flag"] = "yes" if any(h in r["functional_class"].lower() for h in ANTIMICROBIAL_HINTS + ("antibacterial",)) else ""
rcols = ["drug", "functional_class", "antimicrobial_flag", "jecfa_evaluation", "iarc_evaluation", "cac_session",
         "cac_adoption_year", "recommendation", "footnote", "page", "pdf_page"]
with open(out_rmr, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rcols)
    w.writeheader()
    w.writerows(rmr)
print("MRL rows:", len(mrl_rows), "| drugs:", len({(r['part'], r['drug']) for r in mrl_rows}), "| RMR:", len(rmr))
