"""Review of records whose country does not fit their position (GBIF since 2026-12-23, OBIS since 2027-01-02, user decisions;
SOURCE_ERRORS OG-23, OG-114).

GBIF sets the issue COUNTRY_COORDINATE_MISMATCH when a record's countryCode differs from the country at its coordinates. Where
the countryCode lies outside the Arctic and the North Atlantic (REGION), the record is mostly a museum specimen from elsewhere
whose coordinates are wrong (latitude and longitude swapped, a digit lost), e.g. Japanese crabs at 67 N 2.3 E (NMNH, "Honshu
Island, Oboro Saki"). A few are real Arctic records with only the country wrong (Commander Islands as AS, Aleutians as JP).
So there is no automatic rule: the curator decides per record in Spatial_checks/country_mismatch_manual.xlsx (sheet `records`, one
row per record, keyed by gbifID or obisID; the user owns the file):
  remove   the record is removed, and with a GBIF record its OBIS copies (same occurrenceID at the same position; the
           deduplication would otherwise keep the copy)
  keep     the record stays
OBIS has no such issue and gives the country as free text, for few of its records. An OBIS record is listed when its countryCode or
country lies outside REGION: no such country has waters in the study area. Names of the region are found by words (REGION_NAMES);
seas and "unknown" are not a country (NO_COUNTRY); any other text counts as a country outside, so that the curator sees it.
Not listed: countryCode ZZ (high seas), empty, or in REGION (there GBIF's issue is mostly a question of the coastline), and OBIS
copies of a listed GBIF record (they follow its decision).
Not caught: wrong coordinates of records with an empty or regional country.

Used in Spatial_checks/spatial_checks.ipynb (step 19; until 2026-12-27 at the end of step 13). It runs after the filters, so that records
that are removed anyway (fish, freshwater taxa, plankton gear) need no decision, and before the duplicates are removed (OBIS copies). review() adds new records to the file itself (suggestion empty; Claude fills it when asked) and keeps
every decision; the step stops while a record that is in the data has no decision. A decided record whose position changed in
the source gets its decision cleared (note says why) and is decided again. Removed records: Spatial_checks/logs/country_mismatch_removed.csv.

Run from the repo root to build or refresh the file from the step's input:  python Spatial_checks/country_mismatch.py
"""
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MANUAL_PATH = ROOT / "Spatial_checks" / "country_mismatch_manual.xlsx"
LOG_PATH = ROOT / "Spatial_checks" / "logs" / "country_mismatch_removed.csv"
GBIF_PATH = ROOT / "GBIF" / "merged_GBIF.parquet"            # countryCode, stateProvince, locality of every GBIF record
OBIS_PATH = ROOT / "OBIS" / "merged_OBIS.parquet"            # country, countryCode, stateProvince, locality of every OBIS record
DATASETS_PATH = ROOT / "Datasets" / "datasets_GBIF_OBIS.xlsx"  # dataset titles
INPUT_PATH = ROOT / "Filters" / "merged_all_no_absences.parquet"   # the step's input
STEP = 19
ISSUE = "COUNTRY_COORDINATE_MISMATCH"
# countries with waters in or next to the study area (Arctic, North Atlantic, Bering Sea) and their North Atlantic neighbours;
# a record of one of these with GBIF's issue is not listed. ZZ = high seas.
REGION = {"ZZ", "CA", "US", "GL", "DK", "FO", "IS", "NO", "SJ", "RU", "FI", "SE", "GB", "IE", "DE", "NL", "BE", "FR",
          "EE", "LV", "LT", "PL"}
# the same countries in the free text of OBIS ("USSR", "N Svalbard", "Canada/Greenland"), and territories elsewhere that carry one of these names
REGION_NAMES = re.compile(r"\b(CAN|CANADA|UNITED STATES|USA|ALASKA|GREENLAND|KALAALLIT NUNAAT|DENMARK|FAROES?|FAEROES?|ICELAND|NORWAY|NOR|NORGE|NORUEGA|"
                          r"SVALBARD|SPITSBERGEN|JAN MAYEN|RUS|RUSSIA|RUSSIAN|USSR|SOVIET|FINLAND|SWEDEN|UNITED KINGDOM|UK|GREAT BRITAIN|ENGLAND|SCOTLAND|"
                          r"WALES|IRELAND|GERMANY|NETHERLANDS|BELGIUM|FRANCE|ESTONIA|LATVIA|LITHUANIA|POLAND)\b")
ELSEWHERE = re.compile(r"\b(VIRGIN|MINOR|SAMOA|ANTILLES|POLYNESIA|GUIANA|CARIBBEAN|BRITISH INDIAN|SOUTH WALES)\b")
NO_COUNTRY = re.compile(r"\b(SEA|SEAS|OCEAN|STRAIT|BAY|BASIN|MER|WATERS|UNKNOWN|UNSPECIFIED|NOT|NONE|NA|N/A)\b")
POSITION_TOLERANCE = 0.005   # degrees, as in Corrections/record_removals.py
DECISIONS = {"remove", "keep"}
KEPT_COLUMNS = ["decision", "note", "suggestion", "added"]
COLUMNS = ["gbifID", "obisID", "decision", "note", "suggestion", "datasetTitle", "scientificName", "latitude", "longitude",
           "swappedPosition", "countryCode", "stateProvince", "locality", "obisCopies", "inData", "datasetKey",
           "occurrenceID", "added"]
README = pd.DataFrame({"column": COLUMNS, "meaning": [
    "GBIF's record id (https://www.gbif.org/occurrence/<gbifID>); empty for an OBIS record. One row per record.",
    "OBIS's record id (https://api.obis.org/v3/occurrence/<obisID>); empty for a GBIF record.",
    "Yours: remove (the coordinates are wrong: the record, and the OBIS copies of a GBIF record, are removed) or keep (the position is right, "
    "only the country is wrong). Step 19 (Spatial_checks/spatial_checks.ipynb) stops while a record that is in the data has no decision.",
    "Yours: why. The step adds a note when the source changed the position of a decided record (decision cleared).",
    "Claude's suggestion with the evidence (remove / keep / check). Not a decision. Empty for records added by the pipeline.",
    "Dataset title (Datasets/datasets_GBIF_OBIS.xlsx).",
    "The publisher's name (verbatimScientificName).",
    "Position in the data (decimalLatitudeStart). A decision applies only while the record is at this position.",
    "Position in the data (decimalLongitudeStart).",
    "Latitude and longitude swapped, to compare with the locality (a common error).",
    "The publisher's country: ISO code in GBIF, where GBIF found another country, or the sea, at the position; ISO code or free text in OBIS.",
    "The publisher's stateProvince.",
    "The publisher's locality (else verbatimLocality).",
    "OBIS records with the same occurrenceID at the same position: removed together with the GBIF record (0 for an OBIS record).",
    "yes = in the data at the last run of step 19; no = not there now (removed by another rule, corrected or gone; row kept).",
    "datasetKey of GBIF or OBIS.",
    "The publisher's occurrenceID.",
    "Date the row was added.",
]})


def _text(series):
    return series.astype("string").str.strip().replace("", pd.NA)


def outside_region(country):
    """True where a country (ISO code or free text) lies outside REGION; empty texts, seas and "unknown" are no country."""
    text = _text(country).str.upper()
    decided = {}
    for value in text.dropna().unique():
        if re.fullmatch("[A-Z]{2}", value):
            decided[value] = value not in REGION
        elif ELSEWHERE.search(value):
            decided[value] = True
        else:
            decided[value] = bool(re.search("[A-Z]", value)) and not REGION_NAMES.search(value) and not NO_COUNTRY.search(value)
    return text.map(decided).fillna(False).astype(bool)


def _key(table):
    """One key per row of the file: the gbifID, or OBIS: + obisID."""
    return _text(table["gbifID"]).fillna("OBIS:" + _text(table["obisID"]))


def _near(lat, lon, lat_other, lon_other):
    return (lat - lat_other).abs().le(POSITION_TOLERANCE) & (lon - lon_other).abs().le(POSITION_TOLERANCE)


def candidates(data, gbif_path=GBIF_PATH, obis_path=OBIS_PATH, datasets_path=DATASETS_PATH):
    """The records to decide, GBIF and OBIS, with the evidence columns."""
    titles = pd.read_excel(datasets_path, usecols=["datasetKey", "title"], dtype={"datasetKey": "string"})
    titles = titles.drop_duplicates("datasetKey").set_index("datasetKey")["title"]
    gbif = gbif_candidates(data, titles, gbif_path)
    obis = obis_candidates(data, titles, gbif, obis_path)
    return pd.concat([gbif, obis], ignore_index=True) if len(obis) else gbif


def obis_candidates(data, titles, listed, obis_path=OBIS_PATH):
    """OBIS records of data with a country outside REGION, without the copies of the GBIF records listed."""
    raw = pd.read_parquet(obis_path, columns=["id", "country", "countryCode", "stateProvince", "locality"]).astype("string")
    raw = raw[outside_region(raw["country"]) | outside_region(raw["countryCode"])].drop_duplicates("id")
    is_obis = _text(data["sourceDatabase"]).eq("OBIS").fillna(False)
    hit = data.loc[is_obis & _text(data["sourceID"]).isin(raw["id"]).fillna(False),
                   ["sourceID", "occurrenceID", "datasetKey", "verbatimScientificName", "decimalLatitudeStart", "decimalLongitudeStart"]].copy()
    hit["obisID"] = _text(hit["sourceID"])
    hit = hit.merge(raw, left_on="obisID", right_on="id", how="left")
    lat, lon = hit["decimalLatitudeStart"].astype("float64"), hit["decimalLongitudeStart"].astype("float64")
    copy = pd.Series(False, index=hit.index)
    for r in listed.dropna(subset=["occurrenceID"]).itertuples():
        copy |= _text(hit["occurrenceID"]).eq(str(r.occurrenceID).strip()).fillna(False) & _near(lat, lon, r.latitude, r.longitude)
    hit, lat, lon = hit[~copy], lat[~copy], lon[~copy]
    # a GBIF copy without GBIF's issue would stay when the OBIS record goes: not the case so far, so only reported
    gbif = data.loc[_text(data["sourceDatabase"]).eq("GBIF").fillna(False)
                    & _text(data["occurrenceID"]).isin(_text(hit["occurrenceID"]).dropna()).fillna(False), "sourceID"]
    if len(gbif):
        sys.path.insert(0, str(ROOT))
        from review_stop import warn
        warn(f"{len(gbif)} GBIF records have the occurrenceID of an OBIS record whose country does not fit its position, but not GBIF's issue: "
             + ", ".join(gbif.astype(str).head(10)), Path(MANUAL_PATH).name,
             "They are not removed with the OBIS record. Wrong ones: add them to Corrections/record_removals_manual.xlsx.", STEP)
    return pd.DataFrame({
        "gbifID": pd.Series(pd.NA, index=hit.index, dtype="string"), "obisID": hit["obisID"],
        "datasetTitle": hit["datasetKey"].astype("string").map(titles), "scientificName": hit["verbatimScientificName"],
        "latitude": lat, "longitude": lon, "swappedPosition": [f"{b:.4f}, {a:.4f}" for a, b in zip(lat, lon)],
        "countryCode": _text(hit["countryCode"]).fillna(_text(hit["country"])), "stateProvince": hit["stateProvince"],
        "locality": _text(hit["locality"]), "obisCopies": 0, "inData": "yes", "datasetKey": hit["datasetKey"],
        "occurrenceID": hit["occurrenceID"],
    }).reset_index(drop=True)


def gbif_candidates(data, titles, gbif_path=GBIF_PATH):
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
        "gbifID": hit["gbifID"], "obisID": pd.Series(pd.NA, index=hit.index, dtype="string"), "datasetTitle": hit["datasetKey"].astype("string").map(titles),
        "scientificName": hit["verbatimScientificName"], "latitude": lat, "longitude": lon,
        "swappedPosition": [f"{b:.4f}, {a:.4f}" for a, b in zip(lat, lon)], "countryCode": country[hit.index],
        "stateProvince": hit["stateProvince"], "locality": _text(hit["locality"]).fillna(_text(hit["verbatimLocality"])),
        "obisCopies": hit["gbifID"].map(n_copies).fillna(0).astype(int), "inData": "yes",
        "datasetKey": hit["datasetKey"], "occurrenceID": hit["occurrenceID"],
    }).reset_index(drop=True)


def read_manual(path=MANUAL_PATH):
    if not Path(path).exists():
        return pd.DataFrame(columns=COLUMNS)
    table = pd.read_excel(path, sheet_name="records", dtype={"gbifID": "string", "obisID": "string"})
    if "obisID" not in table:   # file from before 2027-01-02: GBIF records only
        table["obisID"] = pd.Series(pd.NA, index=table.index, dtype="string")
    missing = [c for c in COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{Path(path).name}: sheet 'records' lacks columns {missing}")
    table = table.dropna(how="all").reset_index(drop=True)
    for column in ["note", "suggestion", "added", "datasetTitle", "scientificName", "swappedPosition", "countryCode",
                   "stateProvince", "locality", "inData", "datasetKey", "occurrenceID"]:
        table[column] = table[column].astype("string").astype(object)   # an empty column is read as numbers
    table["gbifID"], table["obisID"] = _text(table["gbifID"]), _text(table["obisID"])
    if table["gbifID"].notna().eq(table["obisID"].notna()).any():
        raise ValueError(f"{Path(path).name}: every row needs a gbifID or an obisID, not both")
    table["decision"] = _text(table["decision"]).str.lower()
    bad = table["decision"].notna() & ~table["decision"].isin(DECISIONS)
    if bad.any():
        raise ValueError(f"{Path(path).name}: decision must be remove, keep or empty:\n"
                         f"{table.loc[bad, ['gbifID', 'obisID', 'scientificName', 'decision']].to_string(index=False)}")
    key = _key(table)
    if key.duplicated().any():
        raise ValueError(f"{Path(path).name}: records listed twice: {key[key.duplicated()].tolist()}")
    return table


def review(data, path=MANUAL_PATH, gbif_path=GBIF_PATH, obis_path=OBIS_PATH):
    """Add new records to the manual file, refresh the evidence, keep the decisions; returns the table of the file."""
    new = candidates(data, gbif_path, obis_path)
    old = read_manual(path)
    new["key"], old["key"] = _key(new), _key(old)
    today = date.today().isoformat()
    # OBIS gives some records a new id at a new harvest: the row with the same dataset, name and position is the same record
    same = ["datasetKey", "scientificName", "latitude", "longitude"]
    lost = old[old["obisID"].notna() & ~old["key"].isin(new["key"]) & old["decision"].notna()]
    for i in new.index[new["obisID"].notna() & ~new["key"].isin(old["key"])]:
        rows = lost[(lost[same[:2]].astype("string") == new.loc[i, same[:2]].astype("string")).all(axis=1)
                    & _near(lost["latitude"], lost["longitude"], new.at[i, "latitude"], new.at[i, "longitude"])]
        if len(rows) and rows["decision"].nunique() == 1:
            old = pd.concat([old, rows.head(1).assign(key=new.at[i, "key"], obisID=new.at[i, "obisID"])], ignore_index=True)
    table = new.merge(old[["key", *KEPT_COLUMNS, "latitude", "longitude"]].rename(
        columns={"latitude": "old_lat", "longitude": "old_lon"}), on="key", how="left")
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
    gone = old[~old["key"].isin(table["key"])].copy()
    gone["inData"] = "no"   # removed by another rule, corrected by the publisher, or gone: row and decision kept
    table = pd.concat([table, gone[COLUMNS]], ignore_index=True)[COLUMNS]
    table = table.sort_values(["inData", "datasetTitle", "latitude", "gbifID", "obisID"], ascending=[False, True, True, True, True])
    try:
        with pd.ExcelWriter(path) as writer:
            table.to_excel(writer, sheet_name="records", index=False)
            README.to_excel(writer, sheet_name="readme", index=False)
    except PermissionError as error:
        raise RuntimeError(f"{Path(path).name} could not be written: it is open in Excel. Close it and run the step again.") from error
    added = len(set(new["key"]) - set(old["key"]))
    print(f"{Path(path).name}: {len(table)} records ({int(table['inData'].eq('yes').sum())} in the data, {added} new); "
          f"in the data without decision: {int((table['inData'].eq('yes') & table['decision'].isna()).sum())}")
    return table


def apply(data, table, log_path=LOG_PATH):
    """data without the records decided remove (and the OBIS copies of the GBIF records); new index. Writes the log."""
    rows = table[table["decision"].eq("remove") & table["inData"].eq("yes")]
    source, database = _text(data["sourceID"]), _text(data["sourceDatabase"])
    lat, lon = data["decimalLatitudeStart"].astype("float64"), data["decimalLongitudeStart"].astype("float64")
    remove = pd.Series(False, index=data.index)
    for name, column in [("GBIF", "gbifID"), ("OBIS", "obisID")]:
        position = rows.dropna(subset=[column]).set_index(column)[["latitude", "longitude"]].astype("float64")
        target = database.eq(name).fillna(False) & source.isin(position.index).fillna(False)
        at = _near(lat[target], lon[target], source[target].map(position["latitude"]), source[target].map(position["longitude"]))
        remove[at[at].index] = True
    own_obis = int((remove & database.eq("OBIS")).sum())
    removed_gbif = data.loc[remove & database.eq("GBIF"), ["occurrenceID", "decimalLatitudeStart", "decimalLongitudeStart"]]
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
          f"{int((remove & database.eq('GBIF')).sum())} GBIF records, {int((remove & database.eq('OBIS')).sum()) - own_obis} OBIS copies of them "
          f"and {own_obis} other OBIS records")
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
    return message(f"{n} GBIF or OBIS records whose country does not fit their position have no decision.", shown,
                   "Type remove (wrong coordinates) or keep (right position, wrong country) in column decision of sheet records; "
                   "the suggestion column has Claude's view where filled.", STEP)


if __name__ == "__main__":
    review(pd.read_parquet(INPUT_PATH))
