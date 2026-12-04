"""Figure: FSSAI regulatory status of medically important antibacterials by food and period (aim 1).

Rows: antibacterials detected in the included studies or central to the 2018-2026 changes, and the other quinolones
that hold Indian limits (danofloxacin, flumequine, oxolinic acid; D13.2), grouped by WHO MIA 2024 category. Columns: food x period (P1-P4). Cell colour = status (validated categorical slots: blue tolerance, orange
prohibited, aqua prohibited in seafood processing units only; neutral grey = not listed); every cell also carries a
letter code (T / X / x / blank) so status never depends on colour alone. Codex and EU columns are not drawn here (they
are in the comparison table).
Inputs : regulatory/fssai_status_lookup.csv, regulatory/who_mia_map.csv
Output : data_local/outputs/figures/Figure_regmap.png and .tif (600 dpi), figure_data_regmap.csv

FIG_STYLE=jfst: J Food Sci Technol layout in data_local/outputs/figures_jfst/ (174 mm wide, Arial, WHO categories as
abbreviations, rotated period labels, EPS + 1200 dpi TIFF + PDF + PNG; refuses to save above 174 x 234 mm). Without
FIG_STYLE the Food Control figure is reproduced unchanged.

Usage:  python -X utf8 -I src/18_fig_regmap.py
"""
import os

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42      # embed TrueType fonts in PDF
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
JFST = os.environ.get("FIG_STYLE", "") == "jfst"
OUT = os.path.join(REPO, "data_local", "outputs", "figures_jfst" if JFST else "figures")
FOODS = [("milk", "Milk"), ("meat", "Meat"), ("poultry_meat", "Poultry\nmeat"), ("eggs", "Eggs"), ("fish", "Fish"),
         ("shrimp_prawn", "Shrimp/\nprawn"), ("honey", "Honey")]
PERIODS = ["P1a", "P1b", "P2", "P3", "P4"]
DRUGS = {  # WHO MIA 2024 category -> drugs (order within group by class)
    "HPCIA": ["enrofloxacin", "ciprofloxacin", "danofloxacin", "flumequine", "oxolinic acid", "colistin"],  # D13.2
    "CIA": ["streptomycin", "gentamicin", "neomycin", "kanamycin", "erythromycin", "tylosin", "azithromycin"],
    "HIA": ["oxytetracycline", "tetracycline", "chlortetracycline", "doxycycline", "amoxicillin", "ampicillin",
            "benzylpenicillin", "cloxacillin", "sulfamethazine", "sulfadiazine", "sulfamethoxazole", "sulfadimethoxine",
            "trimethoprim", "chloramphenicol", "metronidazole"],
    "IA": ["furazolidone", "nitrofurazone"],
}
STYLE = {"tolerance": ("#257de0", "T", "white"), "prohibited": ("#f47230", "X", "black"),
         "prohibited_processing_units": ("#00b894", "x", "black"), "not listed": ("#ececec", "", "#666666")}
LABEL = {"tolerance": "Tolerance limit", "prohibited": "Prohibited (EMRL/MRPL)",
         "prohibited_processing_units": "Prohibited in seafood processing units (2011 text)", "not listed": "Not listed"}
PERIOD_TXT = {"P1a": "Aug 2011-\nDec 2014", "P1b": "Dec 2014-\nJul 2018", "P2": "Jul 2018-\nMar 2025", "P3": "Apr 2025-\nNov 2026", "P4": "from\nDec 2026"}


def main():
    os.makedirs(OUT, exist_ok=True)
    L = pd.read_csv(os.path.join(REPO, "regulatory", "fssai_status_lookup.csv"))
    look = L.set_index(["period", "drug_inn", "food_cat"])["status"].to_dict()
    rows = [(cat, d) for cat, ds in DRUGS.items() for d in ds]
    cols = [(f, p) for f, _ in FOODS for p in PERIODS]
    data = [{"who": c, "drug": d, "food": f, "period": p, "status": look.get((p, d, f), "not listed")} for c, d in rows for f, p in cols]
    pd.DataFrame(data).to_csv(os.path.join(OUT, "figure_data_regmap.csv"), index=False)

    plt.rcParams.update({"font.family": "Arial" if JFST else "DejaVu Sans", "font.size": 7, "ps.fonttype": 42})
    cw, ch, gap = 0.30, 0.26, 0.12
    W = len(cols) * cw + (len(FOODS) - 1) * gap
    if JFST:                       # final size: 174 mm wide including the save margin; text is not scaled down
        fig, ax = plt.subplots(figsize=(6.6, len(rows) * 0.17 + 2.2))
    else:
        fig, ax = plt.subplots(figsize=(W + 2.4, len(rows) * ch + 2.6))
    y = 0
    ylabels = []
    prev = None
    for cat, d in rows:
        if cat != prev:
            y += 0.6 if prev else 0
            ax.text(-0.15, -(y + 0.1), cat if JFST else {"HPCIA": "Highest priority critically important",
                                                         "CIA": "Critically important", "HIA": "Highly important",
                                                         "IA": "Important"}[cat],
                    ha="right", va="center", fontsize=7, fontweight="bold", color="#191919")
            y += 0.55
            prev = cat
        x = 0
        for i, (f, p) in enumerate(cols):
            if i and i % len(PERIODS) == 0:
                x += gap / cw
            st = look.get((p, d, f), "not listed")
            colr, code, tc = STYLE[st]
            ax.add_patch(Rectangle((x, -y - 0.5), 0.92, 0.88, facecolor=colr, edgecolor="white", linewidth=0.8))
            if code:
                ax.text(x + 0.46, -y - 0.06, code, ha="center", va="center", fontsize=5.5 if JFST else 6, color=tc,
                        fontweight="bold")
            x += 1
        ylabels.append((-y - 0.06, d))
        y += 1
    for yy, d in ylabels:
        ax.text(-0.15, yy, d, ha="right", va="center", fontsize=7, color="#191919")
    x = 0
    for j, (f, lab) in enumerate(FOODS):
        ax.text(x + len(PERIODS) / 2, 2.9 if JFST else 1.9, lab, ha="center", va="bottom", fontsize=7 if JFST else 7.5,
                fontweight="bold", color="#191919")
        for k, p in enumerate(PERIODS):
            ax.text(x + k + 0.46, 0.75, p, ha="center", va="bottom", fontsize=6, color="#666666", rotation=90 if JFST else 0)
        x += len(PERIODS) + gap / cw
    ax.set_xlim(-0.2, x)
    ax.set_ylim(-y - 0.2, 4.6 if JFST else 3.2)
    ax.axis("off")
    note = "Periods: " + "; ".join(f"{p} {PERIOD_TXT[p].replace("-" + chr(10), "–").replace(chr(10), " ")}" for p in PERIODS)
    if JFST:                       # two lines, so the legend stays inside 174 mm
        note = note.replace("; P2 ", ";" + chr(10) + "P2 ")
    handles = [Patch(facecolor=STYLE[k][0], edgecolor="#bbbbbb", label=f"{STYLE[k][1] or '(blank)'}  {LABEL[k]}") for k in STYLE]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2, frameon=False, fontsize=7, title=note, title_fontsize=6.5)
    fig.tight_layout()
    fmts = (("png", 200), ("tif", 1000), ("pdf", None))              # PDF = vector (Food Control charts)
    if JFST:
        fig.canvas.draw()
        bb = fig.get_tightbbox(fig.canvas.get_renderer())
        w_mm, h_mm = (bb.width + 0.2) * 25.4, (bb.height + 0.2) * 25.4
        if w_mm > 174.5 or h_mm > 234:
            raise SystemExit(f"Figure_regmap: {w_mm:.0f} x {h_mm:.0f} mm exceeds 174 x 234 mm")
        print(f"Figure_regmap: {w_mm:.0f} x {h_mm:.0f} mm")
        fmts = (("png", 300), ("tif", 1200), ("eps", None), ("pdf", None))
    for ext, dpi in fmts:
        fig.savefig(os.path.join(OUT, f"Figure_regmap.{ext}"), **({"dpi": dpi} if dpi else {}), bbox_inches="tight",
                    **({"pil_kwargs": {"compression": "tiff_lzw"}} if ext == "tif" else {}))
    print("written", os.path.join(OUT, "Figure_regmap.png"))


if __name__ == "__main__":
    main()
