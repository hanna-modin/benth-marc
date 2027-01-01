"""Counts of museum lots: the individualCount of a museum record is the number of specimens in the jar (lot), not always the number of
animals in the sample (user decision 2027-01-01).

A museum may register the whole catch of a taxon or only the animals it kept, and the data do not say which. Evidence: the Zoological
Institute RAS describes a lot as "a part of hydrobiological sample with specimens of a certain ophiuroid species" (doi 10.15468/ej3i4f);
for 26 museum records with a density from another source, 22 counts equal density x area sampled and 4 are lower (run of 2026-12-31). So:
- the museums' own counts stay as they are published;
- deduplication (step 20, station and record stage) does not copy them into a record that is not a museum record: without_lot_counts().
  The dataset stage is not concerned: there the two records are versions of the same record;
- records with such a count AND a sampled area are flagged (end of step 20), because count / areaSampled may be too low: flag_lot_counts(). Not
  flagged where the record's density confirms the count (count = density x area sampled).
A museum record can also have got its count from a survey. So step 20 keeps a helper column (LOT) that goes along with every copied count
(dedup_fill.fill_values); it is not saved.

Museum record = basisOfRecord PreservedSpecimen, as the publisher gives it. Assumption: publishers use the term for specimens in a collection.
CATCH_COUNTS lists the datasets where that is known to be wrong. CRITTERBASE gives no basisOfRecord: its records count as survey records.
"""
import numpy as np
import pandas as pd

# Datasets published as PreservedSpecimen whose counts are catches, not lots: {datasetKey: evidence}. List the OBIS and the GBIF key.
_FRAM_1985 = ("raw catches per Agassiz trawl haul: station sums match Piepenburg 1988, Ber. Polarforsch. 52, Table 4.1 "
              "(doi 10.2312/BzP_0052_1988; SOURCE_ERRORS OG-8)")
CATCH_COUNTS = {
    "1d7b68ff-72ec-4a3a-b8e5-0e369c9696a3": _FRAM_1985,   # OBIS
    "8e6636ad-0b6a-426a-9515-985288f558ba": _FRAM_1985,   # GBIF
}
# begins with "count": Final/flag_categories_manual.xlsx gives it the category abundance
COMMENT = ("count of a museum lot (PreservedSpecimen): perhaps only the animals that were kept and not the whole sample, "
           "so count / areaSampled may be too low")
LOT = "countOfMuseumLot"   # helper column of step 20, not saved
SQUARE_METRES = {"m2": 1.0, "cm2": 1e-4}
TOLERANCE = 0.01


def is_specimen(basis):
    """basisOfRecord (any spelling: PRESERVED_SPECIMEN, preservedSpecimen) -> bool Series; missing = False"""
    text = basis.astype("string").str.replace(r"[\s_]", "", regex=True).str.lower()
    return text.eq("preservedspecimen").fillna(False).astype(bool)


def lot_counts(df):
    """bool Series: the record's individualCount is the number of specimens in a museum lot. For column LOT, before counts are copied between
    datasets (after the dataset stage of step 20)."""
    catches = df["datasetKey"].astype("string").isin(list(CATCH_COUNTS)).astype(bool)
    return is_specimen(df["basisOfRecord"]) & df["individualCount"].notna() & ~catches


def without_lot_counts(donor, kept):
    """donor: removed records, one per kept record (the same index); kept: the kept records. Returns (donor without the counts of museum lots
    where the kept record is not a museum record, number of counts taken out that the kept record would have got)."""
    stop = donor[LOT] & ~is_specimen(kept.loc[donor.index, "basisOfRecord"])
    if not stop.any():
        return donor, 0
    donor = donor.copy()
    donor.loc[stop, "individualCount"] = np.nan
    return donor, int((stop & kept.loc[donor.index, "individualCount"].isna()).sum())


def flag_lot_counts(df):
    """Flags the records with the count of a museum lot (column LOT) and a sampled area, in place; returns their number per dataset title."""
    both = df[LOT] & df["areaSampled"].notna()
    rows = df.loc[both, ["individualCount", "areaSampled", "areaSampledUnit", "density", "densityUnit"]]
    area = rows["areaSampled"].astype("float64") * rows["areaSampledUnit"].astype("string").map(SQUARE_METRES).astype("float64")
    expected = (rows["density"].astype("float64") * area).where(rows["densityUnit"].astype("string").eq("ind/m2").fillna(False).astype(bool))
    count = rows["individualCount"].astype("float64")
    confirmed = ((expected - count).abs() <= TOLERANCE * expected).fillna(False).astype(bool)
    at = rows.index[~confirmed]
    old = df.loc[at, "flaggedComment"].astype("object")
    df.loc[at, "flaggedComment"] = [COMMENT if pd.isna(t) or not str(t).strip() else t if COMMENT in t else f"{t}; {COMMENT}" for t in old]
    df.loc[at, "flagged"] = True
    print(f"Counts of museum lots with a sampled area: {len(at):,} flagged; {int(confirmed.sum())} not flagged, their density confirms the count")
    return df.loc[at, "datasetTitle"].value_counts()
