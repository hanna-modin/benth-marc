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
    a duplicate of another kind was joined to this dataset by that stage), separated by " | ", whole copies first, then by number.
    Since 2026-12-29 also "... (repeated events of this dataset: n records)": Deduplicate/dedup_events.py; a copy's record that was
    matched with such a repeated record still counts as part of the copy. Since 2027-01-01 also "... (other parts of the same specimens in this
    dataset: n records)": Deduplicate/dedup_records.py, SPECIMEN_PARTS"""
    # how a duplicate reached its kept record; "same event" and "same specimen" steps stay inside the kept dataset
    steps = table["confidence"].astype("string").fillna("").str.split("; then: ", regex=False)
    later = steps.map(lambda s: [x for x in s[1:] if not x.startswith(("same event", "same specimen"))])
    direct = later.map(len).eq(0)
    whole = table["stage"].eq("copy of a dataset") & direct
    itself = table["stage"].eq("same event") & direct
    parts = table["stage"].eq("same specimen") & direct
    shared = table["stage"].eq("same record") | later.map(lambda s: any(x.startswith("same record") for x in s))
    kind = pd.Series("stations", index=table.index).mask(shared, "records").mask(itself, "events").mask(parts, "specimens").mask(whole, "copy")
    t = pd.DataFrame({"kept": table["keptDatasetKey"], "whole": whole, "kind": kind, "matched": table["keptSourceID"].notna(),
                      "removed": table["removedSourceDatabase"] + ":" + table["removedDatasetKey"]})
    g = t.groupby(["kept", "whole", "kind", "removed"]).agg(n=("matched", "size"), m=("matched", "sum")).reset_index()
    g = g.sort_values(["kept", "whole", "n"], ascending=[True, False, False])
    words = {"copy": "copy of the dataset: {n:,} records, {m:,} matched", "events": "repeated events of this dataset: {n:,} records",
             "stations": "same stations: {n:,} records", "records": "same records: {n:,} records",
             "specimens": "other parts of the same specimens in this dataset: {n:,} records"}
    g["text"] = [f"{r.removed} ({words[r.kind].format(n=r.n, m=r.m)})" for r in g.itertuples()]
    out = g.groupby("kept", sort=False)["text"].agg(" | ".join)
    if len(out) and out.str.len().max() > EXCEL_CELL_LIMIT:
        raise ValueError(f"duplicateDatasets longer than an Excel cell: {out.index[out.str.len() > EXCEL_CELL_LIMIT].tolist()}")
    return out
