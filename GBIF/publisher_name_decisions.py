"""Publisher's names that WoRMS does not settle: GBIF/publisher_names_manual.xlsx (since 2026-12-20, user).

Called by GBIF/gbif_aphiaid.py (step 8). It looks up the publisher's own name in WoRMS before GBIF's accepted name. Where WoRMS has
several taxa for the name, no valid name, an uncertain name, another author or only a similar spelling, or where the name holds more than
one taxon ("Cossura longocirrata/pygodactylata"), the name is appended to the
file and step 8 stops until it has a decision:

decision  = an AphiaID   these records get this AphiaID
          = gbif         GBIF's accepted name decides, as for all other names; a record that GBIF could not place (empty phylum) is left out

One row = one publisher's name (as cleaned by gbif_aphiaid.py, with the author when it has one) in one phylum. A decision wins over the
automatic choice. Existing rows are never changed by the pipeline. The publisher's own WoRMS id, where there is one, still wins.
The file has extra columns with clues (where the records are, where the candidates live, ...), filled once on 2026-12-20; new rows leave them empty.
"""
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font

COLUMNS = ["publisher_name", "phylum", "reason", "records", "datasets", "gbif_name", "gbif_aphiaID", "gbif_taxon", "worms_candidates",
           "suggestion", "suggestion_why", "decision", "note"]
WIDTHS = dict(zip(COLUMNS, [38, 14, 34, 9, 9, 42, 14, 30, 90, 12, 50, 12, 40]))
README = [
    ("publisher_name, phylum", "the name as the publisher wrote it (without rank words such as Order), and GBIF's phylum (empty: GBIF could not place the name): the key of the row"),
    ("reason", "why WoRMS does not settle the name"),
    ("records, datasets", "GBIF records of kept datasets with this name when the row was added"),
    ("gbif_name, gbif_aphiaID, gbif_taxon", "GBIF's accepted name(s) for these records and what it gives in WoRMS when the row was added"),
    ("worms_candidates", "the WoRMS records of the name in this phylum: AphiaID, name, author [status] -> valid AphiaID, valid name"),
    ("suggestion, suggestion_why", "a proposal and its reason; not used by any step"),
    ("decision", "CURATOR: an AphiaID, or gbif (GBIF's accepted name decides). Step 8 stops while it is empty"),
    ("note", "CURATOR: free text"),
]


def row_key(names, phyla):
    """Key of a row: name and phylum, lower case, single spaces."""
    def clean(values):
        return pd.Series(list(values), dtype="string").fillna("").str.split().str.join(" ").str.lower()
    return clean(names) + "|" + clean(phyla)


def read_decisions(path):
    """The manual file with the column `key` and a checked `decision` (text: digits or gbif). Stops on a double row or another value."""
    if not Path(path).exists():
        return pd.DataFrame(columns=[*COLUMNS, "key"], dtype="string")
    table = pd.read_excel(path, sheet_name="names", dtype="string")
    missing = [c for c in COLUMNS if c not in table]
    if missing:
        raise ValueError(f"{path}: columns missing: {missing}")
    table = table[table["publisher_name"].notna()].reset_index(drop=True)
    table["key"] = row_key(table["publisher_name"], table["phylum"])
    if table["key"].duplicated().any():
        raise ValueError(f"{path}: names in more than one row: {sorted(table.loc[table['key'].duplicated(), 'publisher_name'])}")
    table["decision"] = table["decision"].str.strip().str.lower().str.replace(r"\.0$", "", regex=True).replace({"": pd.NA})
    bad = table["decision"].notna() & ~table["decision"].str.fullmatch(r"gbif|[1-9]\d*").fillna(False)
    if bad.any():
        raise ValueError(f"{path}: column decision holds {sorted(set(table.loc[bad, 'decision']))}; use an AphiaID or gbif")
    return table


def decided_names(names, phyla, path):
    """True for records whose publisher's name (verbatimScientificName) has an AphiaID as decision."""
    from gbif_aphiaid import clean_publisher_name, unplaced_name
    table = read_decisions(path)
    keys = set(table.loc[table["decision"].ne("gbif").fillna(False), "key"])
    names, phyla = pd.Series(list(names), dtype="string"), pd.Series(list(phyla), dtype="string")
    unplaced = phyla.fillna("").str.strip().eq("")
    names[unplaced] = names[unplaced].map(unplaced_name).astype("string")
    cleaned = names.map({n: clean_publisher_name(n)[0] or " ".join(n.split()) for n in names.dropna().unique()})
    return row_key(cleaned, phyla).isin(keys).to_numpy(bool)


def suggest(row, shared_group=None):
    """(suggestion, why) for a new row, from WoRMS and GBIF only; (None, None) when they do not point to one answer.
    shared_group: function that gives the lowest shared group of several AphiaIDs (only for names with more than one taxon)."""
    valid = {part.split("] -> ")[1].split()[0] for part in str(row["worms_candidates"]).split("; ") if "] -> " in part}
    if row["reason"].startswith("more than one") and shared_group:
        group = shared_group(sorted(int(v) for v in valid))
        return (str(group[0]), f"lowest group that holds all taxa of the name: {group[1]}") if group else (None, None)
    if row["reason"].startswith("several") and row["gbif_aphiaID"] in valid:
        return "gbif", "GBIF's taxon is one of the WoRMS candidates"
    if row["reason"].startswith("uncertain") and " " in row["publisher_name"]:
        return "gbif", "WoRMS calls the name uncertain, GBIF's taxon is a settled one"
    return None, None


def append_new(rows, path):
    """Append rows (a table with the columns of the file) whose name is not in it yet; decision and note stay empty. Returns how many."""
    path = Path(path)
    new = rows[~row_key(rows["publisher_name"], rows["phylum"]).isin(set(read_decisions(path)["key"])).to_numpy()]
    if new.empty:
        return 0
    if path.exists():
        book = openpyxl.load_workbook(path)
        sheet = book["names"]
    else:
        book = openpyxl.Workbook()
        sheet = book.active
        sheet.title = "names"
        sheet.append(COLUMNS)
        sheet.freeze_panes = "B2"
        for cell in sheet[1]:
            cell.font = Font(bold=True)
            sheet.column_dimensions[cell.column_letter].width = WIDTHS[cell.value]
        readme = book.create_sheet("readme")
        for line in [("column", "meaning"), *README]:
            readme.append(line)
        readme.column_dimensions["A"].width, readme.column_dimensions["B"].width = 38, 110
        for cell in readme[1]:
            cell.font = Font(bold=True)
    header = [cell.value for cell in sheet[1]]
    for row in new.to_dict("records"):
        row.update(decision=None, note=None)
        sheet.append([None if pd.isna(row.get(c)) else row.get(c) for c in header])
        sheet.cell(sheet.max_row, header.index("worms_candidates") + 1).alignment = Alignment(wrap_text=True, vertical="top")
    sheet.auto_filter.ref = sheet.dimensions
    try:
        book.save(path)
    except PermissionError:
        raise PermissionError(f"{path} is open in Excel: close it and run the step again") from None
    return len(new)
