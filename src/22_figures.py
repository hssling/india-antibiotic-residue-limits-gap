"""Figures from the analysis outputs (run after src/14 and src/21).

  Figure_prisma      PRISMA 2020 flow diagram with database, citation-search and grey-literature arms
  Figure_forest      forest plots by food: proportion positive and proportion above limit (study estimates + pooled)
  Figure_panel_gap   domestic testing panel (studies testing / detecting each drug) next to EU border notifications
  Figure_states_G01  FSSAI 2018 milk survey: samples per State against the n needed to detect a 1% prevalence
Static journal figures (light background); single-series charts carry no legend; colours from the validated reference
palette (blue #257de0 for estimates, orange #f47230 for the second measure), text in neutral inks.
Outputs: data_local/outputs/figures/*.png (200 dpi), *.tif (1000 dpi, LZW) and *.pdf (vector)

FIG_STYLE=jfst (J Food Sci Technol layout) writes to data_local/outputs/figures_jfst/ instead: drawn at the final
174 mm width in Arial with larger text, panel letters a/b instead of panel titles (the journal wants no titles inside
figures), study labels in Springer style (data/study_labels.csv, column jfst_label), EPS + 1200 dpi TIFF + PDF + PNG;
refuses to save a figure larger than 174 x 234 mm. Without FIG_STYLE the Food Control figures are reproduced unchanged.

Usage:  python -X utf8 -I src/22_figures.py            (Food Control figures)
        FIG_STYLE=jfst python -X utf8 -I src/22_figures.py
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
JFST = os.environ.get("FIG_STYLE", "") == "jfst"
OUT = os.path.join(REPO, "data_local", "outputs", "figures_jfst" if JFST else "figures")
ADV = os.path.join(REPO, "data_local", "outputs", "advanced")
LABEL_COL = "jfst_label" if JFST else "apa_label"
FIG_W = 6.6 if JFST else 7.2           # inches; JFST: 174 mm including the 0.1 in save margin on each side
FS = 1.1 if JFST else 1.0              # text scale


def fs(x):
    return round(x * FS, 2)
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#257de0", "#f47230"
FOOD_LABEL = {"milk": "Milk and milk products", "poultry_meat": "Poultry meat", "eggs": "Eggs", "honey": "Honey",
              "meat": "Meat (pork)", "fish": "Fish", "shrimp_prawn": "Shrimp/prawn"}
_s = importlib.util.spec_from_file_location("an", os.path.join(HERE, "14_analysis.py"))
an = importlib.util.module_from_spec(_s)
_s.loader.exec_module(an)
plt.rcParams.update({"font.family": "Arial" if JFST else "DejaVu Sans", "font.size": fs(7), "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "ps.fonttype": 42})


def check_size(fig, name, max_w=174, max_h=234):
    """JFST: the saved figure (tight box + 0.1 in margin each side) must fit 174 x 234 mm."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    hidden = set()                                       # tick labels beyond the axis limits are never drawn
    for ax_ in fig.axes:
        for axis in (ax_.xaxis, ax_.yaxis):
            lo, hi = sorted(axis.get_view_interval())
            for tk in axis.get_major_ticks() + axis.get_minor_ticks():
                if not lo - 1e-9 <= tk.get_loc() <= hi + 1e-9:
                    hidden.update({id(tk.label1), id(tk.label2)})
    out = [t.get_text()[:40] for t in fig.findobj(matplotlib.text.Text) if t.get_visible() and t.get_text().strip()
           and id(t) not in hidden
           and (lambda e: e.x0 < -1 or e.y0 < -1 or e.x1 > fig.bbox.x1 + 1 or e.y1 > fig.bbox.y1 + 1)(t.get_window_extent(r))]
    if out:
        raise SystemExit(f"{name}: text outside the figure canvas: {out}")
    bb = fig.get_tightbbox(r)
    w, h = (bb.width + 0.2) * 25.4, (bb.height + 0.2) * 25.4
    if w > max_w + 0.5 or h > max_h:
        raise SystemExit(f"{name}: {w:.0f} x {h:.0f} mm exceeds {max_w} x {max_h} mm")
    print(f"{name}: {w:.0f} x {h:.0f} mm")


def panel_letter(ax, letter, x=0.0):
    ax.text(x, 1.02, letter, transform=ax.transAxes, ha="left", va="bottom", fontsize=fs(9), fontweight="bold", color=INK)


def save(fig, name):
    if JFST:
        check_size(fig, name)
        fmts = (("png", 300), ("tif", 1200), ("eps", None), ("pdf", None))
    else:
        fmts = (("png", 200), ("tif", 1000), ("pdf", None))           # PDF = vector (Food Control charts)
    for ext, dpi in fmts:
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), **({"dpi": dpi} if dpi else {}), bbox_inches="tight",
                    **({"pil_kwargs": {"compression": "tiff_lzw"}} if ext == "tif" else {}))
    plt.close(fig)


BOXES = []        # (text artist, box patch) pairs, checked for overflow before saving


def box(ax, x, y, w, h, text, size=6.3, bold=False):
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.008", fc="white", ec=INK2, lw=0.8)
    ax.add_patch(patch)
    t = ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs(size), color=INK, linespacing=1.25,
                fontweight="bold" if bold else "normal")
    BOXES.append((t, patch))


def check_fit(fig, pad_px=3):
    """Refuse to save a figure in which any box text spills outside its box (the overflow bug of 29 Nov 2026)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    bad = []
    for t, patch in BOXES:
        tb, pb = t.get_window_extent(r), patch.get_window_extent(r)
        if tb.x0 < pb.x0 + pad_px or tb.x1 > pb.x1 - pad_px or tb.y0 < pb.y0 + pad_px or tb.y1 > pb.y1 - pad_px:
            bad.append(t.get_text().split("\n")[0])
    BOXES.clear()
    if bad:
        raise SystemExit(f"text overflows its box: {bad}")


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8))


def n(x):
    return f"{x:,}"


def fig_prisma():
    P = json.load(open(os.path.join(REPO, "search", "prisma_counts_all.json")))
    db, ci, gr = P["database"], P["citation"], P["grey"]
    rid = db["records_identified"]
    exd, exc = db["reports_excluded_by_reason"], ci["excluded_full_text"]
    fig, ax = plt.subplots(figsize=(FIG_W, 8.3 if JFST else 7.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    W, H = 0.30, 0.098
    xs = [0.015, 0.35, 0.685]
    ys = [0.80, 0.665, 0.53, 0.395, 0.26]               # bottom edge of each row
    for x, h in zip(xs, ["Database searches", "Citation searching (OpenAlex)", "Grey literature"]):
        ax.text(x + W / 2, 0.985, h, ha="center", va="top", fontsize=fs(7.5), fontweight="bold", color=INK)
    T = {
        (0, 0): f"Records identified:\nPubMed {rid['pubmed']}; Europe PMC {rid['europepmc']};\nCrossref {n(rid['crossref'])}\n"
                f"Duplicates removed: {db['duplicates_removed']}",
        (0, 1): f"Records screened: {n(db['records_screened'])}\nExcluded on title or abstract:\n{n(db['records_excluded_title_abstract'])}",
        (0, 2): f"Reports assessed: {db['reports_sought']}\n(full text not retrievable,\nassessed on abstract: "
                f"{db['reports_not_retrieved_assessed_on_abstract']})",
        (0, 3): f"Excluded at full text: {sum(exd.values())}\n" + "; ".join(f"{k} {v}" for k, v in sorted(exd.items())),
        (0, 4): f"Included: {db['studies_included']} surveys\n+ {db['export_evidence_included']} export-evidence study",
        (1, 0): f"Works cited by or citing\nincluded studies: {n(ci['works_identified'])}\n"
                f"Already in database pool: {ci['already_in_database_pool']}\nOff topic (automated gate): {ci['off_topic_by_gate']}",
        (1, 1): f"Records screened: {ci['screened_on_topic']}\nExcluded on title or abstract:\n{ci['excluded_title_abstract']}",
        (1, 2): f"Reports sought: {ci['reports_sought']}\nNot retrieved: {ci['reports_not_retrieved']}\n"
                f"Assessed: {ci['reports_sought'] - ci['reports_not_retrieved']} ({ci['assessed_on_abstract']} on abstract)",
        (1, 3): f"Excluded at full text: {sum(exc.values())}\n" + "; ".join(f"{k} {v}" for k, v in sorted(exc.items())),
        (1, 4): f"Included: {ci['included']} surveys\n+ {ci['export_evidence']} export-evidence study",
        (2, 0): f"Sources searched: {gr['sources_searched']}\n(FSSAI, CSE, EU RASFF,\nEU audits, EIC)\nNot found: {gr['not_found']}",
        (2, 2): f"Reports assessed: {gr['sources_searched'] - gr['not_found']}\nExcluded: {gr['excluded']}",
        (2, 4): f"Included: {gr['included_surveys']} surveys\n+ {gr['export_evidence_reports']} export-evidence\nreports",
    }
    for (c, r), t in T.items():
        box(ax, xs[c], ys[r], W, H, t)
    # arithmetic of each arm must close before the figure is drawn
    assert db["reports_sought"] - sum(exd.values()) == db["studies_included"] + db["export_evidence_included"]
    assert ci["reports_sought"] - ci["reports_not_retrieved"] - sum(exc.values()) == ci["included"] + ci["export_evidence"]
    assert gr["sources_searched"] - gr["not_found"] - gr["excluded"] == gr["included_surveys"] + gr["export_evidence_reports"]
    nexp = db["export_evidence_included"] + ci["export_evidence"]
    box(ax, 0.17, 0.065, 0.66, 0.115, f"Domestic surveys in the synthesis: {P['total_included_surveys']}\n"
        f"Export evidence, analysed separately: {nexp} studies + {gr['export_evidence_reports']} reports\n"
        "(RASFF notifications, EU audits, EIC residue control plan)", size=6.8, bold=True)
    for c in (0, 1):
        for r in range(4):
            arrow(ax, xs[c] + W / 2, ys[r], xs[c] + W / 2, ys[r + 1] + H)
    arrow(ax, xs[2] + W / 2, ys[0], xs[2] + W / 2, ys[2] + H)
    arrow(ax, xs[2] + W / 2, ys[2], xs[2] + W / 2, ys[4] + H)
    for c in range(3):
        arrow(ax, xs[c] + W / 2, ys[4], 0.5 + (c - 1) * 0.18, 0.065 + 0.115)
    ax.text(0.5, 0.012, "Full-text exclusion reasons: E2, samples not collected in India; E3, not food of animal origin as "
            "produced or sold;\nE5, method study without field samples; E6, samples tested or results not reported; "
            "E7, duplicate report.", ha="center", va="bottom", fontsize=fs(5.6), color=INK2)
    check_fit(fig)
    save(fig, "Figure_prisma")


def pc(x, ref):
    """Same rounding as the manuscript: decimals set by the point estimate (whole per cent from 10%, else one)."""
    return f"{100 * x:.0f}%" if ref >= 0.095 else f"{100 * x:.1f}%"


def fig_forest():
    S, R = an.load()
    A = an.study_estimates(R)
    meta = pd.read_csv(os.path.join(REPO, "data_local", "outputs", "meta_by_food.csv"))
    foods = [f for f in ["milk", "poultry_meat", "eggs", "honey", "meat", "fish", "shrimp_prawn"] if f in set(A["food"])]
    rows = []
    for f in foods:
        g = A[A["food"] == f].assign(_l=lambda d: d["record_id"].map(
            pd.read_csv(os.path.join(REPO, "data", "study_labels.csv")).set_index("record_id")[LABEL_COL]))
        g = g.sort_values("_l", key=lambda c: c.fillna("").str.replace(r"^(?:[A-Z]\.[ -]?)+ ", "", regex=True).str.lower())
        rows.append(("head", f, None))
        for _, r in g.iterrows():
            rows.append(("study", f, r))
        rows.append(("pooled", f, None))
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, (0.15 if JFST else 0.135) * len(rows) + 0.8), sharey=True)
    lab = pd.read_csv(os.path.join(REPO, "data", "study_labels.csv")).set_index("record_id")[LABEL_COL]
    yt, yl = [], []
    for i, (kind, f, r) in enumerate(rows):
        yt.append(-i)
        has_pool = ((meta["food"] == f) & (meta["measure"] == "positive")).any()
        yl.append(FOOD_LABEL[f] if kind == "head" else (("Pooled (random effects)" if has_pool else "Not pooled (fewer than 3 studies)")
                                                         if kind == "pooled" else f"{lab.get(r['record_id'], r['record_id'])}  (n={int(r['n_tested']):,})"))
    EXC = "above_authors_benchmark_confirmatory"
    for i_ax, (ax, (meas, col, colr)) in enumerate(zip(axes, [("positive", "n_positive", BLUE), (EXC, "n_above_limit", ORANGE)])):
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
                    ax.text(1.04, -y, f"{pc(mm['pooled'], mm['pooled'])} ({pc(mm['lo'], mm['pooled'])}–{pc(mm['hi'], mm['pooled'])})",
                            va="center", fontsize=fs(5.5), color=INK, zorder=5)
            y += 1
        ax.set_xlim(0, 1.62)                               # 1.0-1.62: column for the pooled estimate, inside the axes
        ax.spines["bottom"].set_bounds(0, 1)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(axis="y", length=0)
        mtxt = {"positive": "Samples positive (any method)", EXC: "Above the authors' benchmark (confirmatory methods)"}[meas]
        if JFST:                                           # no titles inside JFST figures: panel letter + axis label
            panel_letter(ax, "ab"[i_ax])
            ax.set_xlabel(mtxt.replace(" (", chr(10) + "("), fontsize=fs(7), color=INK, loc="left")
        else:
            ax.set_title(mtxt, fontsize=7.5, color=INK, loc="left")
    axes[0].set_yticks(yt)
    axes[0].set_yticklabels(yl, fontsize=fs(6))
    for t in axes[0].get_yticklabels():
        if t.get_text() in FOOD_LABEL.values():
            t.set_fontweight("bold")
            t.set_color(INK)
    fig.tight_layout()
    fig.canvas.draw()                                      # check: every pooled label stays inside its own panel
    r = fig.canvas.get_renderer()
    for ax in axes:
        box_ = ax.get_window_extent(r)
        for t in ax.texts:
            if t.get_window_extent(r).x1 > box_.x1 + 1:
                raise SystemExit(f"forest label leaves its panel: {t.get_text()}")
    save(fig, "Figure_forest")


def fig_panel_gap():
    P = pd.read_csv(os.path.join(ADV, "A4_panel_yield.csv")).rename(columns={"Unnamed: 0": "drug_inn"})
    P = P[P["studies_testing"] >= 2].sort_values("studies_testing")
    rp = os.path.join(REPO, "data_local", "outputs", "rasff_summary.json")
    if not os.path.exists(rp):                             # fresh clone: the RASFF export is not redistributed;
        rp = os.path.join(REPO, "outputs", "rasff_summary.json")   # use its released processed result
    rs = json.load(open(rp))["by_substance_group"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(FIG_W, 4.0 if JFST else 3.6), gridspec_kw={"width_ratios": [1.6, 1]})
    y = np.arange(len(P))
    a1.barh(y, P["studies_testing"], color="#cfe2f8", height=0.7, label="Studies testing")
    a1.barh(y, P["studies_detecting"], color=BLUE, height=0.7, label="Studies detecting")
    a1.set_yticks(y)
    a1.set_yticklabels([f"{d}  [{c}]" if isinstance(c, str) else d for d, c in zip(P["drug_inn"], P["who_category"])], fontsize=fs(6))
    a1.set_xlabel("Domestic studies")
    a1.legend(frameon=False, fontsize=fs(6), loc="lower right")
    if not JFST:
        a1.set_title("Domestic surveys: drugs tested and detected", fontsize=7.5, loc="left", color=INK)
    k = {kk: v for kk, v in rs.items() if v > 0}
    kk = sorted(k, key=k.get)
    a2.barh(range(len(kk)), [k[x] for x in kk], color=ORANGE, height=0.6)
    a2.set_yticks(range(len(kk)))
    a2.set_yticklabels(kk, fontsize=fs(6))
    for i, x in enumerate(kk):
        a2.text(k[x] + 0.3, i, str(k[x]), va="center", fontsize=fs(6), color=INK)
    a2.set_xlabel("EU RASFF notifications,\n2020–2026" if JFST else "EU RASFF notifications, 2020–2026")
    if JFST:
        a2.set_xlim(0, max(k.values()) * 1.15)           # room for the value labels inside the panel
    if JFST:
        panel_letter(a1, "a")
        panel_letter(a2, "b")
    else:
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
    ax.text(310, 2, "Dashed line: n = 299, the sample that\ndetects a 1% prevalence with 95%\nprobability",
            fontsize=fs(6), color=INK2, va="bottom", ha="left")
    ax.plot([], [], "o", color=BLUE, ms=3.5, label="No sample above the limit")
    ax.plot([], [], "o", mfc="white", mec=ORANGE, ms=6, mew=1.2, label="At least one sample above the limit")
    ax.legend(frameon=False, fontsize=fs(6), loc="center right")
    ax.set_yticks(y)
    ax.set_yticklabels(T["subgroup"].str.replace("state: ", ""), fontsize=fs(6))
    ax.set_xlabel("Samples tested in the FSSAI 2018 national milk survey")
    if not JFST:
        ax.set_title("Milk samples per State or Union Territory", fontsize=7.5, loc="left", color=INK)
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
