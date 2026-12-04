"""Export the public release dataset (Food Control research-data Option C: deposit and link).

Writes, from the author-checked local files:
  data/extracted/studies_checked*.csv, results_checked*.csv  - the extracted study-level dataset with the verbatim
      source quotations removed (they are copyrighted text from the articles; every value keeps its 'location' so it
      can be traced back to the page, table or figure of the source)
  outputs/*.csv|json, outputs/advanced/*, outputs/figures/*.png and figure data - the analysis outputs reported in
      the paper
Nothing else under data_local/ or data_raw/ (full texts, abstracts, workbooks, downloaded documents) is released.

Usage:  python -X utf8 -I src/23_export_public.py
"""
import glob
import os
import re
import shutil

import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIN = os.path.join(REPO, "data_local", "final")
LOUT = os.path.join(REPO, "data_local", "outputs")
DATA = os.path.join(REPO, "data", "extracted")
POUT = os.path.join(REPO, "outputs")
QUOTE = re.compile(r"(^quote$|_quote$)")


def main():
    os.makedirs(DATA, exist_ok=True)
    for name in ("studies_checked", "studies_checked_round2", "results_checked", "results_checked_round2"):
        d = pd.read_csv(os.path.join(FIN, name + ".csv"), dtype=str)
        drop = [c for c in d.columns if QUOTE.search(c)]
        d.drop(columns=drop).to_csv(os.path.join(DATA, name + ".csv"), index=False)
        print(f"data/extracted/{name}.csv  {d.shape[0]} rows, dropped {len(drop)} quote columns")
    for sub in ("", "advanced"):
        os.makedirs(os.path.join(POUT, sub), exist_ok=True)
        for f in glob.glob(os.path.join(LOUT, sub, "*.csv")) + glob.glob(os.path.join(LOUT, sub, "*.json")):
            shutil.copy(f, os.path.join(POUT, sub, os.path.basename(f)))
    for figdir in ("figures", "figures_jfst"):             # figures_jfst: FIG_STYLE=jfst layout (J Food Sci Technol)
        if not os.path.isdir(os.path.join(LOUT, figdir)):
            continue
        os.makedirs(os.path.join(POUT, figdir), exist_ok=True)
        for f in glob.glob(os.path.join(LOUT, figdir, "*.png")) + glob.glob(os.path.join(LOUT, figdir, "*.csv")):
            shutil.copy(f, os.path.join(POUT, figdir, os.path.basename(f)))
    print("outputs/ refreshed from data_local/outputs/")


if __name__ == "__main__":
    main()
