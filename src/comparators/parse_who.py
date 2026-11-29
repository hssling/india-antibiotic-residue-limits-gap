"""Parse WHO MIA List 2024 Tables 2-4 (class, category, agents) by line coordinates."""
import fitz, sys, csv, re

pdf, out_csv = sys.argv[1], sys.argv[2]
d = fitz.open(pdf)
CAT_HEADERS = [
    ("Authorized for use in humans only", "Authorized for use in humans only (HUO)"),
    ("Highest priority critically important antimicrobials (HPCIA)", "Highest priority critically important (HPCIA)"),
    ("Critically important antimicrobials (CIA)", "Critically important (CIA)"),
    ("Highly important antimicrobials (HIA)", "Highly important (HIA)"),
    ("Important antimicrobials (IA)", "Important (IA)"),
    ("Not medically important for humans", "Not medically important for humans (not authorized in humans)"),
]
CONT_WORDS = {"acid", "hydriodide", "mandelate"}
SPLIT_LINES = {"ozenoxacin pazufloxacin": ["ozenoxacin", "pazufloxacin"],
               "micronomicin neomycin": ["micronomicin", "neomycin"],
               "lefamulin retapamulin": ["lefamulin", "retapamulin"]}

def lines(page):
    res = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if t:
                res.append((round(l["bbox"][1], 1), round(l["bbox"][0]), t))
    return sorted(res)

rows = []
cat = None
cur = None
table_name = None
for pno in range(21, 33):  # PDF pages holding Tables 2-4
    page = d[pno - 1]
    L = lines(page)
    printed = None
    for y, x, t in L:
        if y < 40 and re.fullmatch(r"\d+", t):
            printed = int(t)
    if printed is None:
        printed = pno - 7
    # column positions for flags on this page
    flag_cols = {}
    for y, x, t in L:
        if t.startswith("Table 2"):
            table_name = "Table 2"
        elif t.startswith("Table 3"):
            table_name = "Table 3"
        elif t.startswith("Table 4"):
            table_name = "Table 4"
    last_class_y = -100
    for y, x, t in L:
        if y < 90 or t.startswith(("AWaRe:", "a Antimicrobial", "a Colistin", "resistant Staph", "antimicrobial; HIA", "antimicrobial; MIA")):
            continue
        hit = [c for h, c in CAT_HEADERS if t == h]
        if hit:
            cat = hit[0]
            continue
        if t in ("C1", "C2", "PF1", "PF2"):
            flag_cols[t] = x
            continue
        if t.startswith("Antimicrobial") or t in ("class", "Comments", "NOT AUTHORIZED FOR USE IN HUMANS"):
            continue
        if x < 150 and t[0].islower() and y - last_class_y > 16:
            continue  # footnote run-on text (e.g. "food animals.")
        if x < 150:  # class column
            if y - last_class_y > 16:
                cur = {"class": t, "category": cat, "agents": [], "comments": [], "flags": {},
                       "pdf_page": pno, "printed_page": printed, "table": table_name, "y0": y}
                rows.append(cur)
            else:
                cur["class"] = (cur["class"] + (" " if not cur["class"].endswith("-") else "") + t).strip()
            last_class_y = y
            continue
        if cur is None:
            continue
        if table_name == "Table 4":
            if x < 300:
                continue
            for a in t.split(","):
                if a.strip():
                    cur["agents"].append(a.strip())
            continue
        # agents column
        agent_x_max = min(flag_cols.values()) - 5 if flag_cols else 355
        if x < agent_x_max:
            if t in SPLIT_LINES:
                cur["agents"].extend(SPLIT_LINES[t])
            elif cur["agents"] and (cur["agents"][-1].endswith("-") or t.startswith("(") or t in CONT_WORDS
                                    or cur["agents"][-1].count("(") > cur["agents"][-1].count(")")):
                sep = "" if cur["agents"][-1].endswith("-") else " "
                cur["agents"][-1] = cur["agents"][-1] + sep + t
            else:
                cur["agents"].append(t)
            continue
        if flag_cols and t in ("Yes", "No", "No*", "Yes*") and abs(y - cur["y0"]) < 3:
            for k, cx in flag_cols.items():
                if abs(x - cx) < 12:
                    cur["flags"][k] = t
            continue
        cur["comments"].append(t)

def clean_class(c):
    c = re.sub(r"\s+", " ", c)
    c = c.replace("β- lactamase", "β-lactamase")
    return c

with open(out_csv, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["class", "category", "example_agents", "page", "pdf_page", "source_table",
                "C1", "C2", "PF1", "PF2", "comments"])
    for r in rows:
        agents = [re.sub(r"\s+", " ", a).strip() for a in r["agents"]]
        agents = [a[:-1] if a == "colistina" else a for a in agents]
        w.writerow([clean_class(r["class"]), r["category"], "; ".join(agents), r["printed_page"], r["pdf_page"],
                    r["table"], r["flags"].get("C1", ""), r["flags"].get("C2", ""), r["flags"].get("PF1", ""),
                    r["flags"].get("PF2", ""), re.sub(r"\s+", " ", " ".join(r["comments"])).strip()])
print(len(rows), "classes")
for r in rows:
    print(r["category"][:12], "|", clean_class(r["class"]), "|", len(r["agents"]), r["flags"])
