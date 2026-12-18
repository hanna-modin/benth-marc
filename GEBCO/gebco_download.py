"""Download the GEBCO grid of the study area into GEBCO/gebco_merged.tif (pipeline step before Recovery).

The GEBCO global grid (ice-surface elevation, 15 arc-second) is read for the study area only (LAT_MIN - 90 N, all
longitudes: the Arctic LMEs cross the antimeridian) via OPeNDAP from the NERC Centre for Environmental Data Analysis
(CEDA), where GEBCO publishes its grids (https://www.gebco.net/data-products/gridded-bathymetry-data#opendap), and
written band by band (one degree of latitude per request) to an LZW-compressed GeoTIFF. 2026: 9,840 x 86,400 cells;
the download took ~3 h on 2026-12-13 (CEDA OPeNDAP ~160 kB/s; once per release, skipped afterwards).

Used by Recovery/recovery.ipynb (verbatimDepth "1,250": thousands or decimal comma, decided by the GEBCO bottom depth;
since 2026-12-18 also records whose coordinates GBIF negated: which position fits the depth)
and GEBCO/GEBCO.ipynb (gebcoDepth of every record). It runs before Recovery so that both use the same grid.

- GEBCO_YEAR: the grid release (a new one every year). The OPeNDAP address follows CEDA's pattern
  https://dap.ceda.ac.uk/thredds/dodsC/bodc/gebco/global/gebco_YYYY/ice_surface_elevation/netcdf/GEBCO_YYYY.nc
  (checked for 2026 on 2026-12-13); list the releases at https://dap.ceda.ac.uk/bodc/gebco/global/.
- LAT_MIN: southern edge. The Arctic LMEs reach 49.94 N (LME_boundaries_2014); 49 N leaves a margin.
- Skipped when OUTPUT_PATH already holds the same release and area (OUTPUT_PATH + ".json" records the release, address,
  area and download date); `python GEBCO/gebco_download.py --force` downloads again.
- Cite: GEBCO Bathymetric Compilation Group YYYY (YYYY). The GEBCO_YYYY Grid - a continuous terrain model for oceans
  and land at 15 arc-second intervals. doi (2026): 10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa. Public domain
  (GEBCO terms of use).

Written 2026-12-13 (user decisions: download only the study area, by script; replaced the hand-downloaded global
GeoTIFF tiles merged by GEBCO/GEBCO_prep.ipynb; BENTH-MARC v1 used GEBCO 2025). Split out of GEBCO/GEBCO.ipynb the same
day (user) so that Recovery reads the same grid. Needs xarray + netCDF4 (environment.yml; the netCDF4 wheels include
OPeNDAP).
"""
import argparse
import datetime as dt
import json
import os
import time
from pathlib import Path

import numpy as np
import rasterio
import xarray as xr
from rasterio.transform import from_origin
from rasterio.windows import Window

GEBCO_YEAR = 2026
LAT_MIN = 49.0
OUTPUT_PATH = "GEBCO/gebco_merged.tif"
OPENDAP_URL = None   # None = CEDA's address for GEBCO_YEAR (see above)

CELL = 1 / 240          # 15 arc-seconds
ROWS_PER_REQUEST = 240  # one degree of latitude: 240 x 86,400 int16 = ~41 MB per request


def opendap_url(year):
    return (f"https://dap.ceda.ac.uk/thredds/dodsC/bodc/gebco/global/gebco_{year}/"
            f"ice_surface_elevation/netcdf/GEBCO_{year}.nc")


def download(url, output_path, lat_min, wanted):
    """writes the GeoTIFF; returns the record for the .json (written by main only after the check passed)"""
    ds = xr.open_dataset(url, engine="netcdf4", decode_cf=False)
    lat = ds["lat"].values
    lon = ds["lon"].values
    # The grid must be the regular 15" grid of cell centres, south to north and west to east; otherwise stop
    if not (np.allclose(np.diff(lat), CELL) and np.allclose(np.diff(lon), CELL)
            and np.isclose(lat[0], -90 + CELL / 2) and np.isclose(lon[0], -180 + CELL / 2)):
        raise ValueError(f"{url}: not the expected 15 arc-second grid (lat {lat[0]}..{lat[-1]}, lon {lon[0]}..{lon[-1]})")
    i_min = int(np.floor((lat_min + 90) / CELL + 1e-9))   # first row whose cell lies north of lat_min
    n_rows, n_cols = len(lat) - i_min, len(lon)
    print(f"rows {i_min}..{len(lat) - 1} ({-90 + i_min * CELL:.4f} N - 90 N), {n_rows:,} x {n_cols:,} cells", flush=True)
    tmp_path = output_path.with_name(output_path.stem + "_download.tif")
    profile = {"driver": "GTiff", "height": n_rows, "width": n_cols, "count": 1, "dtype": "int16",
               "nodata": -32768,  # outside the grid; GEBCO values are -11,000..9,000
               "crs": "EPSG:4326", "transform": from_origin(-180.0, 90.0, CELL, CELL),
               "compress": "lzw", "tiled": True, "blockxsize": 512, "blockysize": 512, "BIGTIFF": "IF_SAFER"}
    started = time.time()
    with rasterio.open(tmp_path, "w", **profile) as dst:
        for top in range(len(lat), i_min, -ROWS_PER_REQUEST):          # top = one past the band's northern row
            bottom = max(i_min, top - ROWS_PER_REQUEST)
            for attempt in range(1, 6):
                try:
                    band = ds["elevation"].isel(lat=slice(bottom, top)).values
                    break
                except Exception as error:   # network hiccups: try again, then give up
                    if attempt == 5:
                        raise
                    print(f"rows {bottom}-{top}: {error!r}; retry {attempt}", flush=True)
                    time.sleep(10 * attempt)
            if band.shape != (top - bottom, n_cols):
                raise ValueError(f"rows {bottom}-{top}: got {band.shape}")
            dst.write(band[::-1].astype("int16"), 1, window=Window(0, len(lat) - top, n_cols, top - bottom))
            print(f"{-90 + bottom * CELL:6.2f}-{-90 + top * CELL:6.2f} N done ({time.time() - started:,.0f} s)", flush=True)
    ds.close()
    os.replace(tmp_path, output_path)
    return {**wanted, "downloaded": dt.date.today().isoformat(), "rows": n_rows, "cols": n_cols}


def check(url, output_path, lat_min):
    """Bounds, and a few cells against the OPeNDAP grid itself."""
    with rasterio.open(output_path) as out:
        print(f"{output_path}: bounds {tuple(round(v, 6) for v in out.bounds)}, {out.width:,} x {out.height:,}, {out.dtypes[0]}")
        if not (np.isclose(out.bounds.left, -180) and np.isclose(out.bounds.right, 180) and np.isclose(out.bounds.top, 90)
                and out.bounds.bottom <= lat_min + 1e-9):
            raise ValueError("The grid does not cover 180 W - 180 E, LAT_MIN - 90 N")
        ds = xr.open_dataset(url, engine="netcdf4", decode_cf=False)
        for point_lat, point_lon in [(78.2, 15.6), (71.0, -150.0), (89.99, 0.0), (lat_min + 0.01, 179.99), (60.0, -179.99)]:
            i = int(np.floor((point_lat + 90) / CELL)); j = int(np.floor((point_lon + 180) / CELL))
            # test the cell centre: a point on a cell edge (78.2 N = row edge) may fall into either neighbour
            point_lat, point_lon = -90 + (i + 0.5) * CELL, -180 + (j + 0.5) * CELL
            remote = int(ds["elevation"].isel(lat=i, lon=j).values)
            local = int(next(out.sample([(point_lon, point_lat)]))[0])
            print(f"{point_lat:7.2f} N {point_lon:8.2f} E: OPeNDAP {remote}, GeoTIFF {local}")
            if remote != local:
                raise ValueError("The GeoTIFF does not match the OPeNDAP grid")
        ds.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, default=GEBCO_YEAR, help="GEBCO release")
    parser.add_argument("--lat-min", type=float, default=LAT_MIN, help="southern edge")
    parser.add_argument("--output", default=OUTPUT_PATH)
    parser.add_argument("--url", default=OPENDAP_URL, help="OPeNDAP address (default: CEDA's for --year)")
    parser.add_argument("--force", action="store_true", help="download even if the grid is there")
    args = parser.parse_args()

    os.chdir(next(p for p in [Path.cwd().resolve(), *Path.cwd().resolve().parents] if (p / "run_pipeline.py").exists()))
    output_path = Path(args.output)
    url = args.url or opendap_url(args.year)
    wanted = {"gebco_year": args.year, "opendap_url": url, "lat_min": args.lat_min}
    meta_path = output_path.with_name(output_path.name + ".json")
    if output_path.exists() and meta_path.exists() and not args.force:
        meta = json.loads(meta_path.read_text())
        if all(meta.get(k) == v for k, v in wanted.items()):
            print(f"{output_path} holds GEBCO {meta.get('gebco_year')} from {meta.get('downloaded')} "
                  f"({args.lat_min} - 90 N): not downloaded again (--force downloads)")
            return
        print(f"{output_path} holds GEBCO {meta.get('gebco_year')} ({meta.get('lat_min')} - 90 N): downloading {args.year}")
    print(f"Downloading GEBCO {args.year} from {url}", flush=True)
    if meta_path.exists():
        meta_path.unlink()   # the old record must not survive a failed download or check
    record = download(url, output_path, args.lat_min, wanted)
    check(url, output_path, args.lat_min)
    meta_path.write_text(json.dumps(record, indent=1))
    print(f"{meta_path} written")


if __name__ == "__main__":
    main()
