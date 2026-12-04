# Regulated versus detected: India's antibiotic residue limits against residues reported in food

Analysis plan, search, digitised regulations, extracted study-level data and analysis code for a systematic review
by Siddalingaiah H S: *Regulated versus detected: a systematic review of antibiotic residues in Indian food against
India's residue limits*.

**Status:** v1.1.2 is the version reported in the paper as submitted to the *Journal of Food Science and Technology*. It runs the narrow-scope sensitivity analysis planned in D7 (deviation D15: "all edible animal tissues" read as terrestrial meat only, `regulatory/fssai_status_lookup_narrow.csv`; the result equals the primary measure) and corrects the A1 label for honey limits; no estimate changed. v1.1.1 applied the corrections of an independent review (deviation D13: the EU enrofloxacin MRL, set for the sum of enrofloxacin and ciprofloxacin, now also covers ciprofloxacin; the other quinolones with Indian limits are drawn in the regulatory map; class-level statuses and WHO categories made consistent between analyses) and added post hoc sensitivity analyses of the coverage measure (D14, `src/25_gap_sensitivity.py`). v1.1.0 added the analytical-methods analysis (A7, `src/24_methods.py`, D12) and the journal figure layout (`FIG_STYLE=jfst`); v1.0.0 accompanied an earlier submission. The analysis plan (v1.0, `docs/ANALYSIS_PLAN.md`)
and search strategy (`docs/SEARCH_STRATEGY.md`) were frozen on 29 November 2026 before any record was screened and
released as v0.1.0. Every departure from the plan is dated and justified in `docs/DEVIATIONS.md` (D1–D15), each
logged before the affected analysis was run.

**Archived:** concept DOI [10.5281/zenodo.24646272](https://doi.org/10.5281/zenodo.24646272) (resolves to the latest
version); v1.1.2 (this release, reported in the paper), [10.5281/zenodo.24844248](https://doi.org/10.5281/zenodo.24844248); v1.1.1, [10.5281/zenodo.24843544](https://doi.org/10.5281/zenodo.24843544); v1.1.0, [10.5281/zenodo.24842660](https://doi.org/10.5281/zenodo.24842660); v1.0.0, [10.5281/zenodo.24655494](https://doi.org/10.5281/zenodo.24655494); analysis plan v0.1.0, [10.5281/zenodo.24646273](https://doi.org/10.5281/zenodo.24646273).

## What is here

| Folder | Content |
|---|---|
| `docs/` | Analysis plan, search strategy, feasibility check, deviations log, full-text screening guide, extraction schema |
| `search/` | Search and screening logs (record IDs, decisions and reasons), PRISMA counts, reliability statistics, grey-literature sources |
| `regulatory/` | FSSAI residue limits and lists digitised from the official texts for each regulatory period (P1a–P4), the drug × food × period status lookup, sampling periods assigned to each study, WHO MIA categories, Codex and EU comparators |
| `data/extracted/` | The extracted, author-checked study-level dataset: study characteristics, risk-of-bias ratings and every result row (food, drug, samples tested, positive, above limit, benchmark, method, location in the source) |
| `outputs/` | Results reported in the paper: detected drug–food pairs, study estimates, pooled estimates, subgroups, sensitivity analyses, exploratory analyses A1–A6 (`outputs/advanced/`), analytical methods A7 (`outputs/methods_*`), post hoc coverage sensitivity analyses (`outputs/gap_sensitivity.json`), RASFF notifications, figures (`outputs/figures/`; journal layout in `outputs/figures_jfst/`) |
| `src/` | The pipeline, numbered in run order |
| `tests/` | Checks of the regulatory lookup |

The verbatim source quotations used during extraction and checking are not released, because they are copyrighted
text. Each result row keeps its `location` (page, table or figure), so every value can be traced to its source. Full
texts, abstracts and downloaded documents are not redistributed.

## Reproducing the results

```
pip install pandas numpy scipy statsmodels matplotlib pyyaml openpyxl
python -X utf8 -I src/13_regulatory_status.py   # status of each drug-food pair in each period
python -X utf8 -I src/14_analysis.py            # coverage, prevalence, exceedance, sensitivity
python -X utf8 -I src/21_advanced.py            # exploratory analyses A1-A6
python -X utf8 -I src/24_methods.py             # analytical methods A7 (post hoc, descriptive)
python -X utf8 -I src/25_gap_sensitivity.py     # coverage measure: sensitivity analyses (D14 post hoc; D15 narrow scope)
python -X utf8 -I src/18_fig_regmap.py          # Fig. 1 (regulatory map)
python -X utf8 -I src/22_figures.py             # Figs. 2-4 and Fig. S1
FIG_STYLE=jfst python -X utf8 -I src/18_fig_regmap.py   # same figures, J Food Sci Technol layout (174 mm, EPS/TIFF)
FIG_STYLE=jfst python -X utf8 -I src/22_figures.py
python -X utf8 -I -m pytest -q tests
```

The WHO, Codex and EU comparator tables (`regulatory/comparator_lookup.csv`, `who_mia_map.csv`,
`regmap_comparison.csv`) were parsed from the official documents by `src/comparators/` and `src/16_comparators.py`;
the documents themselves are not redistributed (sources and versions in `regulatory/comparator_sources.json`).

`src/14_analysis.py` reads `data/extracted/` when the private working folder `data_local/` is absent. Run from the
public dataset in a fresh clone, the steps above reproduce `outputs/` (including `outputs/methods_*`) and `outputs/advanced/` exactly (the binomial GLMM estimates are written to four decimals because the optimiser
differs between runs in the sixth; D13.5). Outputs are written to `data_local/outputs/`. The RASFF Window
export used by `src/17_export_evidence.py` is not redistributed; its processed result is in `outputs/rasff_*.csv|json`,
which `src/21_advanced.py` (A4) reads when no local export exists.

## Licence

Code: MIT (`LICENSE`). Data, regulatory datasets and outputs: CC BY 4.0 (`LICENSE-DATA`).

## Citation

See `CITATION.cff`. Please cite the version you used, or the concept DOI above.
