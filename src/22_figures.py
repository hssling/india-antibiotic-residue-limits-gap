"""Figures from the analysis outputs (run after src/14 and src/21).

  Figure_prisma      PRISMA 2020 flow diagram with database, citation-search and grey-literature arms
  Figure_forest      forest plots by food: proportion positive and proportion above limit (study estimates + pooled)
  Figure_panel_gap   domestic testing panel (studies testing / detecting each drug) next to EU border notifications
  Figure_states_G01  FSSAI 2018 milk survey: samples per State against the n needed to detect a 1% prevalence
Static journal figures (light background); single-series charts carry no legend; colours from the validated reference
palette (blue #257de0 for estimates, orange #f47230 for the second measure), text in neutral inks.
Outputs: data_local/outputs/figures/*.png (200 dpi) and *.tif (600 dpi, LZW)

Usage:  python -X utf8 -I src/22_figures.py
"""
import importlib.util
import json
import os

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42      # embed TrueType fonts in PDF
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from statsmodels.stats.proportion import proportion_confint  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "data_local", "outputs", "figures")
ADV = os.path.join(REPO, "data_local", "outputs", "advanced")
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#257de0", "#f47230"
FOOD_LABEL = {"milk": "Milk and milk products", "poultry_meat": "Poultry meat", "eggs": "Eggs", "honey": "Honey",
              "meat": "Meat (pork)", "fish": "Fish", "shrimp_prawn": "Shrimp/prawn"}
_s = importlib.util.spec_from_file_location("an", os.path.join(HERE, "14_analysis.py"))
an = importlib.util.module_from_spec(_s)
_s.loader.exec_module(an)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2})


def save(fig, name):
    for ext, dpi in (("png", 200), ("tif", 1000), ("pdf", None)):   # PDF = vector (Food Control charts)
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), **({"dpi": dpi} if dpi else {}), bbox_inches="tight",
                    **({"pil_kwargs": {"compression": "tiff_lzw"}} if ext == "tif" else {}))
    plt.close(fig)


def box(ax, x, y, w, h, text, fs=6.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.01", fc="white", ec=INK2, lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK, wrap=True,
            fontweight="bold" if bold else "normal")


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8))


def fig_prisma():
    P = json.load(open(os.path.join(REPO, "search", "prisma_counts_all.json")))
    db, ci, gr = P["database"], P["citation"], P["grey"]
    rid = db["records_identified"]
    ex_db = "; ".join(f"{k} {v}" for k, v in sorted(db["reports_excluded_by_reason"].items()))
    ex_ci = "; ".join(f"{k} {v}" for k, v in sorted(ci["excluded_full_text"].items()))
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    W, H = 0.29, 0.085
    xs = [0.02, 0.36, 0.70]
    heads = ["Database searches", "Citation searching (OpenAlex)", "Grey literature"]
    for x, h in zip(xs, heads):
        ax.text(x + W / 2, 0.985, h, ha="center", va="top", fontsize=7.5, fontweight="bold", color=INK)
    box(ax, xs[0], 0.85, W, H, f"Records identified: PubMed {rid['pubmed']},\nEurope PMC {rid['europepmc']}, Crossref {rid['crossref']}\nDuplicates removed {db['duplicates_removed']}")
    box(ax, xs[1], 0.85, W, H, f"Works cited by or citing included\nstudies: {ci['works_identified']}\nAlready in database pool {ci['already_in_database_pool']}; off topic {ci['off_topic_by_gate']}")
    box(ax, xs[2], 0.85, W, H, f"Sources searched: {gr['sources_searched']}\n(FSSAI, CSE, EU RASFF, EU audits,\nEIC); not found {gr['not_found']}")
    box(ax, xs[0], 0.70, W, H, f"Records screened: {db['records_screened']}\nExcluded on title/abstract: {db['records_excluded_title_abstract']}")
    box(ax, xs[1], 0.70, W, H, f"Records screened: {ci['screened_on_topic']}\nExcluded on title/abstract: {ci['excluded_title_abstract']}")
    box(ax, xs[0], 0.55, W, H, f"Reports assessed: {db['reports_sought']}\n(not retrieved, assessed on abstract: {db['reports_not_retrieved_assessed_on_abstract']})")
    box(ax, xs[1], 0.55, W, H, f"Reports sought: {ci['reports_sought']}\nNot retrieved: {ci['reports_not_retrieved']}; assessed on abstract: {ci['assessed_on_abstract']}")
    box(ax, xs[2], 0.55, W, H, f"Reports assessed: {gr['sources_searched'] - gr['not_found']}\nExcluded: {gr['excluded']}")
    box(ax, xs[0], 0.40, W, H, f"Excluded at full text:\n{ex_db}")
    box(ax, xs[1], 0.40, W, H, f"Excluded at full text:\n{ex_ci}")
    box(ax, xs[0], 0.25, W, H, f"Included: {db['studies_included']} surveys\n+ {db['export_evidence_included']} export-evidence record")
    box(ax, xs[1], 0.25, W, H, f"Included: {ci['included']} surveys\n+ {ci['export_evidence']} export-evidence record")
    box(ax, xs[2], 0.25, W, H, f"Included: {gr['included_surveys']} surveys\n+ {gr['export_evidence_reports']} export-evidence reports")
    box(ax, 0.20, 0.06, 0.60, 0.10, f"Domestic surveys in the synthesis: {P['total_included_surveys']}\n"
        f"Export evidence analysed separately: {db['export_evidence_included'] + ci['export_evidence']} studies "
        f"+ {gr['export_evidence_reports']} reports (RASFF notifications, EU audits, EIC residue plan)", fs=7, bold=True)
    for x in xs[:2]:
        for y1, y2 in ((0.85, 0.785), (0.70, 0.635), (0.55, 0.485), (0.40, 0.335)):
            arrow(ax, x + W / 2, y1, x + W / 2, y2)
    arrow(ax, xs[2] + W / 2, 0.85, xs[2] + W / 2, 0.635)
    arrow(ax, xs[2] + W / 2, 0.55, xs[2] + W / 2, 0.335)
    for x in xs:
        arrow(ax, x + W / 2, 0.25, 0.5, 0.16)
    save(fig, "Figure_prisma")


def fig_forest():
    S, R = an.load()
    A = an.study_estimates(R)
    meta = pd.read_csv(os.path.join(REPO, "data_local", "outputs", "meta_by_food.csv"))
    foods = [f for f in ["milk", "poultry_meat", "eggs", "honey", "meat", "fish", "shrimp_prawn"] if f in set(A["food"])]
    rows = []
    for f in foods:
        g = A[A["food"] == f].sort_values("record_id")
        rows.append(("head", f, None))
        for _, r in g.iterrows():
            rows.append(("study", f, r))
        rows.append(("pooled", f, None))
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 0.135 * len(rows) + 0.8), sharey=True)
    yt, yl = [], []
    for i, (kind, f, r) in enumerate(rows):
        yt.append(-i)
        has_pool = ((meta["food"] == f) & (meta["measure"] == "positive")).any()
        yl.append(FOOD_LABEL[f] if kind == "head" else (("Pooled (random effects)" if has_pool else "Not pooled (fewer than 3 studies)")
                                                         if kind == "pooled" else f"{r['record_id']}  (n={int(r['n_tested'])})"))
    EXC = "above_authors_benchmark_confirmatory"
    for ax, (meas, col, colr) in zip(axes, [("positive", "n_positive", BLUE), (EXC, "n_above_limit", ORANGE)]):
        y = 0
        for kind, f, r in rows:
            if kind == "head":
                pass
            elif kind == "study":
                if meas == EXC and r["method_type"] != "confirmatory":      # D10: exceedance from confirmatory methods only
                    y += 1
                    continue
                if pd.notna(r[col]) and r["n_tested"] > 0:
                    k, n = int(r[col]), int(r["n_tested"])
                    lo, hi = proportion_confint(k, n, method="beta")
                    ax.plot([lo, hi], [-y, -y], color=colr, lw=0.9)
                    ax.plot(k / n, -y, "s", color=colr, ms=max(2.5, min(7, 1.2 * np.log10(n) * 2)))
            else:
                m = meta[(meta["food"] == f) & (meta["subset"] == "all") & (meta["measure"] == meas)]
                if len(m) and m.iloc[0]["k_studies"] > 1:
                    mm = m.iloc[0]
                    ax.fill([mm["lo"], mm["pooled"], mm["hi"], mm["pooled"]], [-y, -y + 0.35, -y, -y - 0.35], color=colr, lw=0)
                    ax.text(1.02, -y, f"{mm['pooled']:.0%} ({mm['lo']:.0%}-{mm['hi']:.0%})", va="center", fontsize=5.5, color=INK,
                            transform=ax.get_yaxis_transform())
            y += 1
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_title({"positive": "Samples positive (any method)",
                      EXC: "Above the authors' benchmark (confirmatory methods)"}[meas],
                     fontsize=7.5, color=INK, loc="left")
    axes[0].set_yticks(yt)
    axes[0].set_yticklabels(yl, fontsize=6)
    for t in axes[0].get_yticklabels():
        if t.get_text() in FOOD_LABEL.values():
            t.set_fontweight("bold")
            t.set_color(INK)
    fig.tight_layout()
    save(fig, "Figure_forest")


def fig_panel_gap():
    P = pd.read_csv(os.path.join(ADV, "A4_panel_yield.csv")).rename(columns={"Unnamed: 0": "drug_inn"})
    P = P[P["studies_testing"] >= 2].sort_values("studies_testing")
    rs = json.load(open(os.path.join(REPO, "data_local", "outputs", "rasff_summary.json")))["by_substance_group"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.6), gridspec_kw={"width_ratios": [1.6, 1]})
    y = np.arange(len(P))
    a1.barh(y, P["studies_testing"], color="#cfe2f8", height=0.7, label="Studies testing")
    a1.barh(y, P["studies_detecting"], color=BLUE, height=0.7, label="Studies detecting")
    a1.set_yticks(y)
    a1.set_yticklabels([f"{d}  [{c}]" if isinstance(c, str) else d for d, c in zip(P["drug_inn"], P["who_category"])], fontsize=6)
    a1.set_xlabel("Domestic studies")
    a1.legend(frameon=False, fontsize=6, loc="lower right")
    a1.set_title("Domestic surveys: drugs tested and detected", fontsize=7.5, loc="left", color=INK)
    k = {kk: v for kk, v in rs.items() if v > 0}
    kk = sorted(k, key=k.get)
    a2.barh(range(len(kk)), [k[x] for x in kk], color=ORANGE, height=0.6)
    a2.set_yticks(range(len(kk)))
    a2.set_yticklabels(kk, fontsize=6)
    for i, x in enumerate(kk):
        a2.text(k[x] + 0.3, i, str(k[x]), va="center", fontsize=6, color=INK)
    a2.set_xlabel("EU RASFF notifications, 2020-2026")
    a2.set_title("Indian exports: residues behind EU notifications", fontsize=7.5, loc="left", color=INK)
    for ax in (a1, a2):
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "Figure_panel_gap")


def fig_states():
    T = pd.read_csv(os.path.join(ADV, "A6_sample_size_G01.csv")).sort_values("n_tested")
    fig, ax = plt.subplots(figsize=(4.6, 5.6))
    y = np.arange(len(T))
    ax.hlines(y, 0, T["n_tested"], color=GRID, lw=1)
    ax.plot(T["n_tested"], y, "o", color=BLUE, ms=3.5)
    pos = T["n_above_limit"].fillna(0) > 0
    ax.plot(T.loc[pos, "n_tested"], y[pos.to_numpy()], "o", mfc="white", mec=ORANGE, ms=6, mew=1.2)
    ax.axvline(299, color=INK2, lw=0.8, ls="--")
    ax.text(305, len(T) - 1, "n = 299: detects a 1% prevalence\nwith 95% probability", fontsize=6, color=INK2, va="top")
    ax.set_yticks(y)
    ax.set_yticklabels(T["subgroup"].str.replace("state: ", ""), fontsize=6)
    ax.set_xlabel("Milk samples in the FSSAI 2018 national survey")
    ax.set_title("Samples per State (ringed: at least one sample above the limit)", fontsize=7.5, loc="left", color=INK)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    save(fig, "Figure_states_G01")


def main():
    os.makedirs(OUT, exist_ok=True)
    fig_prisma()
    fig_forest()
    fig_panel_gap()
    fig_states()
    print("figures written to", OUT)


if __name__ == "__main__":
    main()
