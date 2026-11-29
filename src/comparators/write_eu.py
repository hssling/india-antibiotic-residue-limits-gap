import json, csv, re, sys
grid_dir, out_dir = sys.argv[1], sys.argv[2]
g = json.load(open(grid_dir + "/eu_t1_grid.json", encoding="utf-8"))
g2 = json.load(open(grid_dir + "/eu_t2_grid.json", encoding="utf-8"))
INCLUDE_EXTRA = {"Mecillinam"}  # antibacterial whose therapeutic classification is printed as NO ENTRY

def j(c, sep=" "):
    return re.sub(r"\s+", " ", sep.join(c)).strip()

def is_antimicrobial(cls, subst):
    c = cls.lower()
    if "antibiotic" in c or "chemotheurapeutic" in c or "chemotherapeutic" in c:
        return True
    return subst in INCLUDE_EXTRA

rows, mismatches = [], []
for r in g[1:]:
    subst, marker, species, mrl, tissue, prov, cls = r
    s = j(subst); cl = j(cls, " ")
    if not is_antimicrobial(cl, s):
        continue
    mrls = [re.sub(r"\s+", " ", m).strip() for m in mrl]
    tis = [re.sub(r"\s+", " ", t).strip() for t in tissue]
    base = {"substance": s, "marker_residue": j(marker), "species": j(species).replace(" ,", ","),
            "other_provisions": j(prov), "therapeutic_class": cl}
    if len(mrls) == len(tis):
        pairs = list(zip(mrls, tis)); pair_ok = "yes"
    else:
        pairs = [(" | ".join(mrls), " | ".join(tis))]; pair_ok = "no (MRL/tissue counts differ; see as printed)"
        mismatches.append((s, base["species"], mrls, tis))
    for m, t in pairs:
        num = re.match(r"^([\d\s.,]+)\s*μg/kg$", m.replace("µ", "μ"))
        val = num.group(1).replace(" ", "").replace(",", ".") if num else ""
        rows.append({**base, "tissue": t, "mrl_ug_per_kg": val, "mrl_as_printed": m, "mrl_tissue_paired": pair_ok})
cols = ["substance", "marker_residue", "species", "mrl_ug_per_kg", "mrl_as_printed", "tissue", "other_provisions",
        "therapeutic_class", "mrl_tissue_paired"]
with open(out_dir + "/eu_37_2010_antimicrobials.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
with open(out_dir + "/eu_37_2010_table2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["pharmacologically_active_substance", "mrl"])
    for r in g2[1:]:
        w.writerow([j(r[0]).replace("spp .", "spp."), j(r[1])])
print("antimicrobial rows", len(rows), "substances", len({r['substance'] for r in rows}))
print("mismatches", len(mismatches))
for m in mismatches: print("  ", m)
print("non-numeric MRLs:", sorted({r['mrl_as_printed'] for r in rows if not r['mrl_ug_per_kg']}))
