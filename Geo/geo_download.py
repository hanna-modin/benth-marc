"""Download the seafloor geomorphology layers of BENTH-MARC into Geo/ (ten shapefiles: LAYERS below):
nine that Geo/geo.ipynb makes the categories from, and Abyss for the map in Manuscript/manuscript_figures.ipynb.

Source: Global Seafloor Geomorphic Features Map, Harris, P.T., Macmillan-Lawler, M., Rupp, J. and Baker, E.K. (2014),
Geomorphology of the oceans, Marine Geology 352: 4-24, https://doi.org/10.1016/j.margeo.2014.01.011. The download page
(PAGE) links to one zip file on Dropbox (405 MB, 24 layers, files of 2012-2014; about 1 minute on 2026-12-17).

License: the download page says CC BY 4.0, but Readme.txt in the zip does not allow copying or transfer (both checked
2026-12-17). Because of this contradiction the layers are downloaded and not in git.

One repair: polygon 23441 of Shelf_Classification ("low", 1.3 million km2, the shelf off eastern Siberia) has a ring of a single
point. geopandas stops on it, or loses the whole polygon with on_invalid="ignore" / "fix". The script removes that ring; all
other records stay as published. (The file used until 2026-12-17 was repaired by hand in June 2025.)

run_pipeline.py runs this before geo.ipynb. Layers that are there are not written again (--force writes all).
Usage (repo root):  python Geo/geo_download.py [--folder <output folder>] [--zip <local zip>] [--force]
If the link is gone: download the zip from PAGE and use --zip.

Written 2026-12-17.
"""
import argparse
import hashlib
import os
import struct
import tempfile
import zipfile
from pathlib import Path

import requests

PAGE = "https://bluehabitats.org/?page_id=58"
URL = ("https://www.dropbox.com/scl/fi/mm01uhaa0ohyfitckmru7/global-seafloor-geomorphic-features-map.zip"
       "?rlkey=so36tzk2mfq6344xioq4v92y0&dl=1")
FOLDER = "Geo"
ENDINGS = (".shp", ".shx", ".dbf", ".prj")
# Layers (Abyss: only for the map in manuscript_figures.ipynb) -> MD5 of the .shp and .dbf in the zip, downloaded 2026-12-17
LAYERS = {
    "Shelf": ("db81e4f47002104237d52c5259e3535f", "8903c7aa5271e0884f46a6a49403619e"),
    "Shelf_Classification": ("ed1a1dd7bbf9fb9fd2b2b47c7f359efa", "b4bb3d30837cbb9b23b89b91613dbb6c"),
    "Slope": ("bdd65819b9db6f4c83889a966f3670b1", "d7a193b58f9294e2964b3403e99d333a"),
    "Abyssal_Classification": ("e435ea525a1a3be604114669503d0cbd", "d69d98b75d6f1229cb9e328e78d3b597"),
    "Abyss": ("cbf9ce59ecd1d028d8738799a544a88c", "03be7527d9116b00e3a603d6037943af"),
    "Hadal": ("d57391d66e5e322235011ab4210e61e1", "d0c2e55bcfae8b1d919f2df1e9dc1e79"),
    "Ridges": ("4d035e8a2b51b72179cfd0405404cd52", "be6653882e1198924548b85c21391039"),
    "Spreading_ridges": ("f57a83d7e38669f8677ace4352db825c", "78bcad425fe487347b4f415cd70ee744"),
    "Rift_valleys": ("d990cba622bbe6ba58e15cbbfeb49ff4", "7acd1f0d0b6be4c29b79a2e1176d6a6b"),
    "Seamounts": ("3d717f4fc8043bd8b66b9d48d914247b", "c2944e7200914b69d00058b7132a026d"),
}
REPAIR = "Shelf_Classification"


def md5(data):
    return hashlib.md5(data).hexdigest()


def remove_point_rings(shp, shx):
    """The .shp and .shx without polygon rings of one point; returns them and the numbers of the changed records."""
    new_shp, new_shx, changed = bytearray(shp[:100]), bytearray(shx[:100]), []
    for number in range((len(shx) - 100) // 8):
        offset, length = (2 * v for v in struct.unpack_from(">ii", shx, 100 + 8 * number))   # stored in 16-bit words
        content = shp[offset + 8:offset + 8 + length]
        if struct.unpack_from("<i", content)[0] != 5:
            raise ValueError(f"Record {number} is not a polygon")
        n_parts, n_points = struct.unpack_from("<ii", content, 36)
        starts = [*struct.unpack_from(f"<{n_parts}i", content, 44), n_points]
        rings = [content[44 + 4 * n_parts + 16 * a:44 + 4 * n_parts + 16 * b] for a, b in zip(starts, starts[1:])]
        kept = [ring for ring in rings if len(ring) > 16]
        if len(kept) < len(rings):
            changed.append(number)
            sizes = [len(ring) // 16 for ring in kept]
            content = (content[:36] + struct.pack("<ii", len(kept), sum(sizes))
                       + struct.pack(f"<{len(kept)}i", *(sum(sizes[:i]) for i in range(len(kept)))) + b"".join(kept))
        new_shx += struct.pack(">ii", len(new_shp) // 2, len(content) // 2)
        new_shp += struct.pack(">ii", number + 1, len(content) // 2) + content
    struct.pack_into(">i", new_shp, 24, len(new_shp) // 2)
    return bytes(new_shp), bytes(new_shx), changed


def is_ready(folder, name):
    """The layer is there; Shelf_Classification as published (not repaired) does not count."""
    paths = [folder / (name + ending) for ending in ENDINGS]
    return all(p.exists() for p in paths) and (name != REPAIR or md5(paths[0].read_bytes()) != LAYERS[name][0])


def write_layer(archive, name, folder):
    files = {ending: archive.read(name + ending) for ending in ENDINGS}
    if (md5(files[".shp"]), md5(files[".dbf"])) != LAYERS[name]:
        raise ValueError(f"{name} in the zip is not the version of 2026-12-17: compare it before using it, then update LAYERS.")
    if name == REPAIR:
        files[".shp"], files[".shx"], changed = remove_point_rings(files[".shp"], files[".shx"])
        if changed != [23441]:
            raise ValueError(f"{name}: expected to repair polygon 23441, repaired {changed}")
    for ending in (".sbn", ".sbx", ".qix", ".cpg"):   # index and encoding files of an older copy
        (folder / (name + ending)).unlink(missing_ok=True)
    for ending, data in files.items():
        (folder / (name + ending)).write_bytes(data)
    print(f"{folder / name}.shp written" + (" (polygon 23441 repaired)" if name == REPAIR else ""))


def download(path):
    print(f"Downloading {URL} (405 MB)", flush=True)
    hint = f"Download the zip from {PAGE} and run: python Geo/geo_download.py --zip <file>"
    try:
        with requests.get(URL, stream=True, timeout=120) as response:
            response.raise_for_status()
            with open(path, "wb") as handle:
                for chunk in response.iter_content(1 << 20):
                    handle.write(chunk)
    except requests.RequestException as error:
        raise RuntimeError(f"The download failed ({error}). {hint}") from error
    if not zipfile.is_zipfile(path):   # Dropbox answers with a web page when a link is gone
        raise RuntimeError(f"The link does not give a complete zip file. {hint}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", default=FOLDER, help="output folder")
    parser.add_argument("--zip", help="local copy of the zip instead of the download")
    parser.add_argument("--force", action="store_true", help="write all layers even if they are there")
    args = parser.parse_args()
    local_zip = Path(args.zip).resolve() if args.zip else None

    os.chdir(next(p for p in Path(__file__).resolve().parents if (p / "run_pipeline.py").exists()))
    folder = Path(args.folder)
    todo = [name for name in LAYERS if args.force or not is_ready(folder, name)]
    if not todo:
        print(f"The {len(LAYERS)} geomorphology layers are in {folder}: not downloaded again (--force downloads)")
        return
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        path = local_zip or Path(temp) / "geomorphology.zip"
        if not local_zip:
            download(path)
        with zipfile.ZipFile(path) as archive:
            for name in todo:
                write_layer(archive, name, folder)


if __name__ == "__main__":
    main()
