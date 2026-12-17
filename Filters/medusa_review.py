"""Build or update Filters/medusa_manual.xlsx: medusa-dominated hydrozoan genera in plankton-type datasets.

WoRMS gives most hydrozoan genera two life stages, larva = zooplankton and polyp = benthos (inherited from the order),
and no medusa stage. The functional-group filter keeps a taxon when one stage is benthic, so a medusa record always
passes it. For genera whose records are mostly medusae (sheet `taxa`), a record from a plankton-type dataset is a
medusa caught in the water column, not a benthic record. User decision 2026-12-12: these genera are removed from
plankton-type datasets; which datasets are plankton-type is decided per dataset (sheet `datasets`).

Sheets:
- taxa: the medusa-dominated genera (editable; rank genus or acceptedAphiaID, name, reason, reason_source, check).
- datasets: one row per dataset with records of these taxa, with evidence and a suggestion. The user fills
  `decision` (remove = plankton-type, the taxa's records are removed / keep) and `note`.
- readme: what the columns mean.

Rerunning keeps `decision` and `note` (by datasetKey) and the `taxa` sheet, adds new datasets with an empty decision
and refreshes the evidence. The filter step (Filters/filters.ipynb, low-resolution cell) stops while any dataset with
records of these taxa has no decision.

Run from the repo root:  python Filters/medusa_review.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from low_resolution_review import (DATASETS_PATH, FINAL_PATH, GEAR_MANUAL_PATH, INPUT_PATH, PELAGIC_WORDS,  # noqa: E402
                                   RECOVERED_GEAR_PATH, UNFILTERED_PATH, final_dataset_key, top_values)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "Filters" / "medusa_manual.xlsx"
LOW_RES_MANUAL_PATH = ROOT / "Filters" / "low_resolution_manual.xlsx"
KEPT_COLUMNS = ["decision", "note"]
BENTHIC_GEAR = {"grab", "corer", "trawl", "dredge/sledge", "ROV", "image", "by hand", "trap", "fouling plate", "scrape"}
COLLECTION_WORDS = r"museum|collection|specimen|zoolog|inaturalist|observations|herbarium|type locality|notebook"

SOURCE = ("Claude's suggestion (2026-12-12) from the hydrozoan literature: Bouillon, Gravili, Pages, Gili & Boero 2006, "
          "An introduction to Hydrozoa, Memoires du Museum national d'Histoire naturelle 194; Kramp 1959, The "
          "Hydromedusae of the Atlantic Ocean and adjacent waters, Dana-Report 46. To check.")
MEDUSA = "genus known mainly from the medusa stage (species described and identified from medusae)"
DEFAULT_TAXA = pd.DataFrame(
    [("genus", name, reason, SOURCE, "x") for name, reason in [
        ("Aequorea", MEDUSA), ("Bougainvillia", MEDUSA + "; hydroid colonies also taken by benthic gear"),
        ("Calycopsis", MEDUSA + "; polyp unknown"), ("Catablema", MEDUSA), ("Cosmetira", MEDUSA),
        ("Cyclocanna", MEDUSA), ("Cytaeis", MEDUSA), ("Earleria", MEDUSA), ("Eucheilota", MEDUSA),
        ("Eumedusa", MEDUSA + "; polyp unknown"), ("Euphysa", MEDUSA + "; polyp small, solitary"),
        ("Eutima", MEDUSA), ("Eutonina", MEDUSA), ("Halimedusa", MEDUSA),
        ("Halitholus", MEDUSA + "; H. yoldiaearcticae is a benthic hydroid on bivalve shells (not expected in "
                                "plankton-type datasets)"),
        ("Halopsis", MEDUSA), ("Hybocodon", MEDUSA + "; solitary benthic polyp known"), ("Koellikerina", MEDUSA),
        ("Leuckartiara", MEDUSA), ("Melicertum", MEDUSA), ("Mitrocoma", MEDUSA), ("Mitrocomella", MEDUSA),
        ("Modeeria", MEDUSA), ("Neoturris", MEDUSA), ("Octophialucium", MEDUSA), ("Pandea", MEDUSA),
        ("Phialella", MEDUSA), ("Plotocnide", MEDUSA), ("Polyorchis", MEDUSA),
        ("Proboscidactyla", MEDUSA + "; polyps live on polychaete tubes"), ("Protiaropsis", MEDUSA),
        ("Ptychogena", MEDUSA), ("Rathkea", MEDUSA), ("Sarsia", MEDUSA), ("Slabberia", MEDUSA),
        ("Staurostoma", MEDUSA), ("Stomotoca", MEDUSA), ("Tiaropsis", MEDUSA), ("Tima", MEDUSA),
        ("Zanclea", MEDUSA),
    ]], columns=["rank", "name", "reason", "reason_source", "check"])
# not listed on purpose: Staurocladia and Cladonema (crawling medusae living on the bottom or on algae); hydroid
# genera identified mostly from colonies (Obelia, Clytia, Laomedea, Campanularia, ...); Stylasteridae (calcified
# hydrocorals). Holopelagic hydrozoans (Trachymedusae, Narcomedusae, Siphonophorae) are removed by the
# functional-group file already.


def taxon_mask(data, taxa):
    """True for records of the taxa in the `taxa` sheet."""
    mask = pd.Series(False, index=data.index)
    for rank, name in zip(taxa["rank"], taxa["name"]):
        if rank == "acceptedAphiaID":
            mask |= pd.to_numeric(data["acceptedAphiaID"], errors="coerce").eq(pd.to_numeric(name))
        else:
            mask |= data[rank].astype("string").str.strip().eq(str(name).strip()).fillna(False)
    return mask


def read_taxa(path):
    taxa = pd.read_excel(path, sheet_name="taxa", dtype={"name": "string"}) if Path(path).exists() else DEFAULT_TAXA
    taxa["rank"] = taxa["rank"].astype("string").str.strip()
    bad = ~taxa["rank"].isin(["genus", "acceptedAphiaID"])
    if bad.any():
        raise ValueError(f"{path} sheet taxa: rank must be genus or acceptedAphiaID: {taxa.loc[bad, 'rank'].tolist()}")
    return taxa


def suggest(row):
    title = str(row["datasetTitle"])
    if PELAGIC_WORDS.search(title):
        return "remove", "title points to pelagic sampling"
    categories = {c for c in str(row["gear_categories"]).split("; ") if c and c != "nan"}
    if categories and categories <= BENTHIC_GEAR and row["share_without_gear"] < 0.5:
        return "keep", "benthic gear only"
    if pd.Series([title]).str.contains(COLLECTION_WORDS, case=False).iloc[0]:
        return "check", "collection or observation dataset: medusae may come from plankton tows or the shore"
    if row["low_resolution_decision"] == "reject" and row["share_without_gear"] >= 0.9:
        return "remove", "low-resolution review rejected the dataset (pelagic material) and no gear is known"
    if categories - BENTHIC_GEAR:
        return "check", "non-benthic or unclear gear category: " + ", ".join(sorted(categories - BENTHIC_GEAR))
    return "check", "no gear known"


def main():
    taxa = read_taxa(OUTPUT_PATH)
    data = pd.read_parquet(INPUT_PATH, columns=["datasetKey", "datasetTitle", "sourceDatabase", "acceptedAphiaID",
                                               "genus", "gear"])
    data["datasetKey"] = final_dataset_key(data)
    hit = data[taxon_mask(data, taxa)]

    table = hit.groupby("datasetKey").agg(sourceDatabase=("sourceDatabase", "first"), n_medusa_taxa=("genus", "size"),
                                          genera=("genus", top_values)).reset_index()
    table["n_records"] = table["datasetKey"].map(data["datasetKey"].value_counts())

    meta = pd.read_excel(DATASETS_PATH, usecols=["datasetKey", "title", "abstract"], dtype={"datasetKey": "string"})
    meta = meta.drop_duplicates("datasetKey").set_index("datasetKey")
    titles = hit.dropna(subset=["datasetTitle"]).drop_duplicates("datasetKey").set_index("datasetKey")["datasetTitle"]
    table["datasetTitle"] = table["datasetKey"].map(meta["title"]).fillna(table["datasetKey"].map(titles))
    table["abstract_words"] = table["datasetKey"].map(meta["abstract"]).map(
        lambda text: "; ".join(sorted({w.lower() for w in PELAGIC_WORDS.findall(str(text))})) if pd.notna(text) else "")

    # gear of the whole dataset: previous run after the gear step where available, else the filter stage
    recovered = (pd.read_parquet(RECOVERED_GEAR_PATH, columns=["datasetKey", "sourceDatabase", "gear", "gearCategory"])
                 if RECOVERED_GEAR_PATH.exists() else
                 pd.DataFrame(columns=["datasetKey", "sourceDatabase", "gear", "gearCategory"]))
    recovered["datasetKey"] = final_dataset_key(recovered)
    here = data[data["datasetKey"].isin(table["datasetKey"]) & ~data["datasetKey"].isin(recovered["datasetKey"])]
    gear_manual = pd.read_excel(GEAR_MANUAL_PATH)
    category = dict(zip(gear_manual["gear"].astype(str).str.strip().str.lower(), gear_manual["gearCategory"]))
    here = here.assign(gearCategory=here["gear"].astype("string").str.strip().str.lower().map(category))
    gear = pd.concat([recovered[recovered["datasetKey"].isin(table["datasetKey"])],
                      here[["datasetKey", "gear", "gearCategory"]]])
    gear["gear"] = gear["gear"].astype("string").str.strip().replace("", pd.NA)
    gears = gear.groupby("datasetKey").agg(
        gears=("gear", top_values),
        gear_categories=("gearCategory", lambda s: "; ".join(sorted(s.dropna().astype(str).unique()))),
        share_without_gear=("gear", lambda s: round(s.isna().mean(), 3)))
    table = table.merge(gears, on="datasetKey", how="left")

    before = final_dataset_key(pd.read_parquet(UNFILTERED_PATH, columns=["datasetKey", "sourceDatabase"])).value_counts()
    after = data["datasetKey"].value_counts()
    table["share_removed_by_taxon_filters"] = table["datasetKey"].map((1 - after / before.reindex(after.index)).round(3))

    low_res = pd.read_excel(LOW_RES_MANUAL_PATH, sheet_name="datasets", dtype={"datasetKey": "string"})
    table["low_resolution_decision"] = table["datasetKey"].map(
        low_res.drop_duplicates("datasetKey").set_index("datasetKey")["decision"])

    if FINAL_PATH.exists():
        final = pd.read_parquet(FINAL_PATH, columns=["datasetKey", "sourceDatabase", "acceptedAphiaID", "genus"])
        final["datasetKey"] = final_dataset_key(final)
        table["n_medusa_taxa_in_final"] = table["datasetKey"].map(
            final.loc[taxon_mask(final, taxa), "datasetKey"].value_counts()).fillna(0).astype(int)

    suggestions = table.apply(suggest, axis=1, result_type="expand")
    table["suggestion"], table["suggestion_reason"] = suggestions[0], suggestions[1]

    if OUTPUT_PATH.exists():
        old = pd.read_excel(OUTPUT_PATH, sheet_name="datasets", dtype={"datasetKey": "string"})
        table = table.merge(old[["datasetKey", *KEPT_COLUMNS]], on="datasetKey", how="left")
        gone = old.loc[~old["datasetKey"].isin(table["datasetKey"]) & old["decision"].notna(),
                       ["datasetKey", "datasetTitle", "sourceDatabase", *KEPT_COLUMNS]]
        if len(gone):  # kept since 2026-12-17: the pipeline runs this script itself, decisions must not get lost
            gone = gone.assign(suggestion_reason="no records of these taxa in the data now; decision kept")
            table = pd.concat([table, gone.astype(object)], ignore_index=True)
            print(f"{len(gone)} decided datasets have no records of these taxa now (rows kept): {list(gone['datasetKey'])}")
    else:
        for column in KEPT_COLUMNS:
            table[column] = pd.NA

    first = ["datasetKey", "datasetTitle", "sourceDatabase", "decision", "note", "suggestion", "suggestion_reason",
             "n_medusa_taxa", "n_records", "genera"]
    table = table[first + [c for c in table.columns if c not in first]]
    table = table.sort_values(["n_medusa_taxa", "datasetKey"], ascending=[False, True])

    readme = pd.DataFrame({"column": [
        "taxa sheet", "decision", "note", "suggestion / suggestion_reason", "n_medusa_taxa", "n_medusa_taxa_in_final",
        "genera", "gears / gear_categories / share_without_gear", "share_removed_by_taxon_filters",
        "low_resolution_decision", "abstract_words",
    ], "meaning": [
        "Medusa-dominated hydrozoan genera (WoRMS has no medusa stage for them, so the functional-group filter keeps "
        "them). Editable: rank genus or acceptedAphiaID; check = x until the curator has checked the reason.",
        "Yours: remove (plankton-type dataset: its records of these taxa are medusae from the water column and are "
        "removed) or keep. The filter step stops while a dataset in this sheet has no decision.",
        "Yours: why.",
        "Claude's suggestion from the evidence columns. Not a decision; 'check' means the evidence is not enough.",
        "Records of these taxa in the dataset at the filter step (Filters/merged_all_filtered.parquet).",
        "The same in the current BENTH-MARC final file (0: removed later anyway).",
        "The taxa's genera in the dataset, most common first.",
        "Gear strings, gear categories and the share of records without gear for the whole dataset (previous run "
        "after the gear step where available, else the filter stage).",
        "Share of the dataset's records removed by the taxonomic filters (high = many pelagic or non-target taxa).",
        "The dataset's decision in Filters/low_resolution_manual.xlsx (reject = the curator judged that its "
        "phylum-level records may be pelagic).",
        "Pelagic or ice words in the dataset's abstract (evidence only).",
    ]})
    with pd.ExcelWriter(OUTPUT_PATH) as writer:
        table.to_excel(writer, sheet_name="datasets", index=False)
        taxa.to_excel(writer, sheet_name="taxa", index=False)
        readme.to_excel(writer, sheet_name="readme", index=False)
    print(f"{len(table)} datasets, {int(table['n_medusa_taxa'].sum()):,} records of medusa-dominated taxa; "
          f"without decision: {int(table['decision'].isna().sum())}")
    print(table["suggestion"].value_counts().to_string())
    print(f"Saved {OUTPUT_PATH}")


def medusa_removals(data, manual_path=OUTPUT_PATH):
    """The filter step: records of medusa-dominated taxa in datasets decided `remove`.

    Returns a boolean Series (True = remove) and a log per dataset. Raises ValueError, listing the datasets, while any
    dataset with records of these taxa has no decision (remove / keep) in the manual file.
    """
    taxa = read_taxa(manual_path)
    review = pd.read_excel(manual_path, sheet_name="datasets", dtype={"datasetKey": "string"})
    review["decision"] = review["decision"].astype("string").str.strip().str.lower()
    bad = review["decision"].notna() & ~review["decision"].isin(["remove", "keep"])
    if bad.any():
        raise ValueError(f"decision must be remove or keep: {review.loc[bad, ['datasetKey', 'decision']].values.tolist()}")
    key = final_dataset_key(data)
    hit = taxon_mask(data, taxa)
    decided = review.dropna(subset=["decision"]).drop_duplicates("datasetKey").set_index("datasetKey")["decision"]
    missing = sorted(set(key[hit].dropna()) - set(decided.index))
    if missing:
        titles = data.loc[hit & key.isin(missing)].groupby(key)["datasetTitle"].first() \
            if "datasetTitle" in data.columns else pd.Series(dtype="string")
        raise ValueError(f"{len(missing)} datasets with records of medusa-dominated taxa have no decision in {manual_path} "
                         f"(run python Filters/medusa_review.py to add them): "
                         + "; ".join(f"{k} ({titles.get(k, '')})" for k in missing))
    remove = hit & key.map(decided).eq("remove").fillna(False)
    log = (pd.DataFrame({"datasetKey": key[hit], "genus": data.loc[hit, "genus"], "removed": remove[hit]})
           .groupby(["datasetKey", "genus"])["removed"].agg(records="size", removed="sum").reset_index())
    return remove.fillna(False).astype(bool), log


if __name__ == "__main__":
    main()
