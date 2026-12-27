"""Review of GBIF records whose country does not fit their position (since 2026-12-23, user decision; SOURCE_ERRORS OG-23).

GBIF sets the issue COUNTRY_COORDINATE_MISMATCH when a record's countryCode differs from the country at its coordinates. Where
the countryCode lies outside the Arctic and the North Atlantic (REGION), the record is mostly a museum specimen from elsewhere
whose coordinates are wrong (latitude and longitude swapped, a digit lost), e.g. Japanese crabs at 67 N 2.3 E (NMNH, "Honshu
Island, Oboro Saki"). A few are real Arctic records with only the country wrong (Commander Islands as AS, Aleutians as JP).
So there is no automatic rule: the curator decides per record in Spatial_checks/country_mismatch_manual.xlsx (sheet `records`, one
row per GBIF record, keyed by gbifID; the user owns the file):
  remove   the record is removed, and with it its OBIS copies (same occurrenceID at the same position; OBIS has no such issue,
           and the deduplication would otherwise keep the copy)
  keep     the record stays
Not listed: countryCode ZZ (high seas), empty, or in REGION (there GBIF's issue is mostly a question of the coastline).
Not caught: wrong coordinates with an empty or regional countryCode, and records that are only in OBIS.

Used in Spatial_checks/spatial_checks.ipynb (step 19; until 2026-12-27 at the end of step 13). It runs after the filters, so that records
that are removed anyway (fish, freshwater taxa, plankton gear) need no decision, and before the duplicates are removed (OBIS copies). review() adds new records to the file itself (suggestion empty; Claude fills it when asked) and keeps
every decision; the step stops while a record that is in the data has no decision. A decided record whose position changed in
the source gets its decision cleared (note says why) and is decided again. Removed records: Spatial_checks/logs/country_mismatch_removed.csv.

Run from the repo root to build or refresh the file from the step's input:  python Spatial_checks/country_mismatch.py
"""
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MANUAL_PATH = ROOT / "Spatial_checks" / "country_mismatch_manual.xlsx"
LOG_PATH = ROOT / "Spatial_checks" / "logs" / "country_mismatch_removed.csv"
GBIF_PATH = ROOT / "GBIF" / "merged_GBIF.parquet"            # countryCode, stateProvince, locality of every GBIF record
DATASETS_PATH = ROOT / "Datasets" / "datasets_GBIF_OBIS.xlsx"  # dataset titles
INPUT_PATH = ROOT / "Filters" / "merged_all_no_absences.parquet"   # the step's input
STEP = 19
ISSUE = "COUNTRY_COORDINATE_MISMATCH"
# countries with waters in or next to the study area (Arctic, North Atlantic, Bering Sea) and their North Atlantic neighbours;
# a record of one of these with GBIF's issue is not listed. ZZ = high seas.
REGION = {"ZZ", "CA", "US", "GL", "DK", "FO", "IS", "NO", "SJ", "RU", "FI", "SE", "GB", "IE", "DE", "NL", "BE", "FR",
          "EE", "LV", "LT", "PL"}
POSITION_TOLERANCE = 0.005   # degrees, as in Corrections/record_removals.py
DECISIONS = {"remove", "keep"}
KEPT_COLUMNS = ["decision", "note", "suggestion", "added"]
COLUMNS = ["gbifID", "decision", "note", "suggestion", "datasetTitle", "scientificName", "latitude", "longitude",
           "swappedPosition", "countryCode", "stateProvince", "locality", "obisCopies", "inData", "datasetKey",
           "occurrenceID", "added"]
README = pd.DataFrame({"column": COLUMNS, "meaning": [
    "GBIF's record id (https://www.gbif.org/occurrence/<gbifID>). One row per record.",
    "Yours: remove (the coordinates are wrong: the record and its OBIS copies are removed) or keep (the position is right, "
    "only the country is wrong). Step 19 (Spatial_checks/spatial_checks.ipynb) stops while a record that is in the data has no decision.",
    "Yours: why. The step adds a note when the source changed the position of a decided record (decision cleared).",
    "Claude's suggestion with the evidence (remove / keep / check). Not a decision. Empty for records added by the pipeline.",
    "Dataset title (Datasets/datasets_GBIF_OBIS.xlsx).",
    "The publisher's name (verbatimScientificName).",
    "Position in the data (decimalLatitudeStart). A decision applies only while the record is at this position.",
    "Position in the data (decimalLongitudeStart).",
    "Latitude and longitude swapped, to compare with the locality (a common error).",
    "The publisher's country (ISO code); GBIF found another country, or the sea, at the position.",
    "The publisher's stateProvince.",
    "The publisher's locality (else verbatimLocality).",
    "OBIS records with the same occurrenceID at the same position: removed together with the GBIF record.",
    "yes = in the data at the last run of step 19; no = not there now (removed by another rule, corrected or gone; row kept).",
    "GBIF datasetKey.",
    "The publisher's occurrenceID.",
    "Date the row was added.",
]})


def _text(series):
    return series.astype("string").str.strip().replace("", pd.NA)


def candidates(data, gbif_path=GBIF_PATH, datasets_path=DATASETS_PATH):
    """GBIF records of data with GBIF's issue and a countryCode outside REGION, with the evidence columns."""
    is_gbif = _text(data["sourceDatabase"]).eq("GBIF").fillna(False)
    flagged = data["issue"].astype("string").str.contains(ISSUE, regex=False, na=False)
    hit = data.loc[is_gbif & flagged, ["sourceID", "occurrenceID", "datasetKey", "verbatimScientificName",
                                       "decimalLatitudeStart", "decimalLongitudeStart"]].copy()
    hit["gbifID"] = _text(hit["sourceID"])
    gbif = pd.read_parquet(gbif_path, columns=["gbifID", "countryCode", "stateProvince", "locality", "verbatimLocality"])
    gbif["gbifID"] = gbif["gbifID"].astype("string")
    gbif = gbif[gbif["gbifID"].isin(hit["gbifID"])].drop_duplicates("gbifID")
    hit = hit.merge(gbif, on="gbifID", how="left")
    country = _text(hit["countryCode"]).str.upper()
    hit = hit[country.notna() & ~country.isin(REGION)].copy()
    titles = pd.read_excel(datasets_path, usecols=["datasetKey", "title"], dtype={"datasetKey": "string"})
    titles = titles.drop_duplicates("datasetKey").set_index("datasetKey")["title"]

    # OBIS copies: same occurrenceID, same position
    is_obis = _text(data["sourceDatabase"]).eq("OBIS").fillna(False)
    obis = data.loc[is_obis & _text(data["occurrenceID"]).isin(_text(hit["occurrenceID"]).dropna()),
                    ["occurrenceID", "decimalLatitudeStart", "decimalLongitudeStart"]]
    copies = hit[["gbifID", "occurrenceID", "decimalLatitudeStart", "decimalLongitudeStart"]].merge(
        obis, on="occurrenceID", suffixes=("", "_obis"))
    same = ((copies["decimalLatitudeStart"] - copies["decimalLatitudeStart_obis"]).abs().le(POSITION_TOLERANCE)
            & (copies["decimalLongitudeStart"] - copies["decimalLongitudeStart_obis"]).abs().le(POSITION_TOLERANCE))
    n_copies = copies[same].groupby("gbifID").size()

    lat, lon = hit["decimalLatitudeStart"].astype("float64"), hit["decimalLongitudeStart"].astype("float64")
    return pd.DataFrame({
        "gbifID": hit["gbifID"], "datasetTitle": hit["datasetKey"].astype("string").map(titles),
        "scientificName": hit["verbatimScientificName"], "latitude": lat, "longitude": lon,
        "swappedPosition": [f"{b:.4f}, {a:.4f}" for a, b in zip(lat, lon)], "countryCode": country[hit.index],
        "stateProvince": hit["stateProvince"], "locality": _text(hit["locality"]).fillna(_text(hit["verbatimLocality"])),
        "obisCopies": hit["gbifID"].map(n_copies).fillna(0).astype(int), "inData": "yes",
        "datasetKey": hit["datasetKey"], "occurrenceID": hit["occurrenceID"],
    }).reset_index(drop=True)


def read_manual(path=MANUAL_PATH):
    if not Path(path).exists():
        return pd.DataFrame(columns=COLUMNS)
    table = pd.read_excel(path, sheet_name="records", dtype={"gbifID": "string"})
    missing = [c for c in COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{Path(path).name}: sheet 'records' lacks columns {missing}")
    table = table.dropna(how="all").reset_index(drop=True)
    for column in ["note", "suggestion", "added", "datasetTitle", "scientificName", "swappedPosition", "countryCode",
                   "stateProvince", "locality", "inData", "datasetKey", "occurrenceID"]:
        table[column] = table[column].astype("string").astype(object)   # an empty column is read as numbers
    table["gbifID"] = _text(table["gbifID"])
    table["decision"] = _text(table["decision"]).str.lower()
    bad = table["decision"].notna() & ~table["decision"].isin(DECISIONS)
    if bad.any():
        raise ValueError(f"{Path(path).name}: decision must be remove, keep or empty:\n"
                         f"{table.loc[bad, ['gbifID', 'scientificName', 'decision']].to_string(index=False)}")
    if table["gbifID"].duplicated().any():
        raise ValueError(f"{Path(path).name}: records listed twice: {table.loc[table['gbifID'].duplicated(), 'gbifID'].tolist()}")
    return table


def review(data, path=MANUAL_PATH, gbif_path=GBIF_PATH):
    """Add new records to the manual file, refresh the evidence, keep the decisions; returns the table of the file."""
    new = candidates(data, gbif_path)
    old = read_manual(path)
    today = date.today().isoformat()
    table = new.merge(old[["gbifID", *KEPT_COLUMNS, "latitude", "longitude"]].rename(
        columns={"latitude": "old_lat", "longitude": "old_lon"}), on="gbifID", how="left")
    moved = (table["decision"].notna()
             & ~((table["latitude"] - table["old_lat"]).abs().le(POSITION_TOLERANCE)
                 & (table["longitude"] - table["old_lon"]).abs().le(POSITION_TOLERANCE)))
    for i in table.index[moved]:
        text = (f"{today}: the source moved the record from {table.at[i, 'old_lat']}, {table.at[i, 'old_lon']}; "
                f"decision '{table.at[i, 'decision']}' cleared")
        note = table.at[i, "note"]
        table.at[i, "note"] = text if pd.isna(note) else f"{note}; {text}"
        table.at[i, "decision"] = pd.NA
    if moved.any():
        print(f"{int(moved.sum())} decided records have another position now: decision cleared")
    table["added"] = table["added"].fillna(today)
    table = table.drop(columns=["old_lat", "old_lon"])
    gone = old[~old["gbifID"].isin(table["gbifID"])].copy()
    gone["inData"] = "no"   # removed by another rule, corrected by the publisher, or gone: row and decision kept
    table = pd.concat([table, gone[COLUMNS]], ignore_index=True)[COLUMNS]
    table = table.sort_values(["inData", "datasetTitle", "latitude", "gbifID"], ascending=[False, True, True, True])
    try:
        with pd.ExcelWriter(path) as writer:
            table.to_excel(writer, sheet_name="records", index=False)
            README.to_excel(writer, sheet_name="readme", index=False)
    except PermissionError as error:
        raise RuntimeError(f"{Path(path).name} could not be written: it is open in Excel. Close it and run the step again.") from error
    added = len(set(new["gbifID"]) - set(old["gbifID"]))
    print(f"{Path(path).name}: {len(table)} records ({int(table['inData'].eq('yes').sum())} in the data, {added} new); "
          f"in the data without decision: {int((table['inData'].eq('yes') & table['decision'].isna()).sum())}")
    return table


def apply(data, table, log_path=LOG_PATH):
    """data without the records decided remove (and their OBIS copies); new index. Writes the log."""
    rows = table[table["decision"].eq("remove") & table["inData"].eq("yes")]
    source, database = _text(data["sourceID"]), _text(data["sourceDatabase"])
    lat, lon = data["decimalLatitudeStart"].astype("float64"), data["decimalLongitudeStart"].astype("float64")
    target = database.eq("GBIF").fillna(False) & source.isin(rows["gbifID"]).fillna(False)
    position = rows.set_index("gbifID")[["latitude", "longitude"]]
    at = (lat[target] - source[target].map(position["latitude"])).abs().le(POSITION_TOLERANCE) & \
         (lon[target] - source[target].map(position["longitude"])).abs().le(POSITION_TOLERANCE)
    remove = pd.Series(False, index=data.index)
    remove[at[at].index] = True
    removed_gbif = data.loc[remove, ["occurrenceID", "decimalLatitudeStart", "decimalLongitudeStart"]]
    occurrence = _text(data["occurrenceID"])
    for _, r in removed_gbif.dropna(subset=["occurrenceID"]).iterrows():
        remove |= (database.eq("OBIS") & occurrence.eq(str(r["occurrenceID"]).strip())
                   & (lat - r["decimalLatitudeStart"]).abs().le(POSITION_TOLERANCE)
                   & (lon - r["decimalLongitudeStart"]).abs().le(POSITION_TOLERANCE)).fillna(False)
    log = data.loc[remove, ["sourceDatabase", "sourceID", "datasetKey", "occurrenceID", "verbatimScientificName",
                            "decimalLatitudeStart", "decimalLongitudeStart"]]
    if log_path is not None:
        Path(log_path).parent.mkdir(exist_ok=True)
        log.to_csv(log_path, index=False)
    print(f"Wrong coordinates (country does not fit the position; {Path(MANUAL_PATH).name}): removed "
          f"{int((remove & database.eq('GBIF')).sum())} GBIF records and {int((remove & database.eq('OBIS')).sum())} OBIS copies")
    return data.loc[~remove].reset_index(drop=True)


def undecided(table, path=MANUAL_PATH):
    """What to do when records in the data have no decision, as text for the step's stop message; empty when all are decided."""
    n = int((table["inData"].eq("yes") & table["decision"].isna()).sum())
    if not n:
        return ""
    sys.path.insert(0, str(ROOT))
    from review_stop import message
    shown = Path(path).resolve()
    shown = shown.relative_to(ROOT).as_posix() if shown.is_relative_to(ROOT) else shown.as_posix()
    return message(f"{n} GBIF records whose country does not fit their position have no decision.", shown,
                   "Type remove (wrong coordinates) or keep (right position, wrong country) in column decision of sheet records; "
                   "the suggestion column has Claude's view where filled.", STEP)


if __name__ == "__main__":
    review(pd.read_parquet(INPUT_PATH))
