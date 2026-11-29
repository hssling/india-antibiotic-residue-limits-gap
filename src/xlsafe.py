"""Neutralise spreadsheet formula injection in text that came from external sources (titles, abstracts, quotes).

openpyxl writes a string that starts with '=' as a live formula, and Excel also evaluates cells starting with '+', '-',
'@', tab or carriage return. Such cells are prefixed with a single quote so they are stored and shown as text.
"""
import pandas as pd

_TRIGGERS = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(v):
    if isinstance(v, str) and v.lstrip(" ").startswith(_TRIGGERS):
        return "'" + v
    return v


def safe_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Every value is checked whatever the column dtype (object, string, categorical); headers are cleaned too."""
    out = df.copy()
    for c in out.columns:
        out[c] = out[c].astype(object).map(safe_cell)
    out.columns = [safe_cell(str(c)) for c in out.columns]
    return out


def guard_author_file(path, sheet, columns):
    """Refuse to overwrite a workbook the author has already filled in."""
    import os
    if not os.path.exists(path):
        return
    try:
        df = pd.read_excel(path, sheet_name=sheet, dtype=str)
    except Exception:
        return
    filled = [c for c in columns if c in df.columns and df[c].fillna("").str.strip().ne("").any()]
    if filled:
        raise SystemExit(f"{os.path.basename(path)} already has author entries in {filled}; not overwriting. "
                         "Move or rename it first if a rebuild is really intended.")
