"""Removal of ArcOD collections: plankton and sea ice (user decision 2026-12-21; SOURCE_ERRORS.md OG-68), and a collection that is a full
table of species and stations (user decision 2027-01-01; OG-109, see TABLE_COLLECTIONS).

ArcOD (Census of Marine Life, Arctic Ocean Diversity) gave each of its collections a code in `collectionCode`: year + B, P or I + a
number, e.g. 2006B1, 2008P1, 2007I2 (`institutionCode` ArcOD or ArCOD). Most collections are also published as datasets of their own,
and their titles show what the letter means: every P dataset is zooplankton (e.g. "Zooplankton Bering Strait Tiglax 1991",
"WhiteSeaPlankton"), every I dataset sea-ice fauna (e.g. "Ice Amphipods Svalbard, 2000", "Sea Ice Nematodes"), every B dataset benthos.
The curator removed all P and I datasets (decision = remove in Datasets/datasets_GBIF_OBIS_manual.xlsx). Two bundles carry the same
collections inside one dataset, without gear or life stage, so the dataset decision cannot reach them: GBIF "Arctic Ocean Diversity"
(84b72ee4-f762-11e1-a439-00145eb45e9a, 23 P and I collections) and OBIS "Alaska Ocean Observing System" (708b76e0-8e52-4387-834c-4f0d863cce0e,
2007P5 and 2008I1). This module removes the P and I records of every dataset, so that a bundle published later is covered too.

Used by All_data/merge_all.ipynb (step 9), after the dataset removals. GBIF/GBIF.ipynb and OBIS/OBIS.ipynb carry `institutionCode` and
`collectionCode` (source_columns.py; empty for CRITTERBASE and OGSL); Final/final.ipynb drops them.
Source and confidence: the meaning of the letters is read from the titles of the 30 P and I collections published on their own (OBIS and
GBIF harvests of 2026-12-18): 27 titles name zooplankton or sea-ice fauna, 3 are project names (CASES2003_2004, SIO_FAMIZ,
Oceanexploration2002_vers4), none names benthos. Collections only in a bundle (2006P5, 2008P1-P5) fit by content: copepods, pelagic ostracods,
hydromedusae, larvae of decapods and barnacles. Not documented by ArcOD; high confidence. To check with the publisher (OG-68).
"""
import pandas as pd

INSTITUTION = "arcod"                       # compared in lower case: ArcOD and ArCOD
PLANKTON_ICE_CODE = r"\d{4}[PI]\d+"         # whole collectionCode; B collections (benthos) stay, except TABLE_COLLECTIONS
# Collections in which every name is "present" at every station: the empty cells of a table published as finds. {collectionCode: evidence}
TABLE_COLLECTIONS = {
    "2006B1": "Amphipoda of the Greenland shelf 2001-2004: 4,872 records = 174 names x 28 stations, no counts (doi 10.15468/rydjgb); independent "
              "lists of the survey confirm 39 to 45 % of the taxa per station (OG-109). Under its own name already decided: remove "
              "(Filters/table_datasets_manual.xlsx, user 2026-12-07)",
}


def plankton_ice_mask(data):
    """True for the records of an ArcOD plankton (P) or sea-ice (I) collection."""
    institution = data["institutionCode"].astype("string").str.strip().str.lower()
    code = data["collectionCode"].astype("string").str.strip()
    return (institution.eq(INSTITUTION) & code.str.fullmatch(PLANKTON_ICE_CODE)).fillna(False).astype(bool)


def remove_plankton_ice(data, dataset_column):
    """data without the ArcOD plankton and sea-ice records (new index); prints the removed records per dataset and collection."""
    mask = plankton_ice_mask(data)
    if mask.any():
        table = (data[mask].groupby([dataset_column, "collectionCode"]).size().rename("records").reset_index())
        print(f"ArcOD plankton and sea-ice collections removed: {int(mask.sum()):,} records (Datasets/arcod_collections.py, user 2026-12-21)")
        print(table.to_string(index=False))
    else:
        print("ArcOD plankton and sea-ice collections: none in the data")
    return data[~mask].reset_index(drop=True)


def remove_table_collections(data, dataset_column):
    """data without the records of TABLE_COLLECTIONS, in every dataset that carries them (new index); prints the removed records."""
    institution = data["institutionCode"].astype("string").str.strip().str.lower()
    code = data["collectionCode"].astype("string").str.strip()
    mask = (institution.eq(INSTITUTION) & code.isin(list(TABLE_COLLECTIONS))).fillna(False).astype(bool)
    print(f"ArcOD collections that are full tables removed: {int(mask.sum()):,} records (Datasets/arcod_collections.py, user 2027-01-01)")
    if mask.any():
        print(data[mask].groupby([dataset_column, "collectionCode"]).size().rename("records").reset_index().to_string(index=False))
    return data[~mask].reset_index(drop=True)
