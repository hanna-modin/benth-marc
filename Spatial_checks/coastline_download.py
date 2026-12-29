"""Download the GSHHG coastline and write the land north of LAT_MIN to Spatial_checks/coastline_GSHHG.parquet, for the land check of
step 19 (land_positions.py).

Source: Global Self-consistent Hierarchical High-resolution Geography (GSHHG) 2.3.7 of 15 June 2017, University of Hawaii and NOAA
(https://www.soest.hawaii.edu/pwessel/gshhg/); Wessel, P. and Smith, W.H.F. (1996), A global, self-consistent, hierarchical,
high-resolution shoreline database, Journal of Geophysical Research 101(B4): 8741-8743, https://doi.org/10.1029/96JB00104.
Used: full resolution, level 1 (continents and ocean islands; lakes count as land). WGS 84. The zip file is 149 MB.
License: GNU LGPL, version 3 or later (LICENSE.TXT in the zip). Downloaded and not in git, because of its size.

run_pipeline.py runs this before Spatial_checks/spatial_checks.ipynb. A file that is there is not written again (--force writes it).
Usage (repo root):  python Spatial_checks/coastline_download.py [--zip <local zip>] [--force]
If the download is gone: use a local copy of the zip with --zip.

Written 2026-12-29.
"""
import argparse
import hashlib
import os
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import requests

URL = "https://www.soest.hawaii.edu/pwessel/gshhg/gshhg-shp-2.3.7.zip"
LAYER = "GSHHS_shp/f/GSHHS_f_L1"
SHP_MD5 = "2e283b3a193c6111beeae7c0ff7374d3"   # the .shp file in the zip, downloaded 2026-12-28
OUTPUT_PATH = Path("Spatial_checks/coastline_GSHHG.parquet")
LAT_MIN = 48.0   # one degree south of the GEBCO grid of the study area


def download(path):
    print(f"Downloading {URL} (149 MB)", flush=True)
    hint = "Get gshhg-shp-2.3.7.zip from another source and run: python Spatial_checks/coastline_download.py --zip <file>"
    try:
        with requests.get(URL, stream=True, timeout=120) as response:
            response.raise_for_status()
            with open(path, "wb") as handle:
                for chunk in response.iter_content(1 << 20):
                    handle.write(chunk)
    except requests.RequestException as error:
        raise RuntimeError(f"The download failed ({error}). {hint}") from error
    if not zipfile.is_zipfile(path):
        raise RuntimeError(f"The address does not give a complete zip file. {hint}")


def write_land(zip_path, output_path):
    """The land polygons that reach north of LAT_MIN, whole; stops when the zip holds another version."""
    with zipfile.ZipFile(zip_path) as archive, tempfile.TemporaryDirectory() as folder:
        for ending in ("shp", "shx", "dbf", "prj"):
            (Path(folder) / f"land.{ending}").write_bytes(archive.read(f"{LAYER}.{ending}"))
        if hashlib.md5((Path(folder) / "land.shp").read_bytes()).hexdigest() != SHP_MD5:
            raise ValueError(f"{LAYER}.shp in the zip is not the version of 2026-12-28: compare it before using it, then update SHP_MD5.")
        land = gpd.read_file(Path(folder) / "land.shp", columns=["id"])
    land = land[land.bounds["maxy"] > LAT_MIN].reset_index(drop=True)
    temporary = output_path.with_suffix(".tmp")
    land.to_parquet(temporary, index=False)
    os.replace(temporary, output_path)   # a broken run leaves no half file
    print(f"{output_path}: {len(land):,} land polygons north of {LAT_MIN:g} N")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", help="local copy of gshhg-shp-2.3.7.zip instead of the download")
    parser.add_argument("--force", action="store_true", help="write the file even if it is there")
    args = parser.parse_args()
    local_zip = Path(args.zip).resolve() if args.zip else None

    os.chdir(next(p for p in Path(__file__).resolve().parents if (p / "run_pipeline.py").exists()))
    if OUTPUT_PATH.exists() and not args.force:
        print(f"{OUTPUT_PATH} is there: not downloaded again (--force downloads)")
        return
    with tempfile.TemporaryDirectory() as folder:
        path = local_zip or Path(folder) / "gshhg.zip"
        if not local_zip:
            download(path)
        write_land(path, OUTPUT_PATH)


if __name__ == "__main__":
    main()
