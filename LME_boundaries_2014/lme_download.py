"""Download the Arctic LME boundaries and write the two shapefiles that BENTH-MARC uses into LME_boundaries_2014/:
LME_2013_polygon_projected.shp (areas; CB/CB.ipynb and lme.ipynb) and LME_2013_wgs.shp (border lines; the maps in
Manuscript/manuscript_figures.ipynb).

Source: the 18 Arctic Large Marine Ecosystems of PAME (Arctic Council), revision of 15 May 2013 (report:
http://hdl.handle.net/11374/61), shapefiles "LME_boundaries_2014.zip" in the Arctic Biodiversity Data Service (CAFF),
record 4572e579-6e05-4365-85d7-b8db81a641d7. NOT the file LME.shp.zip of the same record (December 2026), which PAME's
page links to: that one follows the coastline (7.6 % of the BENTH-MARC records would fall outside) and its Labrador area
goes south to 42.7 N.

LME_2013_polygon_projected is built from LME_2013_polygon.shp (North Pole azimuthal equidistant; the only one of the three shapefiles in
the zip that has whole areas around the pole: LME_2013_wgs holds lines, LME_2013_polygon_4326 breaks at 180 degrees):
1. converts the corner points to longitude/latitude (WGS 84); lines between them are straight in longitude/latitude,
   as in the file used until 2026-12-17, which was made in ArcGIS Pro;
2. closes the Central Arctic area at the pole (90 N) and cuts the areas that cross 180 degrees in two parts;
3. corrects the names (NAMES below).

LME_2013_wgs is the file of the zip with the same names corrected.

run_pipeline.py runs this before CB/CB.ipynb and lme.ipynb. A file that is there with the correct names is not written again
(--force writes both).
Usage (repo root):  python LME_boundaries_2014/lme_download.py [--folder <output folder>] [--zip <local zip>] [--force]
If the download is gone: use a local copy of the zip with --zip. No license is stated for the boundaries (checked
2026-12-17: the record says "copyright"), so they are downloaded and not in git.

Written 2026-12-17.
"""
import argparse
import hashlib
import io
import os
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import requests
import shapely
from pyproj import Transformer

URL = ("https://geo.abds.is/geonetwork/srv/api/records/4572e579-6e05-4365-85d7-b8db81a641d7/attachments/"
       "LME_boundaries_2014.zip")
SHP_MD5 = {"LME_2013_polygon": "3f6a05d3417e6f6c03cad3dc53659705",   # the .shp files in the zip, downloaded 2026-12-17
           "LME_2013_wgs": "9e06649b2dc2948691174dded165f8b3"}
FOLDER = "LME_boundaries_2014"
AREAS, LINES = "LME_2013_polygon_projected.shp", "LME_2013_wgs.shp"

# Id -> (name in the zip, correct name). 9 and 11 are swapped in the zip: the area named "East Bering Sea" lies at
# 157-180 E, off Russia (PAME 2013 describes the East Bering Sea LME as the Alaskan side). The others are misspelled.
NAMES = {
    1: ("Fareo Plateau LME", "Faroe Plateau LME"),
    4: ("Norwegain Sea LME", "Norwegian Sea LME"),
    9: ("East Bering Sea LME", "West Bering Sea LME"),
    10: ("Alutian Islands LME", "Aleutian Islands LME"),
    11: ("West Bering Sea LME", "East Bering Sea LME"),
}


def read_source(zip_bytes, name):
    """One shapefile of the zip, names corrected; stops when it is not the version the script was written for."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive, tempfile.TemporaryDirectory() as folder:
        for ending in ("shp", "shx", "dbf", "prj"):
            (Path(folder) / f"lme.{ending}").write_bytes(archive.read(f"{name}.{ending}"))
        md5 = hashlib.md5((Path(folder) / "lme.shp").read_bytes()).hexdigest()
        if md5 != SHP_MD5[name]:
            raise ValueError(f"{name}.shp in the zip is not the version of 2026-12-17 (the boundaries may have "
                             "changed): compare them before using it, then update SHP_MD5.")
        lme = gpd.read_file(Path(folder) / "lme.shp")
    for lme_id, (wrong, right) in NAMES.items():
        row = lme["Id"].eq(lme_id)
        if lme.loc[row, "LME"].tolist() != [wrong]:
            raise ValueError(f"Id {lme_id}: expected the name {wrong!r}, found {lme.loc[row, 'LME'].tolist()}")
        lme.loc[row, "LME"] = right
    return lme


def to_lonlat(polygon, transformer):
    """One area in longitude/latitude, closed at the pole and cut at 180 degrees."""
    if polygon.geom_type != "Polygon" or len(polygon.interiors):
        raise ValueError("Expected areas of one part without holes")
    lon, lat = transformer.transform(*np.asarray(polygon.exterior.coords)[:, :2].T)
    lon = np.degrees(np.unwrap(np.radians(lon)))          # continuous across 180 degrees
    turn = lon[-1] - lon[0]                               # +-360 when the area goes around the pole, else 0
    points = list(zip(lon, lat))
    if abs(turn) > 180:
        points += [(lon[-1], 90.0), (lon[0], 90.0)]
    shape = shapely.make_valid(shapely.Polygon(points))
    parts = []
    for shift in (-720, -360, 0, 360, 720):
        piece = shapely.intersection(shape, shapely.box(-180 + shift, -90, 180 + shift, 90))
        parts += [shapely.transform(p, lambda c, s=shift: np.column_stack([np.clip(c[:, 0] - s, -180, 180), c[:, 1]]))
                  for p in shapely.get_parts(piece) if p.geom_type == "Polygon" and p.area > 1e-9]
    return shapely.union_all(parts)


def build_areas(source):
    transformer = Transformer.from_crs(source.crs, "EPSG:4326", always_xy=True)
    lme = gpd.GeoDataFrame(source.drop(columns="geometry"),
                           geometry=[to_lonlat(p, transformer) for p in source.geometry], crs="EPSG:4326")
    check(lme)
    return lme


def check(lme):
    """18 valid areas that do not overlap, the pole in the Central Arctic, the two Bering Sea areas on the right side."""
    if len(lme) != 18 or lme["LME"].nunique() != 18 or not lme.geometry.is_valid.all():
        raise ValueError("Expected 18 valid areas with different names")
    def name_at(lon, lat):
        return lme.loc[lme.geometry.intersects(shapely.Point(lon, lat)), "LME"].tolist()
    for lon, lat, name in [(0, 90, "Central Arctic LME"), (-135, 89.9, "Central Arctic LME"), (180, 88, "Central Arctic LME"),
                           (170, 59, "West Bering Sea LME"), (-168, 57, "East Bering Sea LME"),
                           (-175, 70, "Chukchi Sea LME"), (178, 70, "Chukchi Sea LME"), (35, 73, "Barents Sea LME")]:
        if name_at(lon, lat) != [name]:
            raise ValueError(f"{lat} N {lon} E: expected {name}, found {name_at(lon, lat)}")


def is_ready(path):
    """The file is there, complete and with the correct names."""
    if not all(path.with_suffix(ending).exists() for ending in (".shp", ".shx", ".dbf", ".prj")):
        return False
    names = gpd.read_file(path, ignore_geometry=True).set_index("Id")["LME"]
    return len(names) == 18 and all(names.get(lme_id) == right for lme_id, (_, right) in NAMES.items())


def write(lme, path):
    for ending in (".sbn", ".sbx", ".qix", ".shp.xml"):   # index files of ArcGIS / QGIS belong to the old file
        path.with_suffix(ending).unlink(missing_ok=True)
    lme.to_file(path, encoding="UTF-8")
    print(f"{path}: {len(lme)} LMEs, bounds {lme.total_bounds.round(2).tolist()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", default=FOLDER, help="output folder")
    parser.add_argument("--zip", help="local copy of LME_boundaries_2014.zip instead of the download")
    parser.add_argument("--force", action="store_true", help="write both files even if they are there")
    args = parser.parse_args()

    os.chdir(next(p for p in Path(__file__).resolve().parents if (p / "run_pipeline.py").exists()))
    areas, lines = Path(args.folder) / AREAS, Path(args.folder) / LINES
    todo = [path for path in (areas, lines) if args.force or not is_ready(path)]
    if not todo:
        print(f"{areas} and {lines.name} are there: not downloaded again (--force downloads)")
        return
    if args.zip:
        zip_bytes = Path(args.zip).read_bytes()
    else:
        print(f"Downloading {URL}", flush=True)
        response = requests.get(URL, timeout=120)
        response.raise_for_status()
        zip_bytes = response.content
    if areas in todo:
        write(build_areas(read_source(zip_bytes, "LME_2013_polygon")), areas)
    if lines in todo:
        write(read_source(zip_bytes, "LME_2013_wgs"), lines)


if __name__ == "__main__":
    main()
