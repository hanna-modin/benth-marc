"""The CC BY version of BENTH-MARC: only the records with a licence that allows commercial use (added 2026-12-31).

    python Final/cc_by_version.py            # make the version in logs/cc_by_run/, check it against Final/merged_all_final.parquet
    python Final/cc_by_version.py --save     # the same, then copy the results to Final/CC_BY/
    python Final/cc_by_version.py --check    # only compare an existing logs/cc_by_run/ again

Run it after the whole pipeline: it starts from the file of step 19 (Spatial_checks/merged_all_positions_checked.parquet).

User decisions 2026-12-30 and 2026-12-31: BENTH-MARC is published twice, CC BY-NC with all datasets and CC BY with the freer ones only. The records
with a non-commercial licence (NC) are taken out BEFORE the deduplication, and the steps from there to the end are run a second time.
Leaving them out of the final file would not be the same: a freer record that was removed as the duplicate of a kept non-commercial one
(sheet pairs or titles, column keep) would be in neither version.

Non-commercial = the licence of the dataset (Deduplicate/dataset_licenses.py) or of the record itself (Final/record_rights.py). Licences that ask only
for attribution stay (CC BY, OGL Canada). Datasets without a known licence stay here and are judged at the end by the licence that step 24 gives them:
the check fails when a record of the result has an NC licence.

Everything happens in logs/cc_by_run/ (not in git): the code, the manual files and the inputs are copied there, so nothing in the repository changes.
New rows that a step writes into a manual file stay there too: a stop for a decision has to be decided in the repository first.
benthmarcID is made of the source and its record ID, so a record has the same ID in both versions.
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "Final"), str(ROOT / "Deduplicate")]
RUN = ROOT / "logs" / "cc_by_run"
SAVE = ROOT / "Final" / "CC_BY"
FIRST = "Deduplicate/deduplicate.ipynb"
START_FILE = "Spatial_checks/merged_all_positions_checked.parquet"      # written by step 19, read by FIRST
FINAL = "Final/merged_all_final.parquet"
NOT_COPIED = ("Manuscript/", "Figures/", "OBIS/harvest_", "GBIF/harvest_", "Final/harvest_", "Version1/", "Zenodo", "logs/", "tests/")
# inputs of the steps from FIRST on that are not in git
INPUTS = ["Datasets/datasets_GBIF_OBIS.xlsx", "GBIF/datasets_GBIF.parquet", "GBIF/merged_GBIF.parquet", "OBIS/datasets_OBIS.parquet", "OBIS/merged_OBIS.parquet",
          "OBIS/occurrences_*.parquet", "GEBCO/gebco_merged.tif*", "LME_boundaries_2014/LME_2013_*", "Geo/*.shp", "Geo/*.shx", "Geo/*.dbf", "Geo/*.prj", "Geo/*.cpg",
          "Final/dataset_metadata_cache.json", "Final/*.csv", "Final/*.txt", "GBIF/harvest_west.txt", "GBIF/harvest_east.txt", "OBIS/harvest_date.txt"]
RESULTS = [FINAL, "Final/datasets.xlsx", "Final/duplicates.parquet", "Final/all_stations.parquet", "Final/column_coverage.csv", "Final/LME/*.csv"]
# decided pairs of datasets, columns copy_a and copy_b: step 20 stops (extra_pairs) or warns (pairs) when one of the two is not in the data
PAIR_SHEETS = [("Deduplicate/duplicate_pairs_manual.xlsx", "extra_pairs"), ("Deduplicate/shared_records_manual.xlsx", "pairs")]
FLAGS = ["flagged", "flaggedComment", "flagCategories"]


def noncommercial_text(text):
    """True if a record's licence text is non-commercial. Step 24 knows only the licences of the records that are left there; here the duplicates have
    theirs too, e.g. "(CC-BY NC) 4.0". A text that step 24 does not know counts as NC when it says so, else the script stops."""
    from record_rights import conditions, record_license
    try:
        return "NC" in conditions(record_license(text))
    except ValueError:
        if re.search(r"\bNC\b|non-?\s?commercial", text, re.I):
            print(f"licence text of records read as non-commercial: '{text}'")
            return True
        raise


def is_noncommercial(data):
    """True for the records whose dataset or own licence is non-commercial."""
    from dataset_licenses import noncommercial_copies
    from record_rights import RECORD_FILES
    source, source_id = data["sourceDatabase"].astype("string").str.strip(), data["sourceID"].astype("string").str.strip()
    copy = source + "|" + data["datasetKey"].astype("string").str.strip()
    licences = noncommercial_copies(copy.dropna().unique())
    unknown = sorted(k for k, nc in licences.items() if nc is None)
    if unknown:
        print(f"licence not known before step 24, kept until then: {', '.join(unknown)}")
    by_dataset = copy.map({k: nc is True for k, nc in licences.items()}).fillna(False).astype(bool)
    by_record = pd.Series(False, index=data.index)
    for database, (path, id_column) in RECORD_FILES.items():
        records = pd.read_parquet(ROOT / path, columns=[id_column, "license"])
        records[id_column] = records[id_column].astype("string").str.strip()
        records = records[records[id_column].isin(set(source_id[source.eq(database).fillna(False)]))]
        text = records["license"].astype("string").str.strip().replace("", pd.NA)
        nc = text.map({t: noncommercial_text(t) for t in text.dropna().unique()}).fillna(False).astype(bool)
        by_record |= source.eq(database).fillna(False) & source_id.isin(set(records.loc[nc, id_column]))
    print(f"{len(data):,} records after step 19; non-commercial: {int(by_dataset.sum()):,} by the dataset's licence ({copy[by_dataset].nunique()} datasets), "
          f"{int((by_record & ~by_dataset).sum()):,} more by their own")
    return by_dataset | by_record


def drop_pairs(folder, gone):
    """Takes the pairs with a dataset that is not in this version (gone: sourceDatabase|datasetKey) out of the manual files IN folder, never in the
    repository: with one of the two left there is nothing to compare."""
    for file, name in PAIR_SHEETS:
        book = openpyxl.load_workbook(folder / file)
        sheet = book[name]
        columns = {cell.value: cell.column for cell in sheet[1]}
        rows = [r for r in range(2, sheet.max_row + 1)
                if {str(sheet.cell(r, columns[c]).value).strip() for c in ("copy_a", "copy_b")} & gone]
        for r in reversed(rows):
            sheet.delete_rows(r)
        book.save(folder / file)
        print(f"{file}, sheet {name}: {len(rows)} pairs with a non-commercial dataset not used")


def make_folder():
    data = pd.read_parquet(ROOT / START_FILE)
    keep = ~is_noncommercial(data)          # first: it can stop on a licence it does not know
    copy = data["sourceDatabase"].astype("string").str.strip() + "|" + data["datasetKey"].astype("string").str.strip()
    gone = set(copy.dropna().unique()) - set(copy[keep].dropna().unique())
    if RUN.exists():
        shutil.rmtree(RUN)
    RUN.mkdir(parents=True)
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    files = {f for f in listed.decode("utf-8").split("\0") if f and not f.startswith(NOT_COPIED)}
    files |= {p.relative_to(ROOT).as_posix() for pattern in INPUTS for p in ROOT.glob(pattern)}
    files.discard("Final/flag_comments_last_run.csv")       # the comments of the whole version: here they would only give warnings
    for file in sorted(files):
        if (ROOT / file).is_file():
            (RUN / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / file, RUN / file)
    (RUN / START_FILE).parent.mkdir(parents=True, exist_ok=True)
    drop_pairs(RUN, gone)
    data[keep].reset_index(drop=True).to_parquet(RUN / START_FILE, index=False)
    print(f"{int(keep.sum()):,} records go into the CC BY version's deduplication")


def check():
    """Compares the version with the records of the whole version that are not non-commercial. Returns the problems, as text."""
    whole, free = pd.read_parquet(ROOT / FINAL), pd.read_parquet(RUN / FINAL)
    problems = []
    nc = free["license"].astype("string").str.split("-").map(lambda parts: "NC" in parts if isinstance(parts, list) else True).astype(bool)
    if nc.any():
        problems.append(f"{int(nc.sum()):,} records with a non-commercial licence or none: {free.loc[nc, 'datasetKey'].value_counts().head(5).to_dict()}")
    if free["benthmarcID"].duplicated().any():
        problems.append("benthmarcID is not unique")
    if list(whole.columns) != list(free.columns):
        problems.append(f"other columns than the whole version: {sorted(set(whole.columns) ^ set(free.columns))}")
    whole_nc = whole["license"].astype("string").str.split("-").map(lambda parts: "NC" in parts).astype(bool)
    left = whole[~whole_nc].set_index("benthmarcID")
    free = free.set_index("benthmarcID")
    lost, more = left.loc[~left.index.isin(free.index)], free.loc[~free.index.isin(left.index)]
    print(f"\nwhole version {len(whole):,} records, {int(whole_nc.sum()):,} of them non-commercial -> {len(left):,}; CC BY version {len(free):,} records, "
          f"{free['datasetKey'].nunique()} datasets")
    links = pd.read_parquet(ROOT / "Final" / "duplicates.parquet", columns=["removedSourceDatabase", "removedSourceID", "keptSourceDatabase", "keptSourceID"]).astype("string")
    kept_nc = set(whole.loc[whole_nc, "sourceDatabase"].astype("string") + "|" + whole.loc[whole_nc, "sourceID"].astype("string"))
    links = links[(links["keptSourceDatabase"] + "|" + links["keptSourceID"]).isin(kept_nc)]
    replaced = set(links["removedSourceDatabase"] + "|" + links["removedSourceID"])
    explained = (more["sourceDatabase"].astype("string") + "|" + more["sourceID"].astype("string")).isin(replaced)
    print(f"only in the CC BY version: {len(more):,}, {int(explained.sum()):,} of them duplicates of a non-commercial record that is in the whole version")
    print(f"only in the whole version (freer licence, but not in the CC BY version): {len(lost):,}")
    for name, rows in (("only in the CC BY version", more), ("only in the whole version", lost)):
        if len(rows):
            print(f"\n{name}:\n" + rows.groupby(["sourceDatabase", "datasetKey", "datasetTitle"], observed=True).size().sort_values(ascending=False).head(12).to_string())
    same = left.index.intersection(free.index)
    a, b = left.loc[same], free.loc[same]
    differ = {}
    for column in [c for c in left.columns if c in free.columns]:
        x, y = a[column], b[column]
        n = int((~(x.eq(y).fillna(False).astype(bool) | (x.isna() & y.isna()))).sum())
        if n:
            differ[column] = n
    print(f"\n{len(same):,} records in both; columns with other values: {differ or 'none'}")
    if set(differ) - set(FLAGS):
        print("(other values than flags: a record filled from another duplicate, or the list of its duplicates)")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", action="store_true", help="copy the results to Final/CC_BY/ when the check finds no problem")
    parser.add_argument("--check", action="store_true", help="only compare the existing result")
    parser.add_argument("--make-folder", action="store_true", help="only make logs/cc_by_run/ (the first part of a normal run)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    if args.make_folder:
        make_folder()
        return 0
    started = time.time()
    if not args.check:
        from run_pipeline import STEPS
        first = [step for step, _ in STEPS].index(FIRST) + 1
        # in a process of its own: its memory (9 GB) is free again before the pipeline starts
        if subprocess.run([sys.executable, str(Path(__file__).resolve()), "--make-folder"]).returncode:
            print("\nCC BY VERSION STOPPED: its folder could not be made")
            return 1
        if subprocess.run([sys.executable, "run_pipeline.py", "--from", str(first)], cwd=RUN).returncode:
            print(f"\nCC BY VERSION STOPPED (logs: {RUN / 'logs'})")
            return 1
    problems = check()
    if problems:
        print("\n".join(["\nPROBLEMS:", *problems]))
        return 1
    print(f"\nCC BY VERSION READY in {RUN.relative_to(ROOT).as_posix()}/Final ({(time.time() - started) / 60:.0f} min)")
    if args.save:
        for pattern in RESULTS:
            for file in RUN.glob(pattern):
                target = SAVE / file.relative_to(RUN / "Final")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(file, target)
        print(f"Saved in {SAVE.relative_to(ROOT).as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
