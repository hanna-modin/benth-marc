"""Removal (or flagging) of single records by curator's decision (since 2026-12-20).

For records that no rule can find, e.g. Antarctic museum specimens placed in the Arctic because the minus sign of the latitude is
missing (SOURCE_ERRORS.md OG-63, OG-64). Whole taxa, datasets and positions on land have their own files.

The decisions are in Corrections/record_removals_manual.xlsx (sheet `removals`, one row per record; the user owns the file):
  remove   the record is removed
  flag     the record stays, with flagged = True and the reason in flaggedComment
  keep     the record stays; also without a decision (those rows are printed)
A record that is in both GBIF and OBIS needs a row for each: otherwise the copy takes the place of the removed record at the deduplication.

Used in All_data/merge_all.ipynb, before the AphiaIDs are looked up. A row finds its record by sourceDatabase + sourceID, or, when that ID is
gone, by sourceDatabase + datasetKey + occurrenceID. Then the record must still be at the row's position:
- record not in the data (removed or corrected by the publisher, or a new ID): reported, the step goes on;
- record at another position: the step stops, because the publisher may have corrected it. Check the row.
The removed records are listed in Corrections/record_removals_log.csv (rewritten at every run).
"""
from pathlib import Path

import pandas as pd

MANUAL_PATH = Path("Corrections/record_removals_manual.xlsx")
LOG_PATH = Path("Corrections/record_removals_log.csv")
POSITION_TOLERANCE = 0.005   # degrees, as in record_corrections.py
TEXT_COLUMNS = ["sourceDatabase", "sourceID", "datasetKey", "occurrenceID", "scientificName", "decision", "reason", "source"]
DECISIONS = {"remove", "flag", "keep"}


def _text(series):
    return series.astype("string").str.strip().replace("", pd.NA)


def read_removals(path=MANUAL_PATH):
    path = Path(path).as_posix()   # for the messages
    table = pd.read_excel(path, sheet_name="removals", dtype=object)
    missing = [c for c in TEXT_COLUMNS + ["latitude", "longitude"] if c not in table.columns]
    if missing:
        raise ValueError(f"{path}: sheet 'removals' lacks columns {missing}")
    table = table.dropna(how="all").reset_index(drop=True)
    for column in TEXT_COLUMNS:
        table[column] = _text(table[column])
    table["decision"] = table["decision"].str.lower()
    for column in ["latitude", "longitude"]:
        table[column] = pd.to_numeric(table[column], errors="raise").astype("float64")
    problems = {
        "decision must be remove, flag, keep or empty": table["decision"].notna() & ~table["decision"].isin(DECISIONS),
        "sourceDatabase, sourceID, datasetKey, latitude and longitude must be filled":
            table[["sourceDatabase", "sourceID", "datasetKey", "latitude", "longitude"]].isna().any(axis=1),
        "a row with decision remove or flag needs a reason": table["decision"].isin(["remove", "flag"]) & table["reason"].isna(),
        "the same record is listed twice": table.duplicated(["sourceDatabase", "sourceID"], keep=False),
    }
    for problem, rows in problems.items():
        if rows.any():
            raise ValueError(f"{path}: {problem}:\n"
                             f"{table.loc[rows, ['sourceDatabase', 'sourceID', 'scientificName', 'decision']].to_string(index=False)}")
    return table


def remove_records(data, path=MANUAL_PATH, log_path=LOG_PATH):
    """data without the records of the `remove` rows (new index), those of the `flag` rows flagged; writes the log."""
    path = Path(path).as_posix()   # for the messages
    table = read_removals(path)
    show = ["sourceDatabase", "sourceID", "scientificName"]
    undecided = table[table["decision"].isna()]
    if len(undecided):
        print(f"{len(undecided)} rows of {path} without a decision; their records stay:")
        print(undecided[show].to_string(index=False))
    rows = table[table["decision"].isin(["remove", "flag"])]

    database, dataset = _text(data["sourceDatabase"]), _text(data["datasetKey"])
    source_id, occurrence_id = _text(data["sourceID"]), _text(data["occurrenceID"])
    # only the records that can match, so that the loop is fast
    candidate = (source_id.isin(rows["sourceID"]) | occurrence_id.isin(rows["occurrenceID"].dropna())).fillna(False).astype(bool)
    near = data.index[candidate]
    database, dataset, source_id, occurrence_id = (s[near] for s in (database, dataset, source_id, occurrence_id))
    latitude, longitude = (data.loc[near, c].astype("float64") for c in ("decimalLatitudeStart", "decimalLongitudeStart"))

    found, not_found, moved = {}, [], []
    for number, row in rows.iterrows():
        match = (database.eq(row["sourceDatabase"]) & source_id.eq(row["sourceID"])).fillna(False)
        if not match.any() and pd.notna(row["occurrenceID"]):
            match = (database.eq(row["sourceDatabase"]) & dataset.eq(row["datasetKey"])
                     & occurrence_id.eq(row["occurrenceID"])).fillna(False)
        hits = list(near[match.to_numpy(bool)])
        if not hits:
            not_found.append(number)
            continue
        if len(hits) > 1:
            raise ValueError(f"{path}: the row of {row['sourceDatabase']} {row['sourceID']} fits {len(hits)} records")
        hit = hits[0]
        if not (abs(latitude[hit] - row["latitude"]) <= POSITION_TOLERANCE and abs(longitude[hit] - row["longitude"]) <= POSITION_TOLERANCE):
            moved.append(f"{row['sourceDatabase']} {row['sourceID']} ({row['scientificName']}): {row['latitude']}, {row['longitude']} in the "
                         f"file, {latitude[hit]}, {longitude[hit]} in the data")
        found[hit] = number
    if moved:
        raise ValueError(f"{len(moved)} listed records have another position than in {path}: the publisher may have corrected them.\n"
                         + "\n".join(moved) + "\nWHAT TO DO:\n  1. Look the record up at the source.\n  2. Is the new position right: "
                         "type keep in column decision. Still wrong: type the new latitude and longitude in the row.\n"
                         "  3. Save and close the file, then run: python run_pipeline.py --from 9")
    if not_found:
        print(f"{len(not_found)} listed records are not in the data (gone from the source, outside the area, or with a new ID):")
        print(rows.loc[not_found, show].to_string(index=False))

    flagged = [hit for hit, number in found.items() if rows.at[number, "decision"] == "flag"]
    for hit in flagged:
        row, old = rows.loc[found[hit]], data.at[hit, "flaggedComment"]
        # one comment: "; " separates the comments in flaggedComment (Final/flag_categories.py splits there)
        comment = f"{row['reason']} (curator's decision, {path})".replace("; ", ", ")
        if pd.isna(old) or comment not in str(old):   # safe to rerun
            data.at[hit, "flaggedComment"] = comment if pd.isna(old) or not str(old).strip() else f"{old}; {comment}"
        data.at[hit, "flagged"] = True
    log = data.loc[list(found), ["sourceDatabase", "sourceID", "datasetKey", "occurrenceID", "verbatimScientificName",
                             "decimalLatitudeStart", "decimalLongitudeStart"]].copy()
    for column in ["decision", "reason", "source"]:
        log[column] = [rows.at[number, column] for number in found.values()]
    if log_path is not None:
        log.to_csv(log_path, index=False)
    removed = [hit for hit in found if hit not in flagged]
    result = data.drop(index=removed).reset_index(drop=True)
    print(f"Removed {len(removed)} and flagged {len(flagged)} single records ({path}); {len(result):,} records left")
    return result
