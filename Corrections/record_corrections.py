"""Corrections of single values (position, depth, ...) that are wrong in the source, by curator's decision.

The decisions are in Corrections/record_corrections_manual.xlsx (sheet `corrections`, one row per dataset x event x
column; the user owns the file). Only rows with decision = 'apply' are used. Each corrected record gets flagged = True
and a flaggedComment (appended with "; ") that names the old and new value and the source; every change is written to
a log csv.

Safe to rerun on its own output: a record whose value already equals new_value and whose flaggedComment already holds
the correction's comment is skipped. The step stops if a row matches no record, or if a matched record holds neither
old_value nor new_value (the source data changed: check the row). A record that holds new_value without the comment is
already right (the source or an earlier step gives that value now, e.g. GBIF/gbif_aphiaid.py since it skips deleted WoRMS
ids, 2026-12-25): left as it is, not flagged, and named in the output. Such a row stays a guard: it corrects the value again
if it comes back (user 2026-12-25: the two Dacrydium rows stay apply). An empty new_value
empties the value (since 2026-12-22, e.g. depth 0 m that stands for a missing depth). An emptied density loses its densityUnit too.

A density that is really the number in the sample (since 2026-12-30, SOURCE_ERRORS CB-22): column = density, new_value = individualCount.
The value moves to individualCount, density and densityUnit become empty. A biomass per sample needs its own row (biomassUnit g/m2 -> g).

Two steps use the file (column `step`; empty = merge):
- `merge`: at the end of All_data/merge_all.ipynb, so that every later step (LME, GEBCO depth, land check,
  deduplication) sees the corrected values.
- `gear`: at the start of Gear/gear.ipynb, for values that Recovery fills (e.g. gear from occurrenceRemarks), which do
  not exist yet at the merge.

Records are matched on sourceDatabase + datasetKey, plus eventID and/or the position (`latitude`/`longitude`,
compared with decimalLatitudeStart/decimalLongitudeStart within POSITION_TOLERANCE degrees) for records without an
eventID. A row that corrects a position itself takes only the records that have exactly its old (or new) value, so that stations
closer together than the tolerance can each have a row. Optional column `occurrenceID` (since 2026-12-17): only that record, e.g. when other species share the position.
Optional column `verbatimScientificName` (since 2026-12-20): only records with this name as the source wrote it, e.g. a wrong aphiaID for one
name of a dataset. Optional column `sourceID` (since 2026-12-30): only that record, e.g. when a grab and a dredge found the same species at one
station. A row needs an eventID, a position, an occurrenceID, a sourceID or a verbatimScientificName. OBIS and GBIF copies need a row each.
"""
from pathlib import Path

import numpy as np
import pandas as pd

MANUAL_PATH = Path("Corrections/record_corrections_manual.xlsx")
LOG_PATH = Path("Corrections/record_corrections_log.csv")
KEY_COLUMNS = ["sourceDatabase", "datasetKey", "eventID"]
NUMERIC_TOLERANCE = 1e-6
POSITION_TOLERANCE = 0.005
STEPS = ("merge", "gear")
MATCH_COLUMNS = KEY_COLUMNS + ["latitude", "longitude", "occurrenceID", "verbatimScientificName", "sourceID"]
# corrected columns that are also the match position: on a rerun the records are found at the new value
POSITION_COLUMNS = {"decimalLatitudeStart": "latitude", "decimalLongitudeStart": "longitude"}


def _near(data, latitude, longitude):
    """Records whose start position is within POSITION_TOLERANCE degrees of latitude, longitude."""
    return ((data["decimalLatitudeStart"].astype("float64") - latitude).abs().le(POSITION_TOLERANCE)
            & (data["decimalLongitudeStart"].astype("float64") - longitude).abs().le(POSITION_TOLERANCE)).fillna(False)


def _text(value):
    if pd.isna(value):
        return pd.NA
    text = str(value).strip()
    return pd.NA if text == "" else text


def _same(series, value):
    """Element-wise: series equals value (numbers within NUMERIC_TOLERANCE, else as stripped text)."""
    if pd.api.types.is_numeric_dtype(series):
        number = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
        if pd.isna(number):
            return pd.Series(False, index=series.index)
        return (series.astype("float64") - float(number)).abs().le(NUMERIC_TOLERANCE).fillna(False)
    return series.astype("string").str.strip().eq(str(value).strip()).fillna(False)


def _empties(row):
    """True if the row empties the value (new_value left empty)."""
    return pd.isna(_text(row["new_value"]))


def _moves(row):
    """True if the row moves a density to individualCount (the value is the number in the sample)."""
    return row["column"] == "density" and not _empties(row) and _text(row["new_value"]) == "individualCount"


def correction_comment(row):
    """The flaggedComment text of one correction row. One comment: "; " separates the comments in flaggedComment
    (Final/flag_categories.py splits there), so a "; " in the row's texts becomes ", "."""
    new = "empty" if _empties(row) else row["new_value"]
    if _moves(row):
        new = "empty (it is the number in the sample, now in individualCount)"
    return (f"{row['column']} corrected from {row['old_value']} to {new}: {row['source']} "
            f"(curator's decision, {MANUAL_PATH.as_posix()})").replace("; ", ", ")


def read_corrections(path=MANUAL_PATH):
    table = pd.read_excel(path, sheet_name="corrections", dtype=object)
    required = KEY_COLUMNS + ["column", "old_value", "new_value", "reason", "source", "decision"]
    missing = [c for c in required if c not in table.columns]
    if missing:
        raise ValueError(f"{path}: sheet 'corrections' lacks columns {missing}")
    for column in ["step", "latitude", "longitude", "occurrenceID", "verbatimScientificName", "sourceID"]:
        if column not in table.columns:
            table[column] = pd.NA
    for column in KEY_COLUMNS + ["column", "decision", "source", "step", "occurrenceID", "verbatimScientificName", "sourceID"]:
        table[column] = table[column].map(_text)
    table["decision"] = table["decision"].str.lower()
    table["step"] = table["step"].str.lower().fillna("merge")
    bad = sorted(set(table["step"]) - set(STEPS))
    if bad:
        raise ValueError(f"{path}: step must be one of {STEPS}, found {bad}")
    for column in ["latitude", "longitude"]:
        table[column] = pd.to_numeric(table[column], errors="raise")
    no_key = (table["eventID"].isna() & table["occurrenceID"].isna() & table["sourceID"].isna() & table["verbatimScientificName"].isna()
              & (table["latitude"].isna() | table["longitude"].isna()))
    if no_key.any():
        raise ValueError(f"{path}: rows need an eventID, a position (latitude + longitude), an occurrenceID, a sourceID or a verbatimScientificName:\n"
                         f"{table[no_key][KEY_COLUMNS + ['column']].to_string(index=False)}")
    return table


def where(row):
    """Event and/or position of a correction row, for messages."""
    parts = [f"event {row['eventID']}"] if pd.notna(row["eventID"]) else []
    if pd.notna(row["occurrenceID"]):
        parts.append(f"occurrence {row['occurrenceID']}")
    if pd.notna(row["sourceID"]):
        parts.append(f"sourceID {row['sourceID']}")
    if pd.notna(row["verbatimScientificName"]):
        parts.append(f"name {row['verbatimScientificName']}")
    if pd.notna(row["latitude"]):
        parts.append(f"at {row['latitude']}, {row['longitude']}")
    return " ".join(parts)


def apply_record_corrections(data, path=MANUAL_PATH, log_path=LOG_PATH, step="merge"):
    """Apply the 'apply' rows of one step of the corrections file to data (changed in place and returned); write the log."""
    if step not in STEPS:
        raise ValueError(f"step must be one of {STEPS}, not {step!r}")
    table = read_corrections(path)
    table = table[table["step"].eq(step)]
    # apply / skip (empty = skip): the words of every manual file where a row is used or not (user, 2026-12-22; keep was
    # also written for skip before)
    words = table["decision"].astype("string").str.strip().str.lower()
    bad = sorted(set(words.dropna()) - {"apply", "skip"})
    if bad:
        raise ValueError(f"{path}: decision holds {bad}; use apply or skip (or leave it empty = skip)")
    skipped = table[table["decision"].ne("apply").fillna(True)]
    if len(skipped):
        print(f"{len(skipped)} correction rows with decision skip or empty (not used):")
        print(skipped[KEY_COLUMNS + ["column", "decision"]].to_string(index=False))
    rows = table[table["decision"].eq("apply").fillna(False)]
    duplicated = rows.duplicated(MATCH_COLUMNS + ["column"], keep=False)
    if duplicated.any():
        raise ValueError(f"{path}: more than one 'apply' row for the same record and column:\n"
                         f"{rows[duplicated][KEY_COLUMNS + ['column']].to_string(index=False)}")
    for column in ["flagged", "flaggedComment"]:
        if column not in data.columns:
            raise ValueError(f"data has no column {column}")
    data["flagged"] = data["flagged"].astype("boolean")
    data["flaggedComment"] = data["flaggedComment"].astype("string")
    keys = {c: data[c].astype("string").str.strip() for c in KEY_COLUMNS}
    log = []
    for _, row in rows.iterrows():
        column = row["column"]
        if column not in data.columns:
            raise ValueError(f"correction for unknown column {column!r}: {dict(row[KEY_COLUMNS])}")
        match = pd.Series(True, index=data.index)
        for key in KEY_COLUMNS:
            if key == "eventID" and pd.isna(row[key]):
                continue
            match &= keys[key].eq(row[key]).fillna(False)
        if pd.notna(row["occurrenceID"]):
            match &= data["occurrenceID"].astype("string").str.strip().eq(row["occurrenceID"]).fillna(False)
        if pd.notna(row["sourceID"]):
            match &= data["sourceID"].astype("string").str.strip().eq(row["sourceID"]).fillna(False)
        if pd.notna(row["verbatimScientificName"]):
            match &= data["verbatimScientificName"].astype("string").str.strip().eq(row["verbatimScientificName"]).fillna(False)
        key_match = match
        if pd.notna(row["latitude"]):
            match = key_match & _near(data, row["latitude"], row["longitude"])
            if not match.any() and column in POSITION_COLUMNS:
                # a position correction already applied: the records are now at the new position; only those that
                # carry this correction's comment (records that were already there are not this row's)
                moved = {"latitude": row["latitude"], "longitude": row["longitude"]}
                moved[POSITION_COLUMNS[column]] = float(row["new_value"])
                match = (key_match & _near(data, moved["latitude"], moved["longitude"])
                         & data["flaggedComment"].astype("string").str.contains(correction_comment(row), regex=False)
                         .fillna(False))
            elif column in POSITION_COLUMNS:
                match &= _same(data[column], row["old_value"]) | _same(data[column], row["new_value"])
            if not match.any():
                # another row of the file has moved these records (e.g. footprintWKT corrected together with the
                # longitude): the records this row already corrected carry its comment
                match = (key_match & data["flaggedComment"].astype("string")
                         .str.contains(correction_comment(row), regex=False).fillna(False))
        if not match.any():
            raise ValueError(f"correction matches no record: {dict(row[MATCH_COLUMNS])}, {column}")
        comment = correction_comment(row)
        has_old = match & _same(data[column], row["old_value"])
        if _moves(row):
            has_new = match & data[column].isna() & _same(data["individualCount"], row["old_value"])
            filled = has_old & data["individualCount"].notna()
            if filled.any():
                raise ValueError(f"{int(filled.sum())} records of {dict(row[MATCH_COLUMNS])} already have an individualCount: "
                                 f"the density cannot be moved there. Check the correction row.")
        else:
            has_new = match & (data[column].isna() if _empties(row) else _same(data[column], row["new_value"]))
        done = has_new & data["flaggedComment"].fillna("").str.contains(comment, regex=False)
        right = has_new & ~done
        other = match & ~has_old & ~has_new
        if other.any():
            raise ValueError(f"{int(other.sum())} records of {dict(row[MATCH_COLUMNS])} hold neither old_value "
                             f"{row['old_value']!r} nor new_value in {column}: "
                             f"{data.loc[other, column].unique()[:5].tolist()}. Check the correction row.")
        if done.any():
            print(f"already applied ({int(done.sum())} records): {row['datasetKey']} {where(row)} {column}")
        if right.any():
            print(f"already right before this correction, left as they are ({int(right.sum())} records): "
                  f"{row['datasetKey']} {where(row)} {column} = {row['new_value']}")
        if not has_old.any():
            continue
        empties = _empties(row) or _moves(row)
        new_value = pd.NA if empties else row["new_value"]
        if pd.api.types.is_numeric_dtype(data[column]):
            new_value = np.nan if empties else float(new_value)
        log.append(data.loc[has_old, ["sourceDatabase", "datasetKey", "eventID"]
                            + (["sourceID"] if "sourceID" in data.columns else [])]
                   .assign(column=column, old=str(row["old_value"]), new="" if _empties(row) else str(row["new_value"]),
                           reason=row["reason"], source=row["source"]))
        data.loc[has_old, column] = new_value
        if _moves(row):
            data.loc[has_old, "individualCount"] = float(row["old_value"])
        if column == "density" and empties and "densityUnit" in data.columns:
            data.loc[has_old, "densityUnit"] = pd.NA
        old_comment = data.loc[has_old, "flaggedComment"].str.strip().replace("", pd.NA)
        data.loc[has_old, "flaggedComment"] = (old_comment + "; " + comment).fillna(comment)
        data.loc[has_old, "flagged"] = True
        print(f"corrected {int(has_old.sum())} records: {row['datasetKey']} {where(row)} {column} "
              f"{row['old_value']} -> {'(empty)' if _empties(row) else row['new_value']}")
    log = pd.concat(log, ignore_index=True) if log else pd.DataFrame(
        columns=KEY_COLUMNS + ["sourceID", "column", "old", "new", "reason", "source"])
    if log_path is not None and len(log):
        log_path = Path(log_path)
        if log_path.exists():   # keep earlier runs' rows (a rerun on corrected data logs nothing new)
            log = pd.concat([pd.read_csv(log_path, dtype=str), log.astype(str)], ignore_index=True).drop_duplicates()
        log.to_csv(log_path, index=False)
        print(f"log: {log_path} ({len(log)} rows)")
    return data
