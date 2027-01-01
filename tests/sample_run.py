"""Test run of the pipeline on a small sample (steps 3 to 24), in a folder of its own (added 2026-12-17).

    python tests/sample_run.py            # make the sample, run the pipeline on it, check the result
    python tests/sample_run.py --to 20    # only up to a step

Use it after changing code and before a real run. Everything happens in logs/sample_run/ (not in git): the code and the manual files
are copied there, so nothing in the repository is changed. Needs the harvest files, as step 3 does.

The sample: all records of the datasets that the code, the corrections or the decided pairs of the deduplication name (their rules stop
when they match nothing; both datasets of a pair are needed to find what they share) and of the small datasets (SMALL records or fewer), the single records named in Corrections/ and a few of every taxon decided in the taxon filter review; from named datasets larger than LARGE, the records at SHARE of the positions, except copies of
CRITTERBASE datasets, which are compared with the original. CRITTERBASE and OGSL are used whole. The sample is the same every time, so
two runs can be compared.

Checks at the end: every step ran; the final file is not empty, its IDs are unique and the main columns are filled. When an earlier sample run
is there, the final files are compared (tests/compare_parquet.py): after a change that should not change the data they must be identical.
A pass means that the steps work together. It does not prove that the data are right.

A stop for a decision (new taxon, dataset, ...) is the same stop as in the real run: decide it in the repository first.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_parquet import compare  # noqa: E402

SAMPLE = ROOT / "logs" / "sample_run"
PREVIOUS = ROOT / "logs" / "sample_run_previous_final.parquet"
SMALL, LARGE, SHARE = 200, 35_000, 0.05
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
NOT_COPIED = ("Manuscript/", "Figures/", "OBIS/harvest_", "GBIF/harvest_2", "Version1/", "Zenodo", "logs/")
# inputs that are not in git
EXTRA = ["OGSL/DwC_ulaval_biome_amd_v1/*.csv", "GEBCO/gebco_merged.tif*", "Spatial_checks/coastline_GSHHG.parquet", "LME_boundaries_2014/LME_2013_*", "Geo/*.shp", "Geo/*.shx",
         "Geo/*.dbf", "Geo/*.prj", "Geo/*.cpg", "GBIF/datasets_GBIF.parquet", "OBIS/datasets_OBIS.parquet", "Validate_nomenclature/*.rds",
         "GBIF/harvest_west.txt", "GBIF/harvest_east.txt", "OBIS/harvest_date.txt"]


def copy_repository():
    """The files that git knows (or would add), and EXTRA."""
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    files = [f for f in listed.decode("utf-8").split("\0") if f and not f.startswith(NOT_COPIED)]
    files += [p.relative_to(ROOT).as_posix() for pattern in EXTRA for p in ROOT.glob(pattern)]
    for file in set(files):
        if (ROOT / file).is_file():
            (SAMPLE / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / file, SAMPLE / file)


def named_datasets():
    """GBIF/OBIS keys written in the code (notebooks, scripts), in the corrections file, in the curator's own copy pairs and (since 2026-12-27)
    in the pairs decided "duplicate" for the record stage of step 20, and (since 2026-12-29) in the datasets decided for its event stage."""
    corrections = pd.read_excel(ROOT / "Corrections" / "record_corrections_manual.xlsx", dtype=str)
    pairs = pd.read_excel(ROOT / "Deduplicate" / "duplicate_pairs_manual.xlsx", sheet_name="extra_pairs", dtype=str)
    shared = pd.read_excel(ROOT / "Deduplicate" / "shared_records_manual.xlsx", sheet_name="pairs", dtype=str)
    shared = shared.loc[shared["decision"].eq("duplicate"), ["copy_a", "copy_b"]]
    events = pd.read_excel(ROOT / "Deduplicate" / "repeated_events_manual.xlsx", sheet_name="datasets", dtype=str)[["copy"]]
    keys = set(UUID.findall(corrections.to_csv() + pairs.to_csv() + shared.to_csv() + events.to_csv()))
    for path in [*SAMPLE.rglob("*.py"), *SAMPLE.rglob("*.ipynb")]:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".ipynb":
            text = "\n".join("".join(cell["source"]) for cell in json.loads(text)["cells"] if cell["cell_type"] == "code")
        keys |= set(UUID.findall(text))
    return keys


def copies_of_critterbase():
    """OBIS/GBIF copies of CRITTERBASE datasets: whole, as CRITTERBASE is, because Recovery and the deduplication compare the two."""
    titles = pd.read_excel(ROOT / "Deduplicate" / "duplicate_pairs_manual.xlsx", sheet_name="titles", dtype=str)
    copies = titles["copies"].dropna()
    return set(UUID.findall("\n".join(copies[copies.str.contains("CRITTERBASE|", regex=False)])))


def named_records(source, key, names, ids):
    """Records that Corrections/ names: by dataset and name (the corrections stop when they match nothing) or by record ID."""
    corrections = pd.read_excel(ROOT / "Corrections" / "record_corrections_manual.xlsx", dtype=str).dropna(subset=["verbatimScientificName"])
    removals = pd.read_excel(ROOT / "Corrections" / "record_removals_manual.xlsx", sheet_name="removals", dtype=str)
    wanted = set(zip(corrections["datasetKey"], corrections["verbatimScientificName"].str.strip()))
    by_name = [pair in wanted for pair in zip(key, names.astype("string").str.strip().fillna(""))]
    return pd.Series(by_name, index=key.index) | ids.isin(set(removals.loc[removals["sourceDatabase"].eq(source), "sourceID"]))


def reviewed_taxa(data):
    """Up to 3 records of every taxon that the curator decided in the taxon filter review (step 12): without a record in the data, the
    same taxon gets another kind of problem there, which has no decision (found 2026-12-27: Calamyzas)."""
    review = pd.read_excel(ROOT / "Filters" / "taxon_filter_manual.xlsx", sheet_name="review", dtype=str)
    names = set(review.loc[review["decision"].notna(), "name"].dropna().str.strip())
    columns = [c for c in ("class", "order", "family", "genus", "species", "scientificName") if c in data]
    take = pd.Series(False, index=data.index)
    for column in columns:
        values = data[column].astype("string")
        hit = values.isin(names).fillna(False).astype(bool)
        take |= hit & values[hit].groupby(values[hit]).cumcount().reindex(data.index).lt(3)
    return take


def sample_harvest(source, dataset_column, id_column, named, whole):
    """Writes the sample of <source>/merged_<source>.parquet; returns its record IDs."""
    path = f"{source}/merged_{source}.parquet"
    data = pd.read_parquet(ROOT / path)
    key = data[dataset_column].astype(str)
    size = key.map(key.value_counts())
    # by position, so that the OBIS and the GBIF copy of a dataset keep the same stations
    position = pd.util.hash_array((data["decimalLatitude"].round(3).astype(str) + "|" + data["decimalLongitude"].round(3).astype(str)).to_numpy(object))
    take = size.le(SMALL) | key.isin(whole) | (key.isin(named) & (size.le(LARGE) | (position % 1000 < SHARE * 1000)))
    name = "originalScientificName" if source == "OBIS" else "verbatimScientificName"
    take |= named_records(source, key, data[name], data[id_column].astype(str)) | reviewed_taxa(data)
    data = data[take.to_numpy(bool)]
    data.to_parquet(SAMPLE / path, index=False)
    listed = pd.read_parquet(ROOT / source / f"datasets_{source}.parquet")
    listed_key = next(c for c in listed.columns if listed[c].astype(str).isin(set(key)).any())
    listed[listed[listed_key].astype(str).isin(set(data[dataset_column].astype(str)))].to_parquet(SAMPLE / source / f"datasets_{source}.parquet", index=False)
    print(f"{source}: {len(data):,} records of {data[dataset_column].nunique():,} datasets")
    return set(data[id_column].astype(str))


def sample_text(source, target, ids):
    """The lines of a GBIF text file whose first column (the record ID) is in ids."""
    target.parent.mkdir(parents=True, exist_ok=True)
    wanted = {i.encode() for i in ids}
    with open(source, "rb") as old, open(target, "wb") as new:
        new.write(old.readline())
        new.writelines(line for line in old if line.split(b"\t", 1)[0] in wanted)


def sample_occurrences(ids):
    """The OBIS harvest files, only the columns that steps 12 (taxa) and 20 (catalogue numbers) read: the sample's records, and one record of
    every other taxon, because step 12 stops on taxon rules that match nothing in the download."""
    columns = ["id", "dataset_id", "catalogNumber", "aphiaID", "class", "order", "family", "genus", "scientificName"]
    for side in ("west", "east"):
        file = f"OBIS/occurrences_{side}.parquet"
        data = pd.read_parquet(ROOT / file, columns=columns)
        sampled = data["id"].astype(str).isin(ids)
        data[sampled | ~data.duplicated(columns[3:])].to_parquet(SAMPLE / file, index=False)


def make_sample():
    if SAMPLE.exists():
        final = SAMPLE / "Final" / "merged_all_final.parquet"
        if final.exists():
            final.replace(PREVIOUS)
        shutil.rmtree(SAMPLE)
    SAMPLE.mkdir(parents=True)
    copy_repository()
    named, whole = named_datasets(), copies_of_critterbase()
    obis = sample_harvest("OBIS", "dataset_id", "id", named, whole)
    mof = pd.read_parquet(ROOT / "OBIS" / "mof_OBIS.parquet")
    mof[mof["id"].astype(str).isin(obis)].to_parquet(SAMPLE / "OBIS" / "mof_OBIS.parquet", index=False)
    sample_occurrences(obis)
    gbif = sample_harvest("GBIF", "datasetKey", "gbifID", named, whole)
    for side in ("west", "east"):
        folder = Path("GBIF") / f"{side}_data"
        for file in [folder / "verbatim.txt", *[p.relative_to(ROOT) for p in (ROOT / folder / "verbatim").glob("*measurementorfact.txt")]]:
            sample_text(ROOT / file, SAMPLE / file, gbif)


def check_final():
    """Problems of the final file, as text (empty list = none)."""
    path = SAMPLE / "Final" / "merged_all_final.parquet"
    if not path.exists():
        return ["no final file"]
    data = pd.read_parquet(path)
    problems = [] if len(data) else ["final file is empty"]
    if data["benthmarcID"].duplicated().any():
        problems.append("benthmarcID is not unique")
    for column in ["benthmarcID", "sourceDatabase", "datasetKey", "datasetTitle", "datasetID", "decimalLatitudeStart", "decimalLongitudeStart", "largeMarineEcosystem",
                   "aphiaID", "acceptedAphiaID", "acceptedNameUsage", "phylum", "license"]:
        missing = int(data[column].isna().sum()) if column in data else len(data)
        if missing:
            problems.append(f"{column}: {missing:,} records without a value")
    absent = {"CRITTERBASE", "GBIF", "OBIS", "OGSL"} - set(data["sourceDatabase"])
    if absent:
        problems.append(f"no records from {sorted(absent)}")
    print(f"Final file of the sample: {len(data):,} records, {data['datasetKey'].nunique():,} datasets, {data.shape[1]} columns")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--to", type=int, default=24, help="last step")
    args = parser.parse_args()
    # UTF-8 also when the output goes to a file (2026-12-22: the comparison stopped at 'ę' in the Windows code page)
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    started = time.time()
    make_sample()
    result = subprocess.run([sys.executable, "run_pipeline.py", "--from", "3", "--to", str(args.to)], cwd=SAMPLE)
    if result.returncode:
        print(f"\nSAMPLE RUN STOPPED (logs: {SAMPLE / 'logs'})")
        return 1
    problems = check_final() if args.to == 24 else []
    print("\n".join(["\nPROBLEMS:", *problems]) if problems else f"\nSAMPLE RUN PASSED ({(time.time() - started) / 60:.0f} min)")
    if args.to == 24 and PREVIOUS.exists():
        print("\nCompared with the previous sample run:")
        compare(PREVIOUS, SAMPLE / "Final" / "merged_all_final.parquet")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
