"""Positions on land (own module since 2026-12-27; before, part of LME_boundaries_2014/lme.ipynb).

The curator looks at every new position in a GIS and marks those on land in Spatial_checks/unique_stations_manual.xlsx (remove = x; empty = in
the water). Used by Spatial_checks/spatial_checks.ipynb (step 19):
  check()       removes the records at positions marked as land and returns the positions nobody has looked at yet. A new position less than
                1 m from checked ones takes their result by itself (user decision 2026-12-27): it is the same station, which OBIS and GBIF round
                differently. When the checked positions around it contradict each other, it is asked for like any other new position. Worked out
                again in every run and listed in logs/positions_settled.csv; nothing is written to the curator's file
  write_new()   writes those to Spatial_checks/unique_stations_unreviewed.xlsx, with a suggestion where a checked position lies next to them
The step runs before the duplicates are removed, so that a copy at a position on land cannot be kept instead of a copy at sea. Positions
outside the LMEs are not listed: step 21 removes them anyway.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "Spatial_checks"
MANUAL_PATH = FOLDER / "unique_stations_manual.xlsx"
NEW_PATH = FOLDER / "unique_stations_unreviewed.xlsx"
STATIONS_PATH = FOLDER / "unique_stations.csv"
LOG_PATH = FOLDER / "logs" / "land_removed.csv"
SETTLED_PATH = FOLDER / "logs" / "positions_settled.csv"
LME_PATH = ROOT / "LME_boundaries_2014" / "LME_2013_polygon_projected.shp"
DATASETS_PATH = ROOT / "Datasets" / "datasets_GBIF_OBIS.xlsx"
POSITION = ["decimalLatitudeStart", "decimalLongitudeStart"]
STATION = [*POSITION, "year", "datasetTitle", "datasetKey", "sourceDatabase"]   # the columns of unique_stations_manual.xlsx, before remove
NO_LAND_CHECK_SOURCES = ["OGSL"]   # curator 2026-12-11: all OGSL positions are box-core stations at sea
# Positions are compared rounded to POSITION_DECIMALS (0.1 m). Until 2026-12-17 the removal needed exactly equal numbers: positions marked x
# but stored with other last decimals stayed in the data (1,046 records in the run of 2026-12-15).
POSITION_DECIMALS = 6
SAME_KM = 0.001   # a new position closer than this to checked ones takes their result, when they agree (user 2026-12-27)
NEAR_KM = 0.1     # a new position this close to a checked one gets its result as a suggestion only
KM_PER_DEGREE = 111.2


def position_index(frame):
    return pd.MultiIndex.from_arrays([pd.to_numeric(frame[c], errors="coerce").round(POSITION_DECIMALS) for c in POSITION])


def read_manual(path=MANUAL_PATH):
    """The curator's file with a column on_land. A position with both an x row and an empty row is on land (x wins)."""
    table = pd.read_excel(path, sheet_name=0)
    missing = [c for c in [*POSITION, "remove"] if c not in table]
    if missing:
        raise KeyError(f"{Path(path).name}: columns {missing} not found")
    mark = table["remove"].astype("string").str.strip().str.lower().replace("", pd.NA)
    bad = mark.notna() & mark.ne("x")
    if bad.any():
        raise ValueError(f"{Path(path).name}: column remove holds {sorted(mark[bad].unique())[:5]}; use x (on land) or leave it empty (in the water)")
    return table.assign(on_land=mark.eq("x").fillna(False).astype(bool)).dropna(subset=POSITION)


def in_lme(positions, lme_path=LME_PATH):
    """True for each position inside the Arctic LMEs (as in LME_boundaries_2014/lme.ipynb: the point touches a polygon)."""
    import geopandas as gpd
    points = gpd.GeoDataFrame(geometry=gpd.points_from_xy(positions[POSITION[1]], positions[POSITION[0]]), crs="EPSG:4326")
    polygons = gpd.read_file(lme_path).to_crs("EPSG:4326")[["geometry"]]
    return points.index.isin(gpd.sjoin(points, polygons, how="inner", predicate="intersects").index)


def neighbours(new, manual):
    """For each new position with a checked position within NEAR_KM (one row each): the nearest one (latitude, longitude, metres), whether
    those within NEAR_KM are on land (any, all), and the same for those within SAME_KM (n_same = how many)."""
    known = manual.groupby(POSITION, as_index=False)["on_land"].max().sort_values(POSITION[0])
    lat, lon, on_land = known[POSITION[0]].to_numpy(float), known[POSITION[1]].to_numpy(float), known["on_land"].to_numpy(bool)
    positions = new[POSITION].drop_duplicates()
    window = 1.01 * NEAR_KM / KM_PER_DEGREE   # only checked positions at nearly the same latitude are compared
    first, last = (np.searchsorted(lat, positions[POSITION[0]].to_numpy(float) + d, side) for d, side in ((-window, "left"), (window, "right")))
    rows = []
    for (a, b), i, j in zip(positions.itertuples(index=False, name=None), first, last):
        d_lon = np.abs(lon[i:j] - b)
        km = KM_PER_DEGREE * np.hypot(lat[i:j] - a, np.minimum(d_lon, 360 - d_lon) * np.cos(np.radians(a)))
        near, same = km <= NEAR_KM, km < SAME_KM
        if near.any():
            k, land = int(km.argmin()), on_land[i:j]
            rows.append((a, b, lat[i + k], lon[i + k], km[k] * 1000, land[near].any(), land[near].all(), int(same.sum()), land[same].any(), land[same].all()))
    columns = [*POSITION, "checkedLatitude", "checkedLongitude", "metres", "near_any", "near_all", "n_same", "same_any", "same_all"]
    # with no rows pandas cannot see the types, and the merge with the stations would fail
    return pd.DataFrame(rows, columns=columns).astype({**dict.fromkeys(columns[:5], "float64"), "n_same": "int64"})


def settle(new, manual):
    """The new stations closer than SAME_KM to checked positions that agree, with result (on land / in the water) and the nearest checked position."""
    found = neighbours(new, manual)
    found = found[found["n_same"].gt(0) & found["same_any"].eq(found["same_all"])]
    result = np.where(found["same_all"].astype(bool), "on land", "in the water")
    found = found.assign(result=result)[[*POSITION, "result", "checkedLatitude", "checkedLongitude", "metres"]]
    return new.reset_index(names="row").merge(found, on=POSITION).set_index("row")   # the index of new is kept


def check(data, manual, lme_path=LME_PATH, stations_path=STATIONS_PATH, log_path=LOG_PATH, datasets_path=DATASETS_PATH, settled_path=SETTLED_PATH):
    """data without the records on land (new index), and the stations at positions the curator has to look at."""
    here = position_index(data)
    land = position_index(manual[manual["on_land"]]).unique()
    both = land.isin(position_index(manual[~manual["on_land"]])).sum()
    print(f"Positions marked as land: {len(land):,}; of these {both} also have a row without x (x wins)")

    stations = data[STATION].drop_duplicates().reset_index(drop=True)
    positions = stations[POSITION].drop_duplicates().reset_index(drop=True)
    inside = position_index(stations).isin(position_index(positions[in_lme(positions, lme_path)]))
    print(f"Positions: {len(positions):,}; stations outside the LMEs (step 21 removes them, not checked here): {int((~inside).sum()):,}")
    stations = stations[inside]
    titles = pd.read_excel(datasets_path, usecols=["datasetKey", "title"], dtype="string").drop_duplicates("datasetKey").set_index("datasetKey")["title"]
    stations = stations.assign(datasetTitle=stations["datasetTitle"].astype("string").fillna(stations["datasetKey"].astype("string").map(titles)))
    if stations_path is not None:
        stations.to_csv(stations_path, index=False)

    new = stations[~position_index(stations).isin(position_index(manual))]
    exempt = new["sourceDatabase"].isin(NO_LAND_CHECK_SOURCES)
    print(f"Positions not checked but exempt ({', '.join(NO_LAND_CHECK_SOURCES)}): {len(new.loc[exempt, POSITION].drop_duplicates()):,}")

    new = new[~exempt]
    settled = settle(new, manual)
    new = new.drop(index=settled.index)
    settled_land = settled[settled["result"].eq("on land")]
    print(f"New positions less than {SAME_KM * 1000:g} m from a checked one take its result: {len(settled[POSITION].drop_duplicates()):,} "
          f"({len(settled_land[POSITION].drop_duplicates()):,} on land)")
    if settled_path is not None:
        Path(settled_path).parent.mkdir(exist_ok=True)
        settled.sort_values([*POSITION, "datasetTitle"]).to_csv(settled_path, index=False)

    marked, by_neighbour = here.isin(land), here.isin(position_index(settled_land))
    on_land = marked | by_neighbour
    if log_path is not None:
        Path(log_path).parent.mkdir(exist_ok=True)
        log = data.loc[on_land, ["sourceDatabase", "sourceID", "datasetKey", "verbatimScientificName", *POSITION]]
        log.assign(why=np.where(marked[on_land], "marked by the curator", "less than 1 m from a position marked as land")).to_csv(log_path, index=False)
    print(f"Records on land: {int(on_land.sum()):,} removed, {int((~on_land).sum()):,} left")
    return data.loc[~on_land].reset_index(drop=True), new.reset_index(drop=True)


def suggest(new, manual):
    """For each new station: the result of the checked positions within NEAR_KM, as text; empty when there is none."""
    found = {}
    for row in neighbours(new, manual).itertuples():
        text = "on land (x)" if row.near_all else "check: checked positions nearby are partly on land" if row.near_any else "in the water"
        found[(row.decimalLatitudeStart, row.decimalLongitudeStart)] = f"{text}; nearest checked position {row.metres:.0f} m away"
    return pd.Series([found.get(key) for key in new[POSITION].itertuples(index=False, name=None)], index=new.index, dtype="string")


def write_new(new, manual, path=NEW_PATH):
    """The new stations for the curator (remove empty), or no file when there are none. Returns the number of positions."""
    path = Path(path)
    try:
        if not len(new):
            path.unlink(missing_ok=True)
            return 0
        table = new.assign(remove=pd.NA, suggestion=suggest(new, manual))
        table.sort_values([*POSITION, "datasetTitle"]).to_excel(path, index=False, sheet_name="stations")
    except PermissionError as error:
        raise RuntimeError(f"{path.name} could not be written: it is open in Excel. Close it and run the step again.") from error
    return len(new[POSITION].drop_duplicates())


def unchecked(positions, rows, path=NEW_PATH, step=19):
    """What to do with the new positions, as text for the step's stop message."""
    shown, manual = (p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix() for p in (Path(path), MANUAL_PATH))
    return (f"{positions:,} positions ({rows:,} station rows) not yet checked for land.\nWHAT TO DO:\n"
            f"  1. Check the new positions in GIS; they are in their own file: {shown}\n"
            "     Column suggestion has the result of a checked position less than 100 m away, where there is one.\n"
            f"  2. Paste the rows at the end of {manual}: its columns in the same order, without suggestion and\n"
            "     columns that GIS adds, e.g. OBJECTID. remove = x on land, empty in the water. Save and close the file.\n"
            f"  3. Run: python run_pipeline.py --from {step}")
