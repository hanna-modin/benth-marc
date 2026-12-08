"""Build or update Recovery/observedindividualcount_manual.xlsx: how to read 'observedindividualcount' per dataset.

'observedindividualcount=' in dynamicProperties (OBIS schema 1.x, mostly ArcOD datasets) is the number of individuals
in the sample in some datasets and a density (e.g. individuals per m2 or per 1000 m2) in others. Recovery/recovery.ipynb
uses it only for records without individualCount, and only as decided here per dataset.

Sheets:
- datasets: one row per dataset with records that have observedindividualcount but no individualCount, with evidence
  and a suggestion. The user fills `decision`:
    count        the number of individuals in the sample
    density      a density; fill `referenceArea` and `referenceUnit` (m2 or cm2), and `reference` (the publication
                 or document checked). `flaggedComment` is added to the records (default text if empty).
    leave empty  not used
- readme: what the columns mean.

Rerunning keeps the user's columns (decision, referenceArea, referenceUnit, reference, flaggedComment, note) by
datasetKey, adds new datasets with an empty decision and refreshes the evidence. Recovery stops while a dataset that
needs a decision has none.

Run from the repo root:  python Recovery/observedindividualcount_review.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = ROOT / "Filters" / "merged_all_lowres.parquet"         # the stage at which Recovery runs
FALLBACK_INPUT_PATH = ROOT / "Filters" / "merged_all_filtered.parquet"
OBIS_HARVEST = ROOT / "OBIS" / "merged_OBIS.parquet"
GBIF_HARVEST = ROOT / "GBIF" / "merged_GBIF.parquet"
DATASETS_PATH = ROOT / "Datasets" / "datasets_GBIF_OBIS.xlsx"
OUTPUT_PATH = ROOT / "Recovery" / "observedindividualcount_manual.xlsx"

KEPT_COLUMNS = ["decision", "referenceArea", "referenceUnit", "reference", "flaggedComment", "note"]
# decisions made before this file existed (a-b-h Recovery, DATASET_DENSITIES), used when a dataset has no row yet
SEED = {
    "78fb84f9-b5e1-4067-a1b1-730aca8c1bdc": {   # Greenland Macrobenthos Young Sound, 1996
        "decision": "density", "referenceArea": 1.0, "referenceUnit": "m2",
        "reference": "Sejr et al. 2000, Polar Biology 23:792-801",
        "flaggedComment": "individualCount is a density (individuals per m2) from observedindividualcount; samples were "
                          "0.04 m2 van Veen grabs (Sejr et al. 2000, Polar Biology 23:792-801)",
        "note": "decided in arctic-benthic-hotspots Recovery (DATASET_DENSITIES)",
    },
}
DENSITY_WORDS = r"per\s|/m|m-2|m\^-?2|density|1000\s*m"


def dynamic_value(text, key):
    return text.astype("string").str.extract(r"(?i)" + key + r"\s*=\s*([^;\"]+)")[0].str.strip().str.strip('"')


def top_values(series, n=3):
    counts = series.dropna().astype(str).str.strip().replace("", pd.NA).dropna().value_counts()
    return "; ".join(f"{value} ({count:,})" for value, count in counts.head(n).items()) if len(counts) else ""


def suggest(row):
    if row["n_both"] >= 20 and row["share_equal_where_both"] >= 0.95:
        return "count", "equals individualCount in the dataset's records that have both"
    if row["share_fractional"] > 0.01:
        return "check: density?", "values with decimals: a count has none"
    if row["samplesize_says_density"]:
        return "check: density?", "SampleSize names a density unit"
    return "check", "whole numbers; no other evidence"


def main():
    path = INPUT_PATH if INPUT_PATH.exists() else FALLBACK_INPUT_PATH
    print(f"Reading {path.relative_to(ROOT)}")
    data = pd.read_parquet(path, columns=["sourceDatabase", "sourceID", "datasetKey", "datasetTitle",
                                          "dynamicProperties", "individualCount", "gear"])
    data["sourceID"] = data["sourceID"].astype("string").str.strip()
    data["datasetKey"] = data["datasetKey"].astype("string").str.strip()

    # the record's dynamicProperties, else the source record's (as Recovery reads it)
    raw = pd.concat([
        pd.read_parquet(OBIS_HARVEST, columns=["id", "dynamicProperties"]).rename(columns={"id": "sourceID"}).assign(sourceDatabase="OBIS"),
        pd.read_parquet(GBIF_HARVEST, columns=["gbifID", "dynamicProperties"]).rename(columns={"gbifID": "sourceID"}).assign(sourceDatabase="GBIF"),
    ]).astype("string").dropna(subset=["dynamicProperties"]).drop_duplicates(["sourceDatabase", "sourceID"])
    raw = raw.rename(columns={"dynamicProperties": "rawDynamic"})
    data = data.merge(raw, on=["sourceDatabase", "sourceID"], how="left")
    text = data["dynamicProperties"].astype("string").fillna(data["rawDynamic"])

    observed = pd.to_numeric(dynamic_value(text, "observedindividualcount").str.replace(",", ".", regex=False), errors="coerce")
    count = pd.to_numeric(data["individualCount"], errors="coerce").where(lambda c: c.ne(-999))
    data = data.assign(observed=observed, count=count, samplesize=dynamic_value(text, "samplesize"))
    data["needs"] = data["observed"].notna() & data["count"].isna()
    data["both"] = data["observed"].notna() & data["count"].notna()
    data["equal"] = data["both"] & (data["observed"] - data["count"]).abs().lt(1e-9)

    keys = data.loc[data["needs"], "datasetKey"].unique()
    part = data[data["datasetKey"].isin(keys) & data["observed"].notna()]
    needs = part[part["needs"]]
    table = needs.groupby("datasetKey").agg(
        sourceDatabase=("sourceDatabase", "first"), n_records_to_fill=("observed", "size"),
        share_fractional=("observed", lambda v: round(float((v % 1 != 0).mean()), 3)),
        min_value=("observed", "min"), median_value=("observed", "median"), max_value=("observed", "max"),
        samplesize_values=("samplesize", top_values), gear=("gear", top_values),
    )
    both = part.groupby("datasetKey").agg(n_both=("both", "sum"), n_equal=("equal", "sum"))
    table = table.join(both).reset_index()
    table["share_equal_where_both"] = (table["n_equal"] / table["n_both"]).fillna(0).round(3)
    table["samplesize_says_density"] = table["samplesize_values"].str.contains(DENSITY_WORDS, case=False, regex=True)

    meta = pd.read_excel(DATASETS_PATH, usecols=["datasetKey", "title"], dtype={"datasetKey": "string"})
    meta = meta.drop_duplicates("datasetKey").set_index("datasetKey")["title"]
    titles = data.dropna(subset=["datasetTitle"]).drop_duplicates("datasetKey").set_index("datasetKey")["datasetTitle"]
    table["datasetTitle"] = table["datasetKey"].map(meta).fillna(table["datasetKey"].map(titles))
    table[["suggestion", "why"]] = table.apply(lambda row: pd.Series(suggest(row)), axis=1)
    # the same dataset published in OBIS and in GBIF: one decision should cover both
    by_title = table.groupby("datasetTitle")["datasetKey"].agg(list)
    table["same_title_as"] = table.apply(
        lambda row: "; ".join(k for k in by_title.get(row["datasetTitle"], []) if k != row["datasetKey"]), axis=1)

    old = (pd.read_excel(OUTPUT_PATH, sheet_name="datasets", dtype={"datasetKey": "string"})
           if OUTPUT_PATH.exists() else pd.DataFrame(columns=["datasetKey", *KEPT_COLUMNS]))
    old = old.set_index("datasetKey")[KEPT_COLUMNS]
    seed = pd.DataFrame.from_dict(SEED, orient="index").reindex(columns=KEPT_COLUMNS)
    seed = seed[~seed.index.isin(old.index)]
    kept = pd.concat([old, seed])
    table = table.join(kept, on="datasetKey")
    # datasets with a decision that no longer need one stay in the file (marked), so decisions are not lost
    gone = kept[~kept.index.isin(table["datasetKey"]) & kept["decision"].notna()].reset_index(names="datasetKey")
    gone["why"] = "no records need it at the current input"
    table = pd.concat([table, gone], ignore_index=True)

    columns = ["datasetKey", "datasetTitle", "sourceDatabase", *KEPT_COLUMNS, "suggestion", "why", "same_title_as", "n_records_to_fill",
               "share_fractional", "min_value", "median_value", "max_value", "n_both", "n_equal",
               "share_equal_where_both", "samplesize_values", "gear"]
    table = table[columns].sort_values("n_records_to_fill", ascending=False)

    readme = pd.DataFrame({"column": columns, "meaning": [
        "dataset key", "title (Datasets/datasets_GBIF_OBIS.xlsx)", "OBIS or GBIF",
        "YOUR DECISION: count / density / leave empty",
        "density only: reference area of the density (e.g. 1 or 1000)", "density only: m2 or cm2",
        "publication or document the decision rests on",
        "density only: text added to flaggedComment of the filled records (default text if empty)",
        "free note",
        "Claude's suggestion (count only when the dataset's own counts agree)", "reason for the suggestion",
        "other datasetKey with the same title (OBIS and GBIF copy): decide both the same way",
        "records without individualCount that have observedindividualcount",
        "share of those values with decimals", "smallest value", "median value", "largest value",
        "records of the dataset with both individualCount and observedindividualcount",
        "... of which the two are equal", "n_equal / n_both",
        "most common SampleSize values in dynamicProperties", "most common gear strings",
    ]})
    with pd.ExcelWriter(OUTPUT_PATH) as writer:
        table.to_excel(writer, sheet_name="datasets", index=False)
        readme.to_excel(writer, sheet_name="readme", index=False)
    undecided = table["decision"].isna() & table["n_records_to_fill"].gt(0)
    print(f"Saved {OUTPUT_PATH.relative_to(ROOT)}: {len(table)} datasets, {int(undecided.sum())} without a decision "
          f"({int(table.loc[undecided, 'n_records_to_fill'].sum()):,} records)")


if __name__ == "__main__":
    main()
