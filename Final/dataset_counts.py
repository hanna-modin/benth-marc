"""Records per dataset after each step of the pipeline, and compared with earlier versions (added 2026-12-17).

Writes Final/records_per_dataset.xlsx (run by run_pipeline.py after the last step):
  steps      one row per dataset, one column per step: where a dataset loses its records
  compared   records in this version and in the versions of Final/records_per_dataset_reference.csv, largest change first
The csv is small and in git, so a comparison also works on a fresh clone.

    python Final/dataset_counts.py                                              # writes the table
    python Final/dataset_counts.py --add-reference "v2" Final/merged_all_final.parquet   # at a release: remember its numbers
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Filters"))
from low_resolution_review import final_dataset_key  # noqa: E402

REFERENCE = ROOT / "Final" / "records_per_dataset_reference.csv"
OUTPUT = ROOT / "Final" / "records_per_dataset.xlsx"
STEPS = [   # (column, file(s) written by the step)
    ("harvest, after its filters", ["GBIF/gbif_final.parquet", "OBIS/obis_final.parquet", "CB/cb_final.parquet", "OGSL/ogsl_final.parquet"]),
    ("9 merge (datasets, names removed)", ["All_data/merged_all.parquet"]),
    ("13 taxon filter", ["Filters/merged_all_filtered.parquet"]),
    ("17 gear, low resolution, medusae", ["Gear/merged_all_gear.parquet"]),   # low resolution, medusae: step 13 until 2026-12-18
    ("18 absences", ["Filters/merged_all_no_absences.parquet"]),
    ("19 positions (country, land)", ["Spatial_checks/merged_all_positions_checked.parquet"]),   # steps 13 and 20 until 2026-12-27
    ("20 duplicates", ["Deduplicate/merged_all_deduplicated.parquet"]),
    ("21 LME", ["LME_boundaries_2014/merged_all_lme.parquet"]),
    ("final", ["Final/merged_all_final.parquet"]),
]
INDEX = ["sourceDatabase", "datasetKey"]


def count(files):
    """Records per sourceDatabase and (final) datasetKey."""
    data = pd.concat([pd.read_parquet(ROOT / file, columns=INDEX) for file in files], ignore_index=True)
    data["datasetKey"] = final_dataset_key(data).astype("string").str.strip()
    data["sourceDatabase"] = data["sourceDatabase"].astype("string")
    return data.groupby(INDEX).size()


def titles():
    """Dataset titles: the dataset list of the harvests, then the final table."""
    listed = pd.read_excel(ROOT / "Datasets" / "datasets_GBIF_OBIS.xlsx", usecols=["datasetKey", "title"]).dropna()
    final = pd.read_parquet(ROOT / STEPS[-1][1][0], columns=["datasetKey", "datasetTitle"]).dropna().drop_duplicates("datasetKey")
    return {**dict(zip(listed["datasetKey"].astype(str), listed["title"])), **dict(zip(final["datasetKey"].astype(str), final["datasetTitle"]))}


def add_reference(name, file):
    new = count([file]).rename(name)
    if REFERENCE.exists():
        new = pd.read_csv(REFERENCE).set_index(INDEX).drop(columns=name, errors="ignore").join(new, how="outer")
    new.fillna(0).astype(int).reset_index().sort_values(INDEX).to_csv(REFERENCE, index=False)
    print(f"{REFERENCE.relative_to(ROOT).as_posix()}: {name} added ({count([file]).sum():,} records)")


def main():
    title = titles()
    # the CC BY version (Final/cc_by_version.py) starts at step 20 and has no files of the steps before
    there = [(name, files) for name, files in STEPS if all((ROOT / file).exists() for file in files)]
    steps = pd.concat({name: count(files) for name, files in there}, axis=1).fillna(0).astype(int).reset_index()
    steps.insert(2, "title", steps["datasetKey"].map(title))
    steps = steps.sort_values(there[0][0], ascending=False)
    sheets = {"steps": steps}
    if REFERENCE.exists():
        now = steps.set_index(INDEX)["final"].rename("this version")
        old = pd.read_csv(REFERENCE, dtype={c: "string" for c in INDEX}).set_index(INDEX)
        compared = old.join(now, how="outer").fillna(0).astype(int).reset_index()
        compared = compared[compared.drop(columns=INDEX).sum(axis=1).gt(0)]
        compared.insert(2, "title", compared["datasetKey"].map(title))
        for name in old.columns:
            compared[f"change since {name}"] = compared["this version"] - compared[name]
        last = f"change since {old.columns[-1]}"
        sheets["compared"] = compared.sort_values(last, key=abs, ascending=False)
        print(f"Largest changes since {old.columns[-1]} ({old[old.columns[-1]].sum():,} -> {now.sum():,} records):")
        print(sheets["compared"][["sourceDatabase", "datasetKey", "title", last]].head(15).to_string(index=False, max_colwidth=60))
    sheets["readme"] = pd.DataFrame({"sheet": ["steps", "steps", "compared"], "what": [
        "Records of the dataset left after each step; the number in a column name is the step in python run_pipeline.py --list.",
        "A dataset that falls to 0 at 19 duplicates is a copy of another dataset that was kept (Final/datasets.xlsx, duplicateDatasets).",
        "Records in this version and in the versions of Final/records_per_dataset_reference.csv; a copy that moved between OBIS and GBIF has two rows."]})
    with pd.ExcelWriter(OUTPUT, engine="openpyxl") as writer:
        for name, table in sheets.items():
            table.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "A2"
            for cells in sheet.iter_cols(max_row=1):
                cells[0].alignment = Alignment(wrap_text=True)
                sheet.column_dimensions[cells[0].column_letter].width = {"title": 60, "datasetKey": 38, "what": 110}.get(cells[0].value, 15)
    print(f"Saved: {OUTPUT.relative_to(ROOT).as_posix()} ({len(steps):,} datasets)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--add-reference", nargs=2, metavar=("NAME", "FILE"))
    args = parser.parse_args()
    if args.add_reference:
        add_reference(args.add_reference[0], Path(args.add_reference[1]).resolve())
    else:
        main()
