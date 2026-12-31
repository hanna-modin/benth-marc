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

One error in all positions of a dataset (since 2026-12-30, SOURCE_ERRORS OG-95): sheet `position_rules`, one row per dataset, used by
apply_position_rules() at the end of All_data/merge_all.ipynb, after the single rows. Column `rule`:
- `tenths read as seconds`: 53 deg 49.1' became 53 deg 49'01". Every position of the dataset must then have 0 to 9 whole seconds; the right one is
  degrees + (minutes + seconds / 10) / 60. The step stops when a position has other seconds: the publisher has changed the positions.
- `station of reference`: the same samples with rounded positions, which the formula cannot correct. An event gets the position of the
  station in the dataset of column `reference` (source|datasetKey, which needs a row of its own) with the same date and the same depth
  and position within the rounding, if that station's position was wrong. Events without exactly one such station stay as they are, with a warning.
- `minutes read as decimals` (since 2026-12-31, SOURCE_ERRORS CB-25): 78 deg 41' became 78.41. Every position of the dataset must then have two decimals, none
  above .59; the right one is degrees + decimals * 100 / 60. The step stops when a position has others: the source has changed the positions. A stop position
  equal to the start is corrected with it.
A record whose position a row of sheet `corrections` has corrected is left alone. Flags and log are the same as for the single rows.
"""
import sys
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
TENTHS, STATION, MINUTES = "tenths read as seconds", "station of reference", "minutes read as decimals"      # the rules of sheet position_rules
ROUNDED_DEGREES, ROUNDED_DEPTH_M = 0.0051, 0.5      # station of reference: positions with 2 decimals, depths in whole metres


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
    _write_log(log, log_path)
    return data


def _write_log(log, log_path):
    log = pd.concat(log, ignore_index=True) if log else pd.DataFrame(
        columns=KEY_COLUMNS + ["sourceID", "column", "old", "new", "reason", "source"])
    if log_path is not None and len(log):
        log_path = Path(log_path)
        if log_path.exists():   # keep earlier runs' rows (a rerun on corrected data logs nothing new)
            log = pd.concat([pd.read_csv(log_path, dtype=str), log.astype(str)], ignore_index=True).drop_duplicates()
        log.to_csv(log_path, index=False)
        print(f"log: {log_path} ({len(log)} rows)")


def _seconds(degrees):
    """(whole seconds 0-59, distance to whole seconds) of decimal degrees"""
    total = np.abs(np.asarray(degrees, dtype="float64")) * 3600
    whole = np.round(total)
    return whole % 60, np.abs(total - whole)


def _tenths(degrees):
    """The position when the seconds are the tenths of a minute, 5 decimals."""
    degrees = np.asarray(degrees, dtype="float64")
    total = np.round(np.abs(degrees) * 3600)
    minutes = (total % 3600) // 60 + (total % 60) / 10
    return np.round(np.sign(degrees) * (total // 3600 + minutes / 60), 5)


def _hundredths(degrees):
    """(the two decimals as a whole number 0-99, distance to a whole number) of decimal degrees"""
    total = np.abs(np.asarray(degrees, dtype="float64")) * 100
    whole = np.round(total)
    return whole % 100, np.abs(total - whole)


def _minutes(degrees):
    """The position when the two decimals are the minutes, 5 decimals."""
    degrees = np.asarray(degrees, dtype="float64")
    total = np.round(np.abs(degrees) * 100)
    return np.round(np.sign(degrees) * (total // 100 + (total % 100) / 60), 5)


def read_position_rules(path=MANUAL_PATH):
    with pd.ExcelFile(path) as book:
        if "position_rules" not in book.sheet_names:
            return pd.DataFrame(columns=["sourceDatabase", "datasetKey", "rule", "reference", "decision", "reason", "source"])
        table = book.parse("position_rules", dtype=object)
    for column in ["sourceDatabase", "datasetKey", "rule", "reference", "decision", "reason", "source"]:
        if column not in table.columns:
            raise ValueError(f"{path}: sheet 'position_rules' lacks column {column}")
        table[column] = table[column].map(_text)
    table = table.dropna(subset=["datasetKey"])
    table["decision"] = table["decision"].str.lower()
    bad = sorted(set(table["decision"].dropna()) - {"apply", "skip"})
    if bad:
        raise ValueError(f"{path}: sheet position_rules, decision holds {bad}; use apply or skip (or leave it empty = skip)")
    table = table[table["decision"].eq("apply").fillna(False)]
    if table["rule"].isna().any() or set(table["rule"]) - {TENTHS, STATION, MINUTES}:
        raise ValueError(f"{path}: sheet position_rules, rule must be '{TENTHS}', '{STATION}' or '{MINUTES}'")
    if table.duplicated(["sourceDatabase", "datasetKey"]).any():
        raise ValueError(f"{path}: sheet position_rules has more than one 'apply' row for a dataset")
    keys = set(table.loc[table["rule"].eq(TENTHS), "sourceDatabase"] + "|" + table.loc[table["rule"].eq(TENTHS), "datasetKey"])
    lost = [r for r in table.loc[table["rule"].eq(STATION), "reference"] if pd.isna(r) or r not in keys]
    if lost:
        raise ValueError(f"{path}: sheet position_rules, reference {lost} has no 'apply' row with the rule '{TENTHS}'")
    return table


def apply_position_rules(data, path=MANUAL_PATH, log_path=LOG_PATH):
    """Correct one error in all positions of a dataset (sheet position_rules); after apply_record_corrections(step="merge").
    data is changed in place and returned."""
    rules = read_position_rules(path)
    if rules.empty:
        return data
    if not data.index.is_unique:
        raise ValueError("data needs a unique index (reset_index)")
    start, stop = ["decimalLatitudeStart", "decimalLongitudeStart"], ["decimalLatitudeStop", "decimalLongitudeStop"]
    data["flagged"] = data["flagged"].astype("boolean")
    data["flaggedComment"] = data["flaggedComment"].astype("string")
    copy = data["sourceDatabase"].astype("string").str.strip() + "|" + data["datasetKey"].astype("string").str.strip()
    log, stations = [], {}

    def of(name):
        rows = data.loc[copy.eq(name).fillna(False)]
        if rows.empty:
            raise ValueError(f"{path}: sheet position_rules, {name} has no records")
        # corrected by a row of sheet corrections, or by this rule in an earlier run
        done = rows["flaggedComment"].str.contains(r"decimal(?:Latitude|Longitude)Start corrected from", regex=True).fillna(False)
        return rows[~done], int(done.sum())

    def correct(index, columns, new, rule):
        """new: values for index x columns; writes values, flags and log where they differ"""
        for column, values in zip(columns, new):
            values = pd.Series(values, index=index)
            old = data.loc[index, column].astype("float64")
            change = (old - values).abs().gt(NUMERIC_TOLERANCE)
            if not change.any():
                continue
            old, values = old[change], values[change]
            comment = pd.Series([correction_comment({"column": column, "old_value": round(float(a), 6), "new_value": float(b),
                                                     "source": rule["source"]}) for a, b in zip(old, values)], index=old.index, dtype="string")
            before = data.loc[old.index, "flaggedComment"].str.strip().replace("", pd.NA)
            log.append(data.loc[old.index, KEY_COLUMNS + (["sourceID"] if "sourceID" in data.columns else [])]
                       .assign(column=column, old=old.round(6).astype(str), new=values.astype(str), reason=rule["reason"], source=rule["source"]))
            data.loc[old.index, column] = values
            data.loc[old.index, "flaggedComment"] = (before + "; " + comment).fillna(comment)
            data.loc[old.index, "flagged"] = True

    for _, rule in rules[rules["rule"].eq(TENTHS)].iterrows():
        name = f"{rule['sourceDatabase']}|{rule['datasetKey']}"
        rows, done = of(name)
        rows = rows.dropna(subset=start)
        checks = [_seconds(rows[c]) for c in start]
        other = np.any([(s > 9) | (off > 0.1) for s, off in checks], axis=0)
        if other.any():
            raise ValueError(f"{name}: {int(other.sum())} records have positions with other than 0 to 9 whole seconds, e.g. "
                             f"{rows.loc[other, start].drop_duplicates().head(3).to_numpy().tolist()}. The publisher has changed the positions: "
                             f"compare them with the report, and set the rows of the dataset in sheet position_rules of {Path(path).as_posix()} "
                             f"to skip if they are right now.")
        right = [_tenths(rows[c]) for c in start]
        wrong = np.any([s > 0 for s, _ in checks], axis=0)
        stations[name] = pd.DataFrame({"date": rows["verbatimDate"].astype("string").str[:10], "depth": rows["minimumDepthInMeters"].astype("float64"),
                                       "lat": rows[start[0]].astype("float64"), "lon": rows[start[1]].astype("float64"),
                                       "new_lat": right[0], "new_lon": right[1], "wrong": wrong}).drop_duplicates()
        correct(rows.index[wrong], start, [r[wrong] for r in right], rule)
        print(f"{name}: {int(wrong.sum())} records corrected ({TENTHS}), {int((~wrong).sum())} at whole minutes, {done} corrected before")

    for _, rule in rules[rules["rule"].eq(MINUTES)].iterrows():
        name = f"{rule['sourceDatabase']}|{rule['datasetKey']}"
        rows, done = of(name)
        rows = rows.dropna(subset=start)
        checks = [_hundredths(rows[c]) for c in start]
        other = np.any([(m > 59) | (off > 1e-6) for m, off in checks], axis=0)
        if other.any():
            raise ValueError(f"{name}: {int(other.sum())} records have positions that cannot be degrees and minutes (more than two decimals, or above .59), e.g. "
                             f"{rows.loc[other, start].drop_duplicates().head(3).to_numpy().tolist()}. The source has changed the positions: set the row of the "
                             f"dataset in sheet position_rules of {Path(path).as_posix()} to skip if they are right now.")
        right = [_minutes(rows[c]) for c in start]
        wrong = np.any([m > 0 for m, _ in checks], axis=0)
        same = np.all([rows[a].astype("float64").eq(rows[b].astype("float64")) for a, b in zip(start, stop)], axis=0)
        correct(rows.index[wrong], start, [r[wrong] for r in right], rule)
        correct(rows.index[wrong & same], stop, [r[wrong & same] for r in right], rule)
        if rows.loc[wrong & ~same, stop].notna().any(axis=None):
            print(f"{name}: {int((wrong & ~same).sum())} records have a stop position of their own, not corrected")
        print(f"{name}: {int(wrong.sum())} records corrected ({MINUTES}), {int((~wrong).sum())} at whole degrees, {done} corrected before")

    for _, rule in rules[rules["rule"].eq(STATION)].iterrows():
        name = f"{rule['sourceDatabase']}|{rule['datasetKey']}"
        rows, done = of(name)
        if rows.empty:
            print(f"{name}: all {done} records corrected before")
            continue
        events = pd.DataFrame({"eventID": rows["eventID"].astype("string"), "date": rows["verbatimDate"].astype("string").str[:10],
                               "depth": rows["minimumDepthInMeters"].astype("float64"), "lat": rows[start[0]].astype("float64"),
                               "lon": rows[start[1]].astype("float64")})
        key = list(events.columns)
        near = events.drop_duplicates().merge(stations[rule["reference"]], on="date", suffixes=("", "_ref"))
        near = near[(near["lat"] - near["lat_ref"]).abs().le(ROUNDED_DEGREES) & (near["lon"] - near["lon_ref"]).abs().le(ROUNDED_DEGREES)
                    & ((near["depth"] - near["depth_ref"]).abs().le(ROUNDED_DEPTH_M + 1e-9) | (near["depth"].isna() & near["depth_ref"].isna()))]
        near = near.drop_duplicates(key + ["new_lat", "new_lon"])
        near = near[~near.duplicated(key, keep=False)]
        found = events.merge(near[key + ["new_lat", "new_lon", "wrong"]], on=key, how="left").set_axis(rows.index)
        open_ = found["wrong"].isna()
        take = found[found["wrong"].eq(True)]
        same = {a: data.loc[take.index, a].astype("float64").eq(data.loc[take.index, b].astype("float64")) for a, b in zip(start, stop)}
        both = same[start[0]] & same[start[1]]       # a stop position equal to the start is the same position
        right = ((take["new_lat"] - data.loc[take.index, start[0]]).abs().le(NUMERIC_TOLERANCE)
                 & (take["new_lon"] - data.loc[take.index, start[1]]).abs().le(NUMERIC_TOLERANCE))     # by the rounding
        correct(take.index, start, [take["new_lat"].to_numpy(), take["new_lon"].to_numpy()], rule)
        correct(take.index[both], stop, [take.loc[both, "new_lat"].to_numpy(), take.loc[both, "new_lon"].to_numpy()], rule)
        if (~both).any() and data.loc[take.index[~both], stop].notna().any(axis=None):
            print(f"{name}: {int((~both).sum())} records have a stop position of their own, not corrected")
        print(f"{name}: {int((~right).sum())} records of {events.loc[take.index[~right], 'eventID'].nunique()} events corrected ({STATION}), "
              f"{int(found['wrong'].eq(False).sum() + right.sum())} already at the right position, {done} corrected before")
        if open_.any():
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from review_stop import warn
            left = events[open_.to_numpy()].drop_duplicates()
            warn(f"{len(left)} events of {name} ({int(open_.sum())} records) have not exactly one station in {rule['reference']}: their positions are "
                 f"not corrected.", Path(path).as_posix(), "Correct them with rows of their own in sheet corrections, if their position is wrong.", 9,
                 left.head(10).to_string(index=False))
    _write_log(log, log_path)
    return data
