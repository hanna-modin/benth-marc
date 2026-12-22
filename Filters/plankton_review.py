"""Build or update Filters/plankton_manual.xlsx: datasets that may be plankton surveys rather than benthic samples.

User request 2026-12-14 (after World Ocean Database 2009, OBIS 80479e14, was found to be plankton tows: 67 % larval
stages, tow intervals 0-65 m, no gear; the user set decision = remove for it in Datasets/datasets_GBIF_OBIS_manual.xlsx):
screen every dataset for signs of plankton sampling, so the curator can decide per dataset.

A plankton sample catches benthic taxa mostly as larvae (meroplankton) or as pelagic stages (medusae). Such a record
shows that the adults live somewhere nearby, not that the taxon lives on the bottom at the sample's position.

Evidence per dataset (sheet `datasets`), from Gear/merged_all_gear.parquet (all copies, before deduplication):
- share_pelagic_stage: records whose lifeStage is a larval or pelagic stage (PELAGIC_STAGE; eggs, embryos and
  copepodites not counted: they also occur in benthic samples).
- share_above_bottom: of the records with a depth and a GEBCO bottom deeper than 20 m, the share whose deepest sample
  depth is less than half the GEBCO bottom depth (the net or bottle did not reach the bottom); only sample depths
  >= MIN_SAMPLE_DEPTH (shallower values are often sediment depths in cores). GEBCO from
  GEBCO/gebco_merged.tif at the start position; positions with coarse coordinates can be far off.
- share_min_depth_0: records whose minimumDepthInMeters is 0 (a tow from the surface, or a shore sample).
- gear_categories / share_net / share_without_gear (gear after Recovery and the gear step).
- share_removed_by_taxon_filters: share of the dataset removed by the taxonomic filters (functional groups remove
  holoplankton such as copepods, euphausiids, siphonophores), All_data/merged_all.parquet vs
  Filters/merged_all_filtered.parquet.
- title_words / abstract_words: plankton words (PLANKTON_WORDS) in the title and abstract.
- medusa_decision, low_resolution_decision, dataset_decision: the curator's earlier decisions on the dataset (dataset_decision =
  the column decision of Datasets/datasets_GBIF_OBIS_manual.xlsx; called Keep until 2026-12-22).
A dataset is listed when one of the TRIGGERS holds. Claude's `suggestion` is not a decision.

Curator columns (kept by datasetKey on a rerun): decision = remove dataset / remove pelagic stages / keep, note.
NOT YET WIRED INTO THE PIPELINE (2026-12-14): the decisions take effect only once a filter step reads them (to build
after the curator has looked at the file; 'remove dataset' can also be done with decision = remove in
Datasets/datasets_GBIF_OBIS_manual.xlsx).

Run from the repo root:  python Filters/plankton_review.py [--output <path>]
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from low_resolution_review import (DATASETS_PATH, FINAL_PATH, UNFILTERED_PATH, final_dataset_key,  # noqa: E402
                                   top_values)

ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = ROOT / "Gear" / "merged_all_gear.parquet"
FILTERED_PATH = ROOT / "Filters" / "merged_all_filtered.parquet"
GEBCO_PATH = ROOT / "GEBCO" / "gebco_merged.tif"
DATASETS_MANUAL_PATH = ROOT / "Datasets" / "datasets_GBIF_OBIS_manual.xlsx"
MEDUSA_MANUAL_PATH = ROOT / "Filters" / "medusa_manual.xlsx"
LOW_RES_MANUAL_PATH = ROOT / "Filters" / "low_resolution_manual.xlsx"
OUTPUT_PATH = ROOT / "Filters" / "plankton_manual.xlsx"
KEPT_COLUMNS = ["decision", "note"]
DECISIONS = ["remove dataset", "remove pelagic stages", "keep"]

PELAGIC_STAGE = re.compile(
    r"larv|zoea|naupl|megalop|plute|cypri|velig|trochoph|nectoch|nektoch|medus|ephyr|planul|actinul|pilid|bipinn|"
    r"brachiolar|auricul|mitrari|miraria|tornari|glaucoth|doliolari|vitellari|cyphonaut|actinotroch|phyllosom|"
    r"\bmysis stage", re.IGNORECASE)
PLANKTON_WORDS = re.compile(r"plankton|meroplankt|pelagic|water column|neuston|larva|\bcpr\b|continuous plankton|"
                            r"ocean database|net tow|vertical haul|bongo|juday|wp-?2|multinet|hydrobios", re.IGNORECASE)
BENTHIC_GEAR = {"grab", "corer", "trawl", "dredge/sledge", "ROV", "image", "by hand", "trap", "fouling plate", "scrape"}
MIN_RECORDS = 20       # shares below this many records are not used for triggers or suggestions
MIN_SAMPLE_DEPTH = 5   # m; shallower depths are often sediment depths (core layers), not water depths

TRIGGERS = {
    "pelagic stages": lambda t: (t["n_pelagic_stage"] >= MIN_RECORDS) & (t["share_pelagic_stage"] >= 0.05),
    "samples above the bottom": lambda t: (t["n_depth_vs_bottom"] >= MIN_RECORDS) & (t["share_above_bottom"] >= 0.5),
    "net gear": lambda t: (t["n_records"] >= MIN_RECORDS) & (t["share_net"] >= 0.2),
    "plankton words in the title": lambda t: t["title_words"].ne(""),
    "plankton words in the abstract": lambda t: t["abstract_words"].ne(""),
    "medusa review: remove": lambda t: t["medusa_decision"].eq("remove"),
    "taxon filters removed >= 30 %": lambda t: (t["n_removed_by_taxon_filters"] >= 50)
                                               & (t["share_removed_by_taxon_filters"] >= 0.3),
}


def words(text):
    return "; ".join(sorted({w.lower() for w in PLANKTON_WORDS.findall(str(text))})) if pd.notna(text) else ""


def gebco_at(positions):
    """GEBCO elevation (m, negative = below sea level) at each (lat, lon) position."""
    import rasterio
    with rasterio.open(GEBCO_PATH) as src:
        coords = list(zip(positions["decimalLongitudeStart"], positions["decimalLatitudeStart"]))
        values = np.array([v[0] for v in src.sample(coords)], dtype="float64")
        if src.nodata is not None:
            values[values == src.nodata] = np.nan
    return values


def suggest(row):
    categories = {c for c in str(row["gear_categories"]).split("; ") if c and c != "nan"}
    benthic_gear = bool(categories) and categories <= BENTHIC_GEAR and row["share_without_gear"] < 0.5
    pelagic = row["share_pelagic_stage"] if row["n_pelagic_stage"] >= MIN_RECORDS else 0
    above = row["share_above_bottom"] if row["n_depth_vs_bottom"] >= MIN_RECORDS else np.nan
    if pelagic >= 0.5:
        return "remove dataset", f"{pelagic:.0%} of the records are larval or pelagic stages"
    if row["title_words"] and not benthic_gear and (pelagic >= 0.05 or above >= 0.5):
        return "remove dataset", "plankton words in the title, no benthic gear, and larvae or samples above the bottom"
    if pelagic >= 0.05 and benthic_gear:
        return "remove pelagic stages", (f"benthic gear, but {row['n_pelagic_stage']:,} records ({pelagic:.0%}) are "
                                         "larval or pelagic stages")
    if pelagic >= 0.05:
        return "check", f"{pelagic:.0%} larval or pelagic stages; gear unknown or not benthic"
    if above >= 0.5 and not benthic_gear:
        return "check", f"{above:.0%} of the samples well above the bottom and no benthic gear (check positions)"
    if benthic_gear and pelagic < 0.05:
        return "keep", "benthic gear only, few or no larval stages"
    if row["triggers"] == "medusa review: remove" and pelagic < 0.05:
        return "keep", ("listed only because the medusa review removes its medusae (that filter already acts); "
                        "few or no larval stages")
    return "check", "weak evidence only (" + row["triggers"] + ")"


def main(output_path=OUTPUT_PATH):
    columns = ["datasetKey", "datasetTitle", "sourceDatabase", "lifeStage", "minimumDepthInMeters",
               "maximumDepthInMeters", "decimalLatitudeStart", "decimalLongitudeStart", "gear", "gearCategory",
               "acceptedScientificName"]
    data = pd.read_parquet(INPUT_PATH, columns=columns)
    data["datasetKey"] = final_dataset_key(data)
    stage = data["lifeStage"].astype("string")
    data["pelagic_stage"] = stage.str.contains(PELAGIC_STAGE, na=False)

    # depth vs GEBCO bottom
    positions = data[["decimalLatitudeStart", "decimalLongitudeStart"]].dropna().drop_duplicates()
    positions["bottom"] = -gebco_at(positions)
    data = data.merge(positions, on=["decimalLatitudeStart", "decimalLongitudeStart"], how="left")
    deepest = data["maximumDepthInMeters"].fillna(data["minimumDepthInMeters"]).astype("float64")
    comparable = deepest.ge(MIN_SAMPLE_DEPTH) & data["bottom"].gt(20)
    data["comparable"] = comparable
    data["above_bottom"] = comparable & (deepest < 0.5 * data["bottom"])
    data["min_depth_0"] = data["minimumDepthInMeters"].astype("float64").eq(0)
    data["gear"] = data["gear"].astype("string").str.strip().replace("", pd.NA)
    data["net"] = data["gearCategory"].astype("string").str.contains(r"\bnet\b", na=False)

    g = data.groupby("datasetKey")
    table = pd.DataFrame({
        "sourceDatabase": g["sourceDatabase"].first(),
        "n_records": g.size(),
        "n_pelagic_stage": g["pelagic_stage"].sum(),
        "pelagic_stages": data[data["pelagic_stage"]].groupby("datasetKey")["lifeStage"].agg(top_values),
        "all_life_stages": g["lifeStage"].agg(top_values),
        "n_depth_vs_bottom": g["comparable"].sum(),
        "n_above_bottom": g["above_bottom"].sum(),
        "share_min_depth_0": g["min_depth_0"].mean().round(3),
        "gears": g["gear"].agg(top_values),
        "gear_categories": g["gearCategory"].agg(lambda s: "; ".join(sorted(s.dropna().astype(str).unique()))),
        "share_net": g["net"].mean().round(3),
        "share_without_gear": g["gear"].agg(lambda s: round(s.isna().mean(), 3)),
        "top_taxa": g["acceptedScientificName"].agg(lambda s: top_values(s, 5)),
    }).reset_index()
    table["n_pelagic_stage"] = table["n_pelagic_stage"].astype(int)
    table["share_pelagic_stage"] = (table["n_pelagic_stage"] / table["n_records"]).round(3)
    table["share_above_bottom"] = (table["n_above_bottom"] / table["n_depth_vs_bottom"].replace(0, np.nan)).round(3)
    table["pelagic_stages"] = table["pelagic_stages"].fillna("")

    before = final_dataset_key(pd.read_parquet(UNFILTERED_PATH, columns=["datasetKey", "sourceDatabase"])).value_counts()
    after = final_dataset_key(pd.read_parquet(FILTERED_PATH, columns=["datasetKey", "sourceDatabase"])).value_counts()
    removed = (before - after.reindex(before.index).fillna(0)).clip(lower=0)
    table["n_removed_by_taxon_filters"] = table["datasetKey"].map(removed).fillna(0).astype(int)
    table["share_removed_by_taxon_filters"] = table["datasetKey"].map((removed / before).round(3))

    meta = pd.read_excel(DATASETS_PATH, usecols=["datasetKey", "title", "abstract"], dtype={"datasetKey": "string"})
    meta = meta.drop_duplicates("datasetKey").set_index("datasetKey")
    titles = data.dropna(subset=["datasetTitle"]).drop_duplicates("datasetKey").set_index("datasetKey")["datasetTitle"]
    table["datasetTitle"] = table["datasetKey"].map(meta["title"]).fillna(table["datasetKey"].map(titles))
    table["title_words"] = table["datasetTitle"].map(words)
    table["abstract_words"] = table["datasetKey"].map(meta["abstract"]).map(words).fillna("")

    keep = pd.read_excel(DATASETS_MANUAL_PATH, usecols=["datasetKey", "decision"], dtype={"datasetKey": "string"})
    table["dataset_decision"] = table["datasetKey"].map(keep.drop_duplicates("datasetKey").set_index("datasetKey")["decision"])
    for name, path in [("medusa_decision", MEDUSA_MANUAL_PATH), ("low_resolution_decision", LOW_RES_MANUAL_PATH)]:
        sheet = pd.read_excel(path, sheet_name="datasets", dtype={"datasetKey": "string"})
        table[name] = table["datasetKey"].map(sheet.drop_duplicates("datasetKey").set_index("datasetKey")["decision"])
        table[name] = table[name].astype("string").str.strip().str.lower()
    if FINAL_PATH.exists():
        final = final_dataset_key(pd.read_parquet(FINAL_PATH, columns=["datasetKey", "sourceDatabase"])).value_counts()
        table["n_in_final"] = table["datasetKey"].map(final).fillna(0).astype(int)

    hits = pd.DataFrame({name: rule(table).fillna(False) for name, rule in TRIGGERS.items()})
    table["triggers"] = hits.apply(lambda r: "; ".join(n for n, v in r.items() if v), axis=1)
    table = table[table["triggers"].ne("")].copy()
    suggestions = table.apply(suggest, axis=1, result_type="expand")
    table["suggestion"], table["suggestion_reason"] = suggestions[0], suggestions[1]

    if Path(output_path).exists():
        old = pd.read_excel(output_path, sheet_name="datasets", dtype={"datasetKey": "string"})
        table = table.merge(old[["datasetKey", *KEPT_COLUMNS]], on="datasetKey", how="left")
        gone = old.loc[~old["datasetKey"].isin(table["datasetKey"]) & old["decision"].notna(), "datasetKey"]
        if len(gone):
            print(f"{len(gone)} reviewed datasets are no longer listed (rows dropped): {list(gone)}")
        bad = table["decision"].notna() & ~table["decision"].astype("string").str.strip().str.lower().isin(DECISIONS)
        if bad.any():
            raise ValueError(f"decision must be one of {DECISIONS}: {table.loc[bad, 'datasetKey'].tolist()}")
    else:
        for column in KEPT_COLUMNS:
            table[column] = pd.NA

    first = ["datasetKey", "datasetTitle", "sourceDatabase", "dataset_decision", "decision", "note", "suggestion",
             "suggestion_reason", "triggers", "n_records", "n_in_final", "share_pelagic_stage", "n_pelagic_stage",
             "pelagic_stages", "share_above_bottom", "n_depth_vs_bottom", "share_min_depth_0", "gear_categories",
             "share_net", "share_without_gear", "gears", "share_removed_by_taxon_filters",
             "n_removed_by_taxon_filters", "title_words", "abstract_words", "medusa_decision",
             "low_resolution_decision", "all_life_stages", "top_taxa"]
    table = table[[c for c in first if c in table.columns]]
    order = {"remove dataset": 0, "remove pelagic stages": 1, "check": 2, "keep": 3}
    table = table.sort_values(["suggestion", "n_records"], key=lambda s: s.map(order) if s.name == "suggestion" else -s)

    readme = pd.DataFrame({"column": [
        "purpose", "decision", "note", "dataset_decision", "suggestion / suggestion_reason", "triggers", "n_records / n_in_final",
        "share_pelagic_stage / n_pelagic_stage / pelagic_stages", "share_above_bottom / n_depth_vs_bottom",
        "share_min_depth_0", "gear_categories / share_net / share_without_gear / gears",
        "share_removed_by_taxon_filters", "title_words / abstract_words", "medusa_decision / low_resolution_decision",
        "all_life_stages / top_taxa", "status",
    ], "meaning": [
        "Datasets that may be plankton surveys (benthic taxa caught as larvae or pelagic stages in the water column) "
        "rather than benthic samples. One row per dataset copy (OBIS and GBIF copies separately).",
        "Yours: remove dataset / remove pelagic stages (records with a larval or pelagic lifeStage) / keep.",
        "Yours: why.",
        "The dataset's decision in Datasets/datasets_GBIF_OBIS_manual.xlsx (remove = already removed in the merge).",
        "Claude's suggestion from the evidence columns. Not a decision; 'check' = evidence not enough.",
        "Why the dataset is listed.",
        "Records after the gear step (all copies, before deduplication) / in the current final file.",
        "Records whose lifeStage is a larval or pelagic stage (larva, zoea, nauplius, megalopa, pluteus, cypris, "
        "veliger, trochophore, medusa, ...; eggs, embryos and copepodites not counted), and the most common ones.",
        "Of the records with a sample depth >= 5 m and a GEBCO bottom deeper than 20 m: share whose deepest sample "
        "depth is less than half the bottom depth (net or bottle did not reach the bottom). Coarse positions (GEBCO "
        "far from the real station) can make this wrong.",
        "Share of records with minimumDepthInMeters 0 (tow from the surface, or shore collecting).",
        "Gear categories after the gear step, share of net gear, share without gear, most common gear strings.",
        "Share of the dataset removed by the taxonomic filters (functional groups remove holoplankton).",
        "Plankton words in the dataset title and abstract (evidence only: abstracts of benthic studies can mention "
        "pelagic-benthic coupling).",
        "The curator's earlier decisions in Filters/medusa_manual.xlsx and Filters/low_resolution_manual.xlsx.",
        "Most common life stages and taxa of the dataset.",
        "2026-12-14: review file only. No pipeline step reads the decisions yet.",
    ]})
    with pd.ExcelWriter(output_path) as writer:
        table.to_excel(writer, sheet_name="datasets", index=False)
        readme.to_excel(writer, sheet_name="readme", index=False)
    print(f"{len(table)} datasets listed; without decision: {int(table['decision'].isna().sum())}")
    print(table["suggestion"].value_counts().to_string())
    print(f"Saved {output_path}")
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(OUTPUT_PATH))
    main(Path(parser.parse_args().output))
