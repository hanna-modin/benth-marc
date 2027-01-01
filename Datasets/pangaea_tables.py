"""PANGAEA tables that are in the data twice: in a compilation and as a dataset of their own (user decision 2027-01-01; SOURCE_ERRORS PG-11).

PANGAEA publishes each data table in GBIF as a dataset of its own. Older compilations ("PANGAEA - Data from <project>", in OBIS and in GBIF) hold
many of the same tables. Table and record are the same in both: `collectionCode` is the DOI of the table, `catalogNumber` the number of the record
in it, e.g. doi:10.1594/PANGAEA.96688 and 6122448_25. In the harvests of 2026-12-18, 3,106 of the 3,675 records of the OBIS compilations
have such a counterpart, all with the same density.

The compilations give ONE date for a whole table, whatever the station. Evidence: PANGAEA.96688 covers 1984-09-01 to 1986-07-11 with a date per
station, the compilation gives 1984-09-01 for all; PANGAEA.351152 likewise (2002-07-02 also for 2003). The tables' own datasets have the dates of
the stations. So:
- step 14 (Date/date.ipynb): correct_dates() gives the records of the compilations the date of the same record in the table's own dataset, else
  the date of the same station (position to 3 decimals) in the same table; changed records are flagged;
- step 20 (Deduplicate/dedup_records.py): records with the same table and number are the same record, without a decision per pair of datasets; the
  one of the table's own dataset is kept. Records that are only in the compilations stay.
"""
from pathlib import Path

import pandas as pd

# The compilations, by project: {project: (OBIS key, GBIF key)}
COMPILATIONS = {
    "marine animal ecology @ AWI": ("64f3e2d5-9e2c-4e18-ad50-3847d62152db", "7afab8e4-93ad-49fb-b0f8-ed6665a35ad4"),
    "Global environmental change: the Northern North Atlantic": ("1bcef367-cb04-4cf6-ab1e-eab1c2b0172a", "d57e9bb1-9087-4b33-8fc4-87469306f989"),
    "Hotspot ecosystem research on the margins of European seas (HERMES)": ("b922024c-ae33-45dd-88fc-70c82d65b365", "6cb8c26e-493f-4d12-80ee-f6921188bde2"),
    "circulation and transfer of pollutants in the North Sea (ZISH)": ("e830dc46-156e-4646-ba4c-6d305580f167", "a9832425-c133-4e64-adaf-7e23a34b3821"),
    "Ocean margin exchange project (OMEX I)": ("33402693-a77d-443e-87a7-f9597315f76c", "78dc45be-c167-4893-8cf5-7522c2008a30"),
}
# columns that are not copied from a compilation into another dataset (Deduplicate/dedup_fill.py): their depth is the depth in the sediment
# (all but 2 of 2,786 depths are below 1 % of the sea floor depth, SOURCE_ERRORS PG-5), their samplingEffort is a unit ("#/m**2", "%")
NOT_COPIED = ["minimumDepthInMeters", "maximumDepthInMeters", "verbatimDepth", "samplingEffort"]
KEYS = {key for pair in COMPILATIONS.values() for key in pair}
HARVEST = {"OBIS": (["OBIS/occurrences_west.parquet", "OBIS/occurrences_east.parquet"], "id", "dataset_id"),
           "GBIF": (["GBIF/merged_GBIF.parquet"], "gbifID", "datasetKey")}
TABLE = r"PANGAEA\.(\d+)"
DAY = ["year", "startMonthOfYear", "startDayOfYear", "endMonthOfYear", "endDayOfYear"]
CORRECTED = "date of the station, from the same PANGAEA table in GBIF: this compilation gives one date for the whole table ({date})"
UNKNOWN = "date may be wrong: this PANGAEA compilation gives one date for the whole table, which has records of several dates"


def in_compilation(data):
    """bool Series: the record is in one of COMPILATIONS"""
    return data["datasetKey"].astype("string").isin(KEYS).fillna(False).astype(bool)


def table_numbers(data):
    """"<number of the PANGAEA table>#<catalogNumber>" per record (missing for records that are not from PANGAEA). catalogNumber is not in the
    merged data: it is read from the harvest files."""
    out = pd.Series(pd.NA, index=data.index, dtype="string")
    table = data["collectionCode"].astype("string").str.extract(TABLE, expand=False)
    for source, (files, id_column, key_column) in HARVEST.items():
        mine = table.notna() & data["sourceDatabase"].astype("string").eq(source).fillna(False)
        if not mine.any():
            continue
        keys = sorted(data.loc[mine, "datasetKey"].astype(str).unique())
        t = pd.concat([pd.read_parquet(f, columns=[id_column, "catalogNumber"], filters=[(key_column, "in", keys)]) for f in files], ignore_index=True)
        t = t.dropna().astype(str).drop_duplicates(id_column).set_index(id_column)["catalogNumber"]
        out[mine] = (table[mine] + "#" + data.loc[mine, "sourceID"].astype(str).map(t).astype("string")).astype("string")
    return out


def same_records(data):
    """table of the records that are in a compilation and in the table's own dataset: compilation, own (index of data)"""
    some = data.loc[data["collectionCode"].astype("string").str.contains(TABLE.replace("(", "(?:"), na=False),
                    ["sourceDatabase", "datasetKey", "sourceID", "collectionCode"]]
    number, inside = table_numbers(some).dropna(), in_compilation(some)
    own = number[~inside[number.index]]
    own = pd.Series(own.index, index=own.to_numpy())
    if own.index.has_duplicates:
        raise ValueError(f"PANGAEA tables: the same table and record number in two datasets that are not compilations, e.g. {own.index[own.index.duplicated()][0]}: "
                         "a new compilation? Add its key to COMPILATIONS (Datasets/pangaea_tables.py)")
    twin = number[inside[number.index]].map(own).dropna()
    return pd.DataFrame({"compilation": twin.index, "own": twin.to_numpy()})


def correct_dates(data):
    """Changes data in place: date columns, verbatimDate, dateSource and flags of the compilations' records (see above). Prints the numbers."""
    inside = in_compilation(data)
    table = data["collectionCode"].astype("string").str.extract(TABLE, expand=False)
    place = table + "|" + data["decimalLatitudeStart"].round(3).astype(str) + "|" + data["decimalLongitudeStart"].round(3).astype(str)
    dated = table.notna() & ~inside & data["startDayOfYear"].notna()
    day = data["year"].astype("Int64").astype("string") + "-" + data["startDayOfYear"].astype("Int64").astype("string") + "-" + data["endDayOfYear"].astype("Int64").astype("string")
    # the record whose date is taken: the same record, else one of the same station when that has one date only
    twins = same_records(data)
    twins = pd.Series(twins["own"].to_numpy(), index=twins["compilation"])
    source = twins[dated[twins.to_numpy()].to_numpy()].reindex(data.index[inside])
    stations = pd.DataFrame({"place": place[dated], "day": day[dated], "at": data.index[dated]}).groupby("place").agg(days=("day", "nunique"), at=("at", "first"))
    from_station = place[inside].map(stations.loc[stations["days"].eq(1), "at"])
    by_record = source.notna()
    source = source.where(by_record, from_station)
    known = source.dropna().astype("int64")
    given = data.loc[inside, "verbatimDate"].astype("string").str[:10]
    other = data.loc[known.index, DAY].astype("Int64").ne(data.loc[known.to_numpy(), DAY].astype("Int64").set_axis(known.index)).fillna(True)
    empty = data.loc[known.index, DAY].isna() & data.loc[known.to_numpy(), DAY].isna().set_axis(known.index)
    changed = known[(other & ~empty).any(axis=1)]
    # no date known for the station: flagged when the table has several dates; the date of a record that has none in its own dataset is taken out
    dates = day[dated].groupby(table[dated]).nunique()
    open_ = source.index[source.isna()]
    unsure = open_[(table[open_].map(dates).fillna(0) > 1).to_numpy(bool)]
    undated = unsure[unsure.isin(twins.index)]

    def note(index, comment):
        old = data.loc[index, "flaggedComment"].astype("string").str.strip().replace("", pd.NA)
        data.loc[index, "flaggedComment"] = (old + "; " + comment).fillna(comment)
        data.loc[index, "flagged"] = True
        was = data.loc[index, "dateSource"].astype("string")
        data.loc[index, "dateSource"] = (was + "; PANGAEA table").fillna("PANGAEA table")
    year_changed = int(data.loc[changed.index, "year"].astype("Int64").ne(data.loc[changed.to_numpy(), "year"].astype("Int64").set_axis(changed.index)).fillna(True).sum())
    note(changed.index, given[changed.index].fillna("none").map(lambda d: CORRECTED.format(date=d)).astype("string"))
    for c in [*DAY, "verbatimDate"]:
        data.loc[changed.index, c] = data.loc[changed.to_numpy(), c].to_numpy()
    note(unsure, pd.Series(UNKNOWN, index=unsure, dtype="string"))
    for c in [*DAY, "verbatimDate"]:
        data.loc[undated, c] = pd.NA
    print(f"PANGAEA compilations (Datasets/pangaea_tables.py): {int(inside.sum()):,} records; date known from the table's own dataset for {len(known):,} "
          f"({int(by_record.sum()):,} by record, {len(known) - int(by_record.sum()):,} by station); changed and flagged {len(changed):,} (another year: {year_changed:,}); "
          f"not known and flagged {len(unsure):,}, of them emptied {len(undated):,} (no date in the table's own dataset either)")
