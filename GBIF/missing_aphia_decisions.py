"""GBIF names without an AphiaID: new ones are appended to GBIF/gbif_missing_aphiaID_manual.xlsx (since 2026-12-17, user).

Called by All_data/merge_all.ipynb. A name that a list of the taxon filter (Filters/taxon_removals_manual.xlsx) removes, going by
GBIF's own classification, gets remove = x and decided_by = "auto: <rule>". These rows are worked out again on every run, so they
follow the rules. All other new names wait for the curator: aphiaID, or remove = x. Existing rows are never changed.
"""
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "Filters"), str(ROOT / "Validate_nomenclature")]
MANUAL = ROOT / "GBIF" / "gbif_missing_aphiaID_manual.xlsx"


def update_manual(missing, name_key, path=MANUAL):
    """missing: the names without AphiaID of this run (one row per name). name_key(names, phyla): the file's key."""
    from taxa_decisions import GROUPS, read_nomenclature
    from taxon_filter_check import Filter
    taxon_filter = Filter(read_nomenclature(), pd.read_excel(GROUPS))

    def rule(row):
        taxon = {c: (None if pd.isna(row.get(c)) else row.get(c)) for c in ("phylum", "class", "order", "family", "genus")}
        taxon["valid_name"] = str(name_key([row["acceptedScientificName"]], [None]).iloc[0]).rstrip("|").capitalize()
        return taxon_filter.route(-1, taxon)[0]

    book = openpyxl.load_workbook(path)
    sheet = book.worksheets[0]
    header = [cell.value for cell in sheet[1]]
    if "decided_by" not in header:
        header.append("decided_by")
        sheet.cell(1, len(header)).value = "decided_by"
    manual = pd.DataFrame([r[:len(header)] + (None,) * (len(header) - len(r)) for r in sheet.iter_rows(min_row=2, values_only=True)], columns=header)
    changed = False
    # auto rows follow the rules of today; a row to which the curator gave an aphiaID is the curator's
    for i in manual.index[manual["decided_by"].astype("string").str.startswith("auto").fillna(False)]:
        where = rule(manual.loc[i])
        mine = pd.notna(manual.at[i, "aphiaID"])
        values = (manual.at[i, "remove"], "curator") if mine else ("x", f"auto: {where}") if where else (None, None)
        if values != (manual.at[i, "remove"], manual.at[i, "decided_by"]):
            sheet.cell(i + 2, header.index("remove") + 1).value, sheet.cell(i + 2, header.index("decided_by") + 1).value = values
            changed = True
    known = set(name_key(manual["acceptedScientificName"], manual["phylum"]).dropna())
    new = missing[~name_key(missing["acceptedScientificName"], missing["phylum"]).isin(known).to_numpy()]
    n_auto = 0
    for row in new.to_dict("records"):
        where = rule(row)
        n_auto += bool(where)
        row.update({"remove": "x" if where else None, "decided_by": f"auto: {where}" if where else None, "aphiaID": None})
        sheet.append([None if pd.isna(row.get(c)) else row.get(c) for c in header])
        changed = True
    if changed:
        try:
            book.save(path)
        except PermissionError:
            raise PermissionError(f"{path.name} is open in Excel: close it and run the step again") from None
    print(f"New names appended to {path.name}: {len(new)}, of which removed by the taxon filter's rules: {n_auto}")
