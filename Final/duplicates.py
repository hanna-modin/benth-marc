"""Duplicates in the published files (user decision 2026-12-15), used by Final/final.ipynb.

- Final/duplicates.parquet: one row per record that deduplication removed (Deduplicate/duplicates.parquet), limited to
  duplicates of records (or, for removed records without a matching record, of datasets) that are in the final file.
- Column duplicateDatasets of Final/datasets.xlsx: per dataset, the datasets its duplicates came from, built from that
  table, so it always agrees with it.
"""
import pandas as pd

TABLE_PATH = "Deduplicate/duplicates.parquet"
OUTPUT_PATH = "Final/duplicates.parquet"
OGSL_KEY = "AmdBenthos"      # Final/final.ipynb gives all OGSL records this key (cruise keys before)
EXCEL_CELL_LIMIT = 32767


def final_dataset_keys(text: pd.Series) -> pd.Series:
    """duplicateRecords with the final dataset key for OGSL records"""
    return text.astype("string").str.replace(r"(^|\| )OGSL:[^:|]+:", rf"\g<1>OGSL:{OGSL_KEY}:", regex=True)


def final_duplicates(final_df: pd.DataFrame, path=TABLE_PATH) -> pd.DataFrame:
    """Deduplicate's table, limited to duplicates of what is in final_df (sourceDatabase, datasetKey, sourceID)"""
    table = pd.read_parquet(path)
    for side in ("removed", "kept"):
        ogsl = table[f"{side}SourceDatabase"].eq("OGSL").fillna(False)
        table.loc[ogsl, f"{side}DatasetKey"] = OGSL_KEY
    datasets = set(zip(final_df["sourceDatabase"].astype(str), final_df["datasetKey"].astype(str)))
    records = pd.MultiIndex.from_arrays([final_df[c].astype(str) for c in ("sourceDatabase", "datasetKey", "sourceID")])
    kept = pd.MultiIndex.from_arrays([table[c].astype(str) for c in ("keptSourceDatabase", "keptDatasetKey", "keptSourceID")])
    in_dataset = pd.Series(list(zip(table["keptSourceDatabase"].astype(str), table["keptDatasetKey"].astype(str))),
                           index=table.index).isin(datasets)
    matched = table["keptSourceID"].notna()
    table = table[(matched & kept.isin(records)) | (~matched & in_dataset)].reset_index(drop=True)
    return table


def duplicate_datasets(table: pd.DataFrame) -> pd.Series:
    """datasetKey -> text: "<sourceDatabase>:<datasetKey> (copy of the dataset: n records, m matched)" or
    "... (same stations: n records)" or, since 2026-12-27, "... (same records: n records)" (Deduplicate/dedup_records.py; also when
    a duplicate of another kind was joined to this dataset by that stage), separated by " | ", whole copies first, then by number"""
    whole = table["stage"].eq("copy of a dataset") & table["via"].isna()
    shared = table["stage"].eq("same record") | table["confidence"].str.contains("; then: same record", regex=False, na=False)
    t = pd.DataFrame({"kept": table["keptDatasetKey"], "whole": whole, "shared": shared & ~whole, "matched": table["keptSourceID"].notna(),
                      "removed": table["removedSourceDatabase"] + ":" + table["removedDatasetKey"]})
    g = t.groupby(["kept", "whole", "shared", "removed"]).agg(n=("matched", "size"), m=("matched", "sum")).reset_index()
    g = g.sort_values(["kept", "whole", "n"], ascending=[True, False, False])
    g["text"] = [f"{r.removed} (copy of the dataset: {r.n:,} records, {r.m:,} matched)" if r.whole
                 else f"{r.removed} (same {'records' if r.shared else 'stations'}: {r.n:,} records)" for r in g.itertuples()]
    out = g.groupby("kept", sort=False)["text"].agg(" | ".join)
    if len(out) and out.str.len().max() > EXCEL_CELL_LIMIT:
        raise ValueError(f"duplicateDatasets longer than an Excel cell: {out.index[out.str.len() > EXCEL_CELL_LIMIT].tolist()}")
    return out
