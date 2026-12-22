"""The curator's decision per OBIS/GBIF dataset: Datasets/datasets_GBIF_OBIS_manual.xlsx.

decision  = keep    the dataset is used (wholly or partly benthic; the taxon filters remove the rest)
          = remove  all its records are removed in All_data/merge_all.ipynb
          = empty   no decision yet: step 3 (Datasets/datasets.ipynb) and step 9 (merge_all) stop
uncertain = x       the curator was not sure (information only, no step acts on it)
(The column Reason was removed by the user on 2026-12-17: do not add it again.)
The column `decision` was called `Keep` until 2026-12-22 (one name for the curator's decision column in every manual file, user).

Since 2026-12-17 (user): step 3 appends new datasets to the file by itself and stops until they are decided. Before, Keep
was F (full) / P (partial) = keep, R = remove, U (uncertain) = remove; U is now remove + uncertain = x. Existing rows are
never changed by the pipeline.
"""
from pathlib import Path

import openpyxl
import pandas as pd

MANUAL = Path("Datasets/datasets_GBIF_OBIS_manual.xlsx")
DECISIONS = {"keep", "remove"}
COLUMN = "decision"     # the curator's column; "Keep" until 2026-12-22


def _norm(series):
    return series.astype("string").str.strip().str.lower().replace({"": pd.NA})


def read_decisions(path=MANUAL):
    """The manual file with normalised datasetKey, decision and uncertain. Stops on a double key or an unknown value."""
    table = pd.read_excel(path, dtype=object)
    if "Keep" in table.columns and COLUMN not in table.columns:
        raise ValueError(f"{path}: the column Keep was renamed decision on 2026-12-22: rename it in the file")
    missing = {"datasetKey", COLUMN, "uncertain"} - set(table.columns)
    if missing:
        raise ValueError(f"{path}: column(s) missing: {sorted(missing)}")
    for column in ("datasetKey", COLUMN, "uncertain"):
        table[column] = _norm(table[column])
    table = table[table["datasetKey"].notna()].copy()
    double = table.loc[table["datasetKey"].duplicated(), "datasetKey"].tolist()
    if double:
        raise ValueError(f"{path}: datasetKey in more than one row: {double}")
    bad = sorted(set(table[COLUMN].dropna()) - DECISIONS)
    if bad:
        raise ValueError(f"{path}: column {COLUMN} holds {bad}; use keep or remove")
    bad = sorted(set(table["uncertain"].dropna()) - {"x"})
    if bad:
        raise ValueError(f"{path}: column uncertain holds {bad}; use x or leave empty")
    return table


def append_new_datasets(datasets, path=MANUAL):
    """Append the datasets of this harvest that are not in the manual file, with decision empty. Returns how many."""
    manual = read_decisions(path)
    new = datasets[~_norm(datasets["datasetKey"]).isin(manual["datasetKey"])].drop_duplicates("datasetKey")
    if new.empty:
        return 0
    # a dataset with the same title was decided before (e.g. the other copy of OBIS/GBIF, or republished): mention it
    decided = manual[manual[COLUMN].notna() & manual["title"].notna()]
    same_title = decided.groupby(_norm(decided["title"]))[COLUMN].agg(lambda k: " / ".join(sorted(set(k))))
    book = openpyxl.load_workbook(path)
    sheet = book.worksheets[0]
    header = [cell.value for cell in sheet[1]]
    for _, row in new.iterrows():
        values = {c: row[c] for c in header if c in new.columns and pd.notna(row[c])}
        values.pop(COLUMN, None)
        earlier = same_title.get(str(row["title"]).strip().lower())
        if earlier:
            print(f"Same title as a dataset marked {earlier}: {row['title']} ({row['source']}, {row['datasetKey']})")
        sheet.append([values.get(c) for c in header])
    try:
        book.save(path)
    except PermissionError:
        raise PermissionError(f"{path} is open in Excel: close it and run the step again") from None
    return len(new)


def stop_if_undecided(path=MANUAL, step=3):
    """Stop, and say what to do, while a dataset has no decision."""
    table = read_decisions(path)
    undecided = table[table[COLUMN].isna()]
    if undecided.empty:
        print(f"{path}: all {len(table)} datasets have a decision")
        return
    raise ValueError(
        f"{len(undecided)} datasets have no decision yet.\n"
        f"WHAT TO DO:\n"
        f"  1. Open {Path(path).as_posix()} and filter column {COLUMN} on empty cells (new datasets are at the bottom).\n"
        f"  2. Type keep or remove in column {COLUMN} (optional: x in column uncertain).\n"
        f"  3. Save and close the file, then run: python run_pipeline.py --from {step}")
