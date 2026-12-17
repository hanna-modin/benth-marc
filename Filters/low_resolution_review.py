"""Build or update Filters/low_resolution_manual.xlsx: the review of low-resolution records per dataset.

Low-resolution records are records whose acceptedScientificName is one of the names in the sheet `names` (by default
the phyla Arthropoda, Mollusca, Annelida, Cnidaria, Chordata, Tardigrada and the class Copepoda). These groups also
contain pelagic, parasitic or non-marine members, so a record identified only to that level may not be benthic.
Whether it is depends on how the dataset was sampled, so the decision is made per dataset.

Sheets:
- names: the low-resolution names (editable; one per row, with the reason).
- datasets: one row per dataset that has records of these names, with evidence and a suggestion. The user fills
  `decision` (accept / reject) and optionally `exceptions` (names treated the opposite way, separated by "; ").
- readme: what the columns mean.

Rerunning keeps `decision`, `exceptions` and `note` (by datasetKey) and the `names` sheet, adds new datasets with an
empty decision and refreshes the evidence. The filter step (after the taxonomic filters) stops while any dataset with
records of these names has no decision; records of a name are removed from datasets that do not accept it.

Run from the repo root:  python Filters/low_resolution_review.py
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = ROOT / "Filters" / "merged_all_filtered.parquet"      # the stage at which the filter step will run
FINAL_PATH = ROOT / "Final" / "merged_all_final.parquet"           # only for the column records_in_final
UNFILTERED_PATH = ROOT / "All_data" / "merged_all.parquet"         # for the share removed by the taxon filters
GEAR_MANUAL_PATH = ROOT / "Gear" / "gear_categories_manual.xlsx"     # gear categories (a-b-b owns the file since 2026-12-10)
# optional evidence from the sibling repo arctic-benthic-hotspots (dataset labels); skipped when it is not there
DATASET_LABELS_PATH = ROOT.parent / "arctic-benthic-hotspots" / "Datasets" / "unique_datasets_manual.xlsx"
DATASETS_PATH = ROOT / "Datasets" / "datasets_GBIF_OBIS.xlsx"          # titles and abstracts (OBIS and GBIF)
# gear after Recovery and the gear step of the PREVIOUS run (gear is mostly still missing at the filter stage);
# optional evidence, skipped when the file is not there (first run of a fresh clone)
RECOVERED_GEAR_PATH = ROOT / "Gear" / "merged_all_gear.parquet"
OUTPUT_PATH = ROOT / "Filters" / "low_resolution_manual.xlsx"

DEFAULT_NAMES = pd.DataFrame({
    "name": ["Arthropoda", "Copepoda", "Mollusca", "Annelida", "Cnidaria", "Chordata", "Tardigrada"],
    "reason": [
        "phylum with pelagic (copepods, krill, amphipods), sympagic and non-marine members",
        "class with mostly planktonic members",
        "phylum with pelagic members (pteropods, cephalopods)",
        "phylum with pelagic (Tomopteridae) and non-marine (Clitellata) members",
        "phylum with pelagic members (medusae, siphonophores)",
        "phylum with fish and pelagic tunicates",
        "phylum with terrestrial and freshwater members",
    ],
})
KEPT_COLUMNS = ["decision", "exceptions", "note"]
BENTHIC_GEAR = {"grab", "corer", "trawl", "dredge", "sledge", "ROV", "image", "dive", "by hand", "trap", "drag",
                "fouling plate"}
PELAGIC_WORDS = re.compile(r"plankton|sea ice|sympagic|pelagic|water column|\bcpr\b|ocean database|neuston|larva",
                           re.IGNORECASE)


# final.ipynb gives all OGSL records one datasetKey; before that step they carry one key per cruise (amd2007, ...).
# Decisions are made on the final key, so that a-b-b (filter stage) and a-b-h (BENTH-MARC copy) match.
OGSL_DATASET_KEY = "AmdBenthos"


def final_dataset_key(data):
    key = data["datasetKey"].astype("string")
    if "sourceDatabase" in data.columns:
        key = key.mask(data["sourceDatabase"].astype("string").eq("OGSL"), OGSL_DATASET_KEY)
    return key


def top_values(series, n=3):
    counts = series.dropna().astype(str).value_counts()
    return "; ".join(f"{value} ({count:,})" for value, count in counts.head(n).items()) if len(counts) else ""


def suggest(row):
    title = str(row["datasetTitle"])
    if PELAGIC_WORDS.search(title):
        return "reject", "title points to pelagic or ice sampling"
    categories = {c for c in str(row["gear_categories"]).split("; ") if c}
    if not categories:
        return "check", "no gear known"
    if categories <= BENTHIC_GEAR and row["share_removed_by_taxon_filters"] < 0.10:
        return "accept", "benthic gear only and few non-target taxa removed"
    if not categories <= BENTHIC_GEAR:
        return "check", "non-benthic or unclear gear category: " + ", ".join(sorted(categories - BENTHIC_GEAR))
    return "check", "benthic gear, but many records removed by the taxon filters"


def main():
    old_names = pd.read_excel(OUTPUT_PATH, sheet_name="names") if OUTPUT_PATH.exists() else DEFAULT_NAMES
    names = old_names["name"].dropna().astype(str).str.strip().tolist()

    data = pd.read_parquet(INPUT_PATH, columns=["datasetKey", "datasetTitle", "sourceDatabase",
                                               "acceptedScientificName", "gear"])
    data["datasetKey"] = final_dataset_key(data)
    low = data[data["acceptedScientificName"].isin(names)]

    counts = low.pivot_table(index="datasetKey", columns="acceptedScientificName", aggfunc="size", fill_value=0)
    counts = counts.reindex(columns=[n for n in names if n in counts.columns])
    counts.columns = [f"n_{c}" for c in counts.columns]
    counts["n_low_resolution"] = counts.sum(axis=1)

    info = data.groupby("datasetKey").agg(sourceDatabase=("sourceDatabase", "first"),
                                          n_records=("datasetKey", "size"))
    table = counts.join(info).reset_index()
    table["share_low_resolution"] = (table["n_low_resolution"] / table["n_records"]).round(3)

    # titles: BENTH-MARC final file first (all sources), else the OBIS/GBIF dataset table; abstracts from that table
    final = (pd.read_parquet(FINAL_PATH, columns=["datasetKey", "datasetTitle", "acceptedNameUsage"])
             .rename(columns={"acceptedNameUsage": "acceptedScientificName"})  # renamed at the end of final.ipynb
             if FINAL_PATH.exists() else  # previous BENTH-MARC version; optional
             pd.DataFrame({"datasetKey": pd.Series(dtype="string"), "datasetTitle": pd.Series(dtype="string"),
                           "acceptedScientificName": pd.Series(dtype="string")}))
    final["datasetKey"] = final["datasetKey"].astype("string")
    meta = pd.read_excel(DATASETS_PATH, usecols=["datasetKey", "title", "abstract"], dtype={"datasetKey": "string"})
    meta = meta.drop_duplicates("datasetKey").set_index("datasetKey")
    titles = final.dropna(subset=["datasetTitle"]).drop_duplicates("datasetKey").set_index("datasetKey")["datasetTitle"]
    table["datasetTitle"] = table["datasetKey"].map(titles).fillna(table["datasetKey"].map(meta["title"]))
    table["abstract_words"] = table["datasetKey"].map(meta["abstract"]).map(
        lambda text: "; ".join(sorted({w.lower() for w in PELAGIC_WORDS.findall(str(text))})) if pd.notna(text) else "")

    # gear strings and categories of the whole dataset, after a-b-h's Recovery (a-b-h data; datasets not in a-b-h
    # get the gear at the filter stage, with categories from the a-b-h manual gear file)
    recovered = (pd.read_parquet(RECOVERED_GEAR_PATH, columns=["datasetKey", "gear", "gearCategory"])
                 if RECOVERED_GEAR_PATH.exists() else
                 pd.DataFrame({"datasetKey": pd.Series(dtype="string"), "gear": pd.Series(dtype="string"),
                               "gearCategory": pd.Series(dtype="string")}))
    recovered["datasetKey"] = recovered["datasetKey"].astype("string")
    recovered["gear"] = recovered["gear"].astype("string").replace({"nan": pd.NA})
    here = data[data["datasetKey"].isin(table["datasetKey"]) & ~data["datasetKey"].isin(recovered["datasetKey"])]
    gear_manual = pd.read_excel(GEAR_MANUAL_PATH)
    category = dict(zip(gear_manual["gear"].astype(str).str.strip().str.lower(), gear_manual["gearCategory"]))
    here = here.assign(gearCategory=here["gear"].astype("string").str.strip().str.lower().map(category))
    in_table = pd.concat([recovered[recovered["datasetKey"].isin(table["datasetKey"])].assign(gear_from="previous run, after the gear step"),
                          here[["datasetKey", "gear", "gearCategory"]].assign(gear_from="a-b-b filter stage")])
    gears = in_table.groupby("datasetKey").agg(
        gears=("gear", top_values),
        gear_categories=("gearCategory", lambda s: "; ".join(sorted(s.dropna().astype(str).unique()))),
        share_without_gear=("gear", lambda s: round(s.isna().mean(), 3)),
        gear_from=("gear_from", "first"))
    table = table.merge(gears, on="datasetKey", how="left")

    # share of the dataset's records that the taxonomic filters removed (pelagic, non-target, ...)
    before = final_dataset_key(pd.read_parquet(UNFILTERED_PATH, columns=["datasetKey", "sourceDatabase"])).value_counts()
    after = data["datasetKey"].value_counts()
    removed = (1 - after / before.reindex(after.index)).round(3)
    table["share_removed_by_taxon_filters"] = table["datasetKey"].map(removed)

    final_low = final[final["acceptedScientificName"].isin(names)]["datasetKey"].value_counts()
    table["n_low_resolution_in_final"] = table["datasetKey"].map(final_low).fillna(0).astype(int)

    labels = (pd.read_excel(DATASET_LABELS_PATH) if DATASET_LABELS_PATH.exists() else
              pd.DataFrame(columns=["datasetKey", "environmentalPosition", "community_sampling", "collection", "comment"]))
    labels = (labels.assign(datasetKey=labels["datasetKey"].astype("string"))
              .drop_duplicates("datasetKey")
              .set_index("datasetKey")[["environmentalPosition", "community_sampling", "collection", "comment"]]
              .add_prefix("a-b-h "))
    table = table.join(labels, on="datasetKey")

    suggestions = table.apply(suggest, axis=1, result_type="expand")
    table["suggestion"], table["suggestion_reason"] = suggestions[0], suggestions[1]

    if OUTPUT_PATH.exists():
        old = pd.read_excel(OUTPUT_PATH, sheet_name="datasets", dtype={"datasetKey": "string"})
        table = table.merge(old[["datasetKey", *KEPT_COLUMNS]], on="datasetKey", how="left")
        gone = old.loc[~old["datasetKey"].isin(table["datasetKey"]) & old["decision"].notna(),
                       ["datasetKey", "datasetTitle", "sourceDatabase", *KEPT_COLUMNS]]
        if len(gone):  # kept since 2026-12-17: the pipeline runs this script itself, decisions must not get lost
            gone = gone.assign(suggestion_reason="no low-resolution records in the data now; decision kept")
            table = pd.concat([table, gone.astype(object)], ignore_index=True)
            print(f"{len(gone)} decided datasets have no low-resolution records now (rows kept): {list(gone['datasetKey'])}")
    else:
        for column in KEPT_COLUMNS:
            table[column] = pd.NA

    first = ["datasetKey", "datasetTitle", "sourceDatabase", "decision", "exceptions", "note", "suggestion",
             "suggestion_reason", "n_low_resolution", "n_low_resolution_in_final", "n_records",
             "share_low_resolution"]
    table = table[first + [c for c in table.columns if c not in first]]
    table = table.sort_values(["n_low_resolution", "datasetKey"], ascending=[False, True])

    readme = pd.DataFrame({"column": [
        "decision", "exceptions", "note", "suggestion / suggestion_reason", "n_<name>", "n_low_resolution",
        "n_low_resolution_in_final", "share_low_resolution", "gears / gear_categories / share_without_gear",
        "share_removed_by_taxon_filters", "a-b-h ...", "abstract_words",
    ], "meaning": [
        "Yours: accept (keep the dataset's low-resolution records) or reject (remove them). The filter step stops "
        "while a dataset in this sheet has no decision.",
        "Yours, optional: names treated the opposite way to the decision, separated by '; ' (e.g. decision reject, "
        "exceptions 'Cnidaria' keeps only the Cnidaria records).",
        "Yours: why.",
        "Claude's suggestion from the evidence columns (title words, gear categories, share removed by the taxon "
        "filters). Not a decision; 'check' means the evidence is not enough.",
        "Records of that name in the dataset, at the filter step (Filters/merged_all_filtered.parquet).",
        "All low-resolution records of the dataset at the filter step.",
        "The same in the current BENTH-MARC file (0: the dataset or these records are removed later anyway).",
        "n_low_resolution / n_records.",
        "Most common gear strings, gear categories and the share of records without gear, for the whole dataset. "
        "gear_from says where they come from: a-b-h's data after Recovery (most datasets), or a-b-b's filter stage "
        "with categories from the a-b-h manual gear file (datasets that a-b-h no longer has).",
        "Share of the dataset's records removed by the taxonomic filters (high = the dataset caught many "
        "pelagic or non-target taxa).",
        "Labels from arctic-benthic-hotspots/Datasets/unique_datasets_manual.xlsx.",
        "Pelagic or ice words found in the dataset's abstract (evidence only; benthic abstracts can mention them).",
    ]})

    with pd.ExcelWriter(OUTPUT_PATH) as writer:
        table.to_excel(writer, sheet_name="datasets", index=False)
        old_names.to_excel(writer, sheet_name="names", index=False)
        readme.to_excel(writer, sheet_name="readme", index=False)

    print(f"{len(table)} datasets, {int(table['n_low_resolution'].sum()):,} low-resolution records; "
          f"without decision: {int(table['decision'].isna().sum())}")
    print(table["suggestion"].value_counts().to_string())
    print(f"Saved {OUTPUT_PATH}")


def low_resolution_removals(data, manual_path=OUTPUT_PATH):
    """The filter step: which records of `data` to remove as low-resolution records.

    Returns a boolean Series (True = remove) and a log with one row per dataset and name. Raises ValueError, listing
    the datasets, while any dataset with low-resolution records has no decision (accept / reject) in the manual file.
    Meant to run right after the taxonomic filters, in a-b-b and in a-b-h (which reads a-b-b's manual file).
    """
    names = pd.read_excel(manual_path, sheet_name="names")["name"].dropna().astype(str).str.strip().tolist()
    review = pd.read_excel(manual_path, sheet_name="datasets", dtype={"datasetKey": "string"})
    review["decision"] = review["decision"].astype("string").str.strip().str.lower()
    bad = review["decision"].notna() & ~review["decision"].isin(["accept", "reject"])
    if bad.any():
        raise ValueError(f"decision must be accept or reject: {review.loc[bad, ['datasetKey', 'decision']].values.tolist()}")

    key = final_dataset_key(data)
    name = data["acceptedScientificName"].astype("string").str.strip()
    low = name.isin(names)
    decided = review.dropna(subset=["decision"]).set_index("datasetKey")
    missing = sorted(set(key[low].dropna()) - set(decided.index))
    if missing:
        titles = data.loc[low & key.isin(missing)].groupby(key)["datasetTitle"].first() \
            if "datasetTitle" in data.columns else pd.Series(dtype="string")
        raise ValueError(f"{len(missing)} datasets with low-resolution records have no decision in {manual_path} "
                         f"(rerun low_resolution_review.py to add them): "
                         + "; ".join(f"{k} ({titles.get(k, '')})" for k in missing))

    exceptions = {k: {e.strip() for e in str(v).split(";") if e.strip()}
                  for k, v in decided["exceptions"].dropna().items()}
    unknown = {e for values in exceptions.values() for e in values} - set(names)
    if unknown:
        raise ValueError(f"exceptions that are not in the names sheet: {sorted(unknown)}")
    reject = key.map(decided["decision"]).eq("reject")
    flipped = pd.Series([n in exceptions.get(k, ()) for k, n in zip(key, name)], index=data.index)
    remove = low & (reject ^ flipped)

    log = (pd.DataFrame({"datasetKey": key[low], "name": name[low], "removed": remove[low]})
           .groupby(["datasetKey", "name"])["removed"].agg(records="size", removed="sum").reset_index())
    return remove.fillna(False), log


if __name__ == "__main__":
    main()
