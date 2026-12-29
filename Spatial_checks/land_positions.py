"""Positions on land (own module since 2026-12-27; before, part of LME_boundaries_2014/lme.ipynb).

Used by Spatial_checks/spatial_checks.ipynb (step 19). Records are removed when their position
1. is marked as land by the curator: remove = x in unique_stations_manual.xlsx (positions checked by hand in a GIS, until 2026-12-28), or
   lies less than SAME_KM from such a position (the same station, which OBIS and GBIF round differently); or
2. lies more than INLAND_KM inland in BOTH the GEBCO grid and the GSHHG coastline (rule since 2026-12-29, user decision). Two sources and a
   margin, because the grid misses narrow fjords and the coastline is shifted in places. Test on the 216,584 positions checked by hand: the
   rule finds 2,066 of the 2,374 marked as land; the other 308 are mostly closer to the sea and need the curator's x.
All other positions are kept: the step does not stop for new positions.

Exceptions to rule 2: inland_positions_manual.xlsx, decision = keep (e.g. a narrow fjord that both sources miss) or remove. The step stops
while a row whose position is in the data has no decision; it never adds rows. A mark x of rule 1 wins over keep.

Logs: logs/land_removed.csv (removed records, why, distances for rule 2) and logs/positions_new.csv (positions that are in neither manual file
and are kept, with their distances: for a look, nothing has to be done).
The step runs before the duplicates are removed, so that a copy at a position on land cannot be kept instead of a copy at sea. Positions
outside the LMEs are not checked: step 21 removes them anyway.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "Spatial_checks"
MANUAL_PATH = FOLDER / "unique_stations_manual.xlsx"
INLAND_PATH = FOLDER / "inland_positions_manual.xlsx"
STATIONS_PATH = FOLDER / "unique_stations.csv"
LOG_PATH = FOLDER / "logs" / "land_removed.csv"
NEW_PATH = FOLDER / "logs" / "positions_new.csv"
LME_PATH = ROOT / "LME_boundaries_2014" / "LME_2013_polygon_projected.shp"
GRID_PATH = ROOT / "GEBCO" / "gebco_merged.tif"               # GEBCO/gebco_download.py
COAST_PATH = FOLDER / "coastline_GSHHG.parquet"               # coastline_download.py
DATASETS_PATH = ROOT / "Datasets" / "datasets_GBIF_OBIS.xlsx"
POSITION = ["decimalLatitudeStart", "decimalLongitudeStart"]
STATION = [*POSITION, "year", "datasetTitle", "datasetKey", "sourceDatabase"]   # the columns of unique_stations_manual.xlsx, before remove
NO_LAND_CHECK_SOURCES = ["OGSL"]   # curator 2026-12-11: all OGSL positions are box-core stations at sea
# Positions are compared rounded to POSITION_DECIMALS (0.1 m). Until 2026-12-17 the removal needed exactly equal numbers: positions marked x
# but stored with other last decimals stayed in the data (1,046 records in the run of 2026-12-15).
POSITION_DECIMALS = 6
SAME_KM = 0.001     # a position closer than this to a decided one takes its result (user 2026-12-27)
INLAND_KM = 2.0     # rule 2 (user 2026-12-29)
SEARCH_KM = 20.0    # distances are worked out up to here; 20 in the logs means 20 km or more
KM_PER_DEGREE = 111.2
KM = ["km_to_sea_GEBCO", "km_to_coast_GSHHG"]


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


def read_inland(path=INLAND_PATH):
    """The exceptions to the inland rule: decision keep, remove or empty (not decided)."""
    table = pd.read_excel(path, sheet_name=0)
    decision = table["decision"].astype("string").str.strip().str.lower().replace("", pd.NA)
    bad = decision.notna() & ~decision.isin(["keep", "remove"])
    if bad.any():
        raise ValueError(f"{Path(path).name}: column decision holds {sorted(decision[bad].unique())[:5]}; use keep or remove")
    return table.assign(decision=decision).dropna(subset=POSITION)


def in_lme(positions, lme_path=LME_PATH):
    """True for each position inside the Arctic LMEs (as in LME_boundaries_2014/lme.ipynb: the point touches a polygon)."""
    import geopandas as gpd
    points = gpd.GeoDataFrame(geometry=gpd.points_from_xy(positions[POSITION[1]], positions[POSITION[0]]), crs="EPSG:4326")
    polygons = gpd.read_file(lme_path).to_crs("EPSG:4326")[["geometry"]]
    return points.index.isin(gpd.sjoin(points, polygons, how="inner", predicate="intersects").index)


def close_to(positions, known):
    """True for each position less than SAME_KM from one of the known positions."""
    known = known[POSITION].drop_duplicates().sort_values(POSITION[0]).to_numpy(float)
    lat, lon = positions[POSITION[0]].to_numpy(float), positions[POSITION[1]].to_numpy(float)
    window = 1.01 * SAME_KM / KM_PER_DEGREE   # only known positions at nearly the same latitude are compared
    first, last = np.searchsorted(known[:, 0], lat - window, "left"), np.searchsorted(known[:, 0], lat + window, "right")
    result = np.zeros(len(positions), bool)
    for k in np.flatnonzero(last > first):
        near = known[first[k]:last[k]]
        d_lon = np.abs(near[:, 1] - lon[k])
        km = KM_PER_DEGREE * np.hypot(near[:, 0] - lat[k], np.minimum(d_lon, 360 - d_lon) * np.cos(np.radians(lat[k])))
        result[k] = (km < SAME_KM).any()
    return result


def read_window(grid, top, bottom, left, right):
    """Rows top to bottom and columns left to right of the grid; columns outside it continue on the other side of 180 degrees."""
    from rasterio.windows import Window
    parts = [(max(left, 0), min(right, grid.width))]
    if left < 0:
        parts.insert(0, (left + grid.width, grid.width))
    if right > grid.width:
        parts.append((0, right - grid.width))
    return np.concatenate([grid.read(1, window=Window(a, top, b - a, bottom - top)) for a, b in parts], axis=1)


def km_to_sea(positions, grid_path=GRID_PATH):
    """Distance to the centre of the nearest GEBCO cell below sea level; 0 when the position itself is in such a cell."""
    import rasterio
    lat = positions[POSITION[0]].to_numpy(float)
    lon = (positions[POSITION[1]].to_numpy(float) + 180) % 360 - 180   # 180 becomes -180: at 180 the grid has ended and gives no height
    result = np.zeros(len(positions))
    with rasterio.open(grid_path) as grid:
        cell, west, north = grid.transform.a, grid.transform.c, grid.transform.f
        # sampled in the order of the file: much faster than in the order of the data
        order = np.lexsort((lon, lat))
        height = np.empty(len(positions))
        height[order] = [value[0] for value in grid.sample(zip(lon[order], lat[order]))]
        for k in np.flatnonzero(height >= 0):
            shrink = max(np.cos(np.radians(lat[k])), 0.02)
            row, column = int((north - lat[k]) / cell), int((lon[k] - west) / cell)
            for radius in (3.0, SEARCH_KM):   # a small window first: most positions are near the sea
                rows, columns = int(np.ceil(radius / KM_PER_DEGREE / cell)), int(np.ceil(radius / KM_PER_DEGREE / shrink / cell))
                top, left = max(row - rows, 0), column - columns
                heights = read_window(grid, top, min(row + rows + 1, grid.height), left, column + columns + 1)
                y, x = np.nonzero(heights < 0)
                km = SEARCH_KM
                if len(y):
                    km = KM_PER_DEGREE * np.hypot(north - (top + y + 0.5) * cell - lat[k], (west + (left + x + 0.5) * cell - lon[k]) * shrink).min()
                if km <= radius:
                    break
            result[k] = min(km, SEARCH_KM)
    return result


def km_to_coast(positions, coast_path=COAST_PATH):
    """Distance to the GSHHG coastline for positions on land; 0 for positions in the sea. Lakes count as land."""
    import geopandas as gpd
    import shapely
    land = gpd.read_parquet(coast_path).geometry
    polygons, tree = land.to_numpy(), land.sindex
    shapely.prepare(polygons)
    edges = {}   # polygon -> its corners; worked out when a position needs them
    result = np.zeros(len(positions))
    for k, (lat, lon) in enumerate(positions[POSITION].to_numpy(float)):
        shrink = max(np.cos(np.radians(lat)), 0.02)
        dy, dx = SEARCH_KM / KM_PER_DEGREE, SEARCH_KM / KM_PER_DEGREE / shrink
        near = {j for turn in (-360, 0, 360) if -180 < lon + turn + dx and lon + turn - dx < 180
                for j in tree.query(shapely.box(lon + turn - dx, lat - dy, lon + turn + dx, lat + dy))}
        if not any(shapely.intersects_xy(polygons[j], lon, lat) for j in near):
            continue
        km = SEARCH_KM
        for j in near:
            if j not in edges:
                edges[j] = shapely.get_coordinates(polygons[j].exterior)
            corners = edges[j]
            y = (corners[:, 1] - lat) * KM_PER_DEGREE
            rows = np.flatnonzero((np.minimum(y[:-1], y[1:]) < km) & (np.maximum(y[:-1], y[1:]) > -km))
            a, b = corners[rows], corners[rows + 1]
            real = ~((np.abs(a[:, 0]) > 179.9999) & (np.abs(b[:, 0]) > 179.9999))   # not where the file cuts land at 180 degrees
            rows, a, b = rows[real], a[real], b[real]
            ax, bx = (((c[:, 0] - lon + 180) % 360 - 180) * shrink * KM_PER_DEGREE for c in (a, b))
            ay, by = y[rows], y[rows + 1]
            length = np.square(bx - ax) + np.square(by - ay)
            short = length < 1e6   # an edge that seems to go around the globe is one across the far side
            if short.any():
                ax, bx, ay, by, length = ax[short], bx[short], ay[short], by[short], length[short]
                part = np.clip(-(ax * (bx - ax) + ay * (by - ay)) / np.where(length > 0, length, 1), 0, 1)
                km = min(km, np.hypot(ax + part * (bx - ax), ay + part * (by - ay)).min())
        result[k] = km
    return result


def inland(positions, grid_path=GRID_PATH, coast_path=COAST_PATH):
    """positions with both distances (the second only where the first is above INLAND_KM, else empty) and inland = True or False."""
    result = positions.assign(**{KM[0]: km_to_sea(positions, grid_path), KM[1]: np.nan})
    far = result[KM[0]].gt(INLAND_KM)
    result.loc[far, KM[1]] = km_to_coast(positions[far], coast_path)
    return result.assign(inland=far & result[KM[1]].gt(INLAND_KM)).round(dict.fromkeys(KM, 2))


def check(data, manual, exceptions, lme_path=LME_PATH, grid_path=GRID_PATH, coast_path=COAST_PATH, stations_path=STATIONS_PATH,
          log_path=LOG_PATH, new_path=NEW_PATH, datasets_path=DATASETS_PATH):
    """data without the records on land (new index)."""
    land = position_index(manual[manual["on_land"]]).unique()
    both = land.isin(position_index(manual[~manual["on_land"]])).sum()
    print(f"Positions marked as land: {len(land):,}; of these {both} also have a row without x (x wins)")

    stations = data[STATION].drop_duplicates().reset_index(drop=True)
    positions = stations[POSITION].drop_duplicates().reset_index(drop=True)
    inside = in_lme(positions, lme_path)
    print(f"Positions: {len(positions):,}; outside the LMEs (step 21 removes them, not checked here): {int((~inside).sum()):,}")
    positions = positions[inside].round(POSITION_DECIMALS).drop_duplicates().reset_index(drop=True)   # one row per position_index
    stations = stations[position_index(stations).isin(position_index(positions))]
    titles = pd.read_excel(datasets_path, usecols=["datasetKey", "title"], dtype="string").drop_duplicates("datasetKey").set_index("datasetKey")["title"]
    stations = stations.assign(datasetTitle=stations["datasetTitle"].astype("string").fillna(stations["datasetKey"].astype("string").map(titles)))
    if stations_path is not None:
        stations.to_csv(stations_path, index=False)

    # 1. the curator's marks, also for new positions next to them
    index = position_index(positions)
    marked, checked = index.isin(land), index.isin(position_index(manual))
    beside = ~checked & close_to(positions, manual[manual["on_land"]])
    # 2. the inland rule for the others, except where the curator decided keep
    by_hand = marked | beside
    positions = positions.join(inland(positions[~by_hand], grid_path, coast_path)[[*KM, "inland"]])
    is_inland = positions.pop("inland").eq(True).to_numpy()
    kept = is_inland & close_to(positions, exceptions[exceptions["decision"].eq("keep").fillna(False)])
    print(f"Other positions more than {INLAND_KM:g} km inland in both GEBCO and GSHHG: {int(is_inland.sum()):,}, "
          f"of these kept by the curator ({INLAND_PATH.name}): {int(kept.sum()):,}")
    positions["why"] = np.select([marked, beside, is_inland & ~kept],
                                 ["marked by the curator", "less than 1 m from a position marked as land", f"more than {INLAND_KM:g} km inland in GEBCO and GSHHG"], "")
    print("Positions on land: " + ", ".join(f"{why}: {n:,}" for why, n in positions["why"].value_counts().items() if why))

    if new_path is not None:
        Path(new_path).parent.mkdir(exist_ok=True)
        new = positions[~checked & positions["why"].eq("")].drop(columns="why")
        table = stations.assign(**{c: stations[c].round(POSITION_DECIMALS) for c in POSITION}).merge(new, on=POSITION)
        table.sort_values([KM[0], *POSITION], ascending=[False, True, True]).to_csv(new_path, index=False)
        print(f"New positions kept without a look: {len(new):,}, of these on land in GEBCO {int(new[KM[0]].gt(0).sum()):,} ({Path(new_path).name})")

    found = positions.set_index(index)[["why", *KM]]
    found = found.reindex(position_index(data))
    by_rule = found["why"].str.startswith("more than").fillna(False).to_numpy(bool)
    on_land = found["why"].fillna("").ne("").to_numpy() & ~(by_rule & data["sourceDatabase"].isin(NO_LAND_CHECK_SOURCES).to_numpy(bool))
    if log_path is not None:
        Path(log_path).parent.mkdir(exist_ok=True)
        log = data.loc[on_land, ["sourceDatabase", "sourceID", "datasetKey", "verbatimScientificName", *POSITION]]
        log.assign(**{c: found.loc[on_land, c].to_numpy() for c in ["why", *KM]}).to_csv(log_path, index=False)
    print(f"Records on land: {int(on_land.sum()):,} removed ({int((on_land & by_rule).sum()):,} by the inland rule), {int((~on_land).sum()):,} left")
    return data.loc[~on_land].reset_index(drop=True)


def undecided(exceptions, data, path=INLAND_PATH, step=19):
    """What to do with the rows of the exceptions file without a decision whose position is in the data, as text; empty when there are none."""
    open_rows = exceptions[exceptions["decision"].isna()]
    rows = int(position_index(open_rows).isin(position_index(data)).sum())
    if not rows:
        return ""
    shown = path.relative_to(ROOT).as_posix() if Path(path).is_relative_to(ROOT) else Path(path).as_posix()
    return (f"{rows:,} inland positions without a decision.\nWHAT TO DO:\n"
            f"  1. Open {shown}, sheet positions (map links in the last columns; sheet readme explains it).\n"
            "  2. Type keep (a real station at sea, e.g. in a narrow fjord) or remove (on land, in a lake or a river) in column decision.\n"
            f"  3. Save and close the file, then run: python run_pipeline.py --from {step}")
